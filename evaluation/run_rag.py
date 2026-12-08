"""Evaluate the DocuMind RAG pipeline on the golden question set.

The evaluation works on an isolated Chroma index (``chroma_eval/``), so the
application's own database is never read or modified.

Usage:
    python -m evaluation.run_rag                    # full run, writes results/eval/latest.*
    python -m evaluation.run_rag --tag baseline     # writes results/eval/baseline.*
    python -m evaluation.run_rag --sample 3         # 3 random cases, printed only (live demo)
    python -m evaluation.run_rag --retrieval-only   # skip LLM generation (fast)
"""

from __future__ import annotations

import argparse
import json
import os
import random
import subprocess
import sys
import time
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVAL_DB = ROOT / "chroma_eval"
EVAL_COLLECTION = "documind_eval"

# Must be set before importing src.* so the app database is never touched.
os.environ["DOCUMIND_CHROMA_PATH"] = str(EVAL_DB)
os.environ["DOCUMIND_COLLECTION"] = EVAL_COLLECTION
os.environ["DOCUMIND_LOG_DIR"] = str(EVAL_DB / "logs")

import chromadb

from evaluation import metrics
from scripts.build_sample_corpus import build_corpus
from src import rag, vector_store
from src.documind.config import settings
from src.pipeline import ingest_pdf

QUESTIONS_FILE = ROOT / "data/eval/questions.jsonl"
DISTRACTOR_DIR = ROOT / "data/training/pdfs"
RESULTS_DIR = ROOT / "results/eval"
RETRIEVAL_K = 5


def load_questions(path: Path = QUESTIONS_FILE) -> list[dict]:
    with path.open(encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def build_index(use_distractors: bool) -> dict:
    """Rebuild the isolated evaluation index from scratch."""
    client = chromadb.PersistentClient(path=str(EVAL_DB))
    try:
        client.delete_collection(EVAL_COLLECTION)
    except Exception:  # collection does not exist yet
        pass

    documents = build_corpus()
    if use_distractors:
        documents += sorted(DISTRACTOR_DIR.glob("*.pdf"))

    chunk_counts = {}
    started = time.perf_counter()
    for pdf in documents:
        chunk_counts[pdf.name] = ingest_pdf(str(pdf))
        print(f"  indexed {pdf.name}: {chunk_counts[pdf.name]} chunks")

    return {
        "documents": len(documents),
        "chunks": sum(chunk_counts.values()),
        "chunks_per_document": chunk_counts,
        "indexing_seconds": round(time.perf_counter() - started, 2),
    }


def evaluate_question(question: dict, retrieval_only: bool) -> dict:
    expected = [tuple(location) for location in question["expected_sources"]]

    started = time.perf_counter()
    passages = vector_store.search_chunks(
        question["question"],
        n_results=RETRIEVAL_K,
        source=question["source"],
    )
    retrieval_ms = (time.perf_counter() - started) * 1000
    retrieved = [(p["source"], p["page"]) for p in passages]

    record = {
        "id": question["id"],
        "type": question["type"],
        "question": question["question"],
        "source_filter": question["source"],
        "answerable": question["answerable"],
        "expected_sources": expected,
        "retrieved": retrieved,
        "retrieval_ms": round(retrieval_ms, 1),
        "best_distance": min((p["distance"] for p in passages), default=None),
    }

    if question["answerable"]:
        record.update({
            "recall@1": metrics.recall_at_k(retrieved, expected, 1),
            "recall@3": metrics.recall_at_k(retrieved, expected, 3),
            "recall@5": metrics.recall_at_k(retrieved, expected, 5),
            "source_recall@3": metrics.source_recall_at_k(retrieved, expected, 3),
            "mrr": metrics.reciprocal_rank(retrieved, expected),
        })

    if retrieval_only:
        return record

    # Generation exactly as the application calls it (default settings).
    started = time.perf_counter()
    try:
        result = rag.answer_question(question["question"], source=question["source"])
        answer = result["answer"]
        context_sources = [(s["source"], s["page"]) for s in result["sources"]]
        abstained = result.get("abstained", False)
        verification = result.get("verification")
        error = None
    except Exception as exc:  # keep evaluating the other questions
        answer, context_sources, abstained, verification = "", [], False, None
        error = f"{type(exc).__name__}: {exc}"
    generation_s = time.perf_counter() - started

    record.update({
        "answer": answer,
        "error": error,
        "context_chunks": len(context_sources),
        "context_sources": sorted(set(context_sources)),
        "generation_s": round(generation_s, 2),
        "abstained": abstained,
        "verification": verification,
    })

    return score_answer(record, question)


def score_answer(record: dict, question: dict) -> dict:
    """(Re)compute the answer metrics of one record from its stored answer."""
    answer = record["answer"]
    expected = [tuple(location) for location in question["expected_sources"]]
    refused = metrics.is_refusal(answer)
    record["refused"] = refused

    if question["answerable"]:
        score = metrics.keyword_score(answer, question["expected_keywords"])
        record.update({
            "keyword_score": score,
            "correct": score == 1.0 and not refused,
            "citation_correct": metrics.citation_correct(answer, expected),
        })
    else:
        record["correct"] = refused

    return record


def rescore(tag: str) -> dict:
    """Re-apply the current metrics to the answers saved in results/eval/<tag>.json."""
    report = json.loads((RESULTS_DIR / f"{tag}.json").read_text(encoding="utf-8"))
    questions = {q["id"]: q for q in load_questions()}

    for record in report["records"]:
        if "answer" in record:
            score_answer(record, questions[record["id"]])

    retrieval_only = not any("answer" in r for r in report["records"])
    report["summary"] = summarize(report["records"], retrieval_only)
    report["rescored_at"] = datetime.now(UTC).isoformat(timespec="seconds")
    return report


def _rate(records: list[dict], key: str) -> float | None:
    values = [float(r[key]) for r in records if key in r]
    return metrics.mean(values)


def summarize(records: list[dict], retrieval_only: bool) -> dict:
    answerable = [r for r in records if r["answerable"]]
    unanswerable = [r for r in records if not r["answerable"]]

    summary = {
        "questions": len(records),
        "answerable": len(answerable),
        "unanswerable": len(unanswerable),
        "retrieval": {
            "recall@1": _rate(answerable, "recall@1"),
            "recall@3": _rate(answerable, "recall@3"),
            "recall@5": _rate(answerable, "recall@5"),
            "source_recall@3": _rate(answerable, "source_recall@3"),
            "mrr": _rate(answerable, "mrr"),
            "latency_ms_p50": metrics.percentile([r["retrieval_ms"] for r in records], 50),
        },
    }

    if retrieval_only:
        return summary

    latencies = [r["generation_s"] for r in records if not r["error"]]
    summary["generation"] = {
        "answer_accuracy": _rate(answerable, "correct"),
        "mean_keyword_score": _rate(answerable, "keyword_score"),
        "citation_accuracy": _rate(answerable, "citation_correct"),
        "false_refusal_rate": _rate(answerable, "refused"),
        "abstention_accuracy": _rate(unanswerable, "correct"),
        "overall_accuracy": _rate(records, "correct"),
        "errors": sum(1 for r in records if r["error"]),
        "latency_s_mean": metrics.mean(latencies),
        "latency_s_p50": metrics.percentile(latencies, 50),
        "latency_s_p95": metrics.percentile(latencies, 95),
    }

    summary["verification"] = summarize_verification(answerable)

    by_type = defaultdict(list)
    for record in records:
        by_type[record["type"]].append(record)
    summary["accuracy_by_type"] = {
        qtype: {"n": len(items), "accuracy": _rate(items, "correct")}
        for qtype, items in sorted(by_type.items())
    }

    return summary


def summarize_verification(answerable: list[dict]) -> dict | None:
    """How well the sentence check separates good answers from wrong citations."""
    checked = [r for r in answerable if (r.get("verification") or {}).get("checked")]
    if not checked:
        return None

    def flagged(record: dict) -> bool:  # at least one sentence not verified
        return record["verification"]["verified"] < record["verification"]["checked"]

    wrong = [r for r in checked if not r.get("citation_correct")]
    right = [r for r in checked if r.get("citation_correct") and r.get("correct")]
    claims = [c for r in checked for c in r["verification"]["claims"]]
    return {
        "answers_checked": len(checked),
        "sentences_checked": len(claims),
        "sentences_verified": metrics.mean([float(c["status"] == "verified") for c in claims]),
        "wrong_citation_answers": len(wrong),
        "wrong_citations_flagged": metrics.mean([float(flagged(r)) for r in wrong]),
        "correct_answers": len(right),
        "false_alarms": metrics.mean([float(flagged(r)) for r in right]),
    }


def config_snapshot(use_distractors: bool) -> dict:
    try:
        commit = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=ROOT, capture_output=True, text=True, check=True,
        ).stdout.strip()
    except Exception:
        commit = "unknown"

    return {
        "timestamp": datetime.now(UTC).isoformat(timespec="seconds"),
        "git_commit": commit,
        "chat_model": settings.chat_model,
        "embed_model": settings.embed_model,
        "embed_prefixes": settings.embed_prefixes,
        "distance": settings.distance,
        "chunk_size": settings.chunk_size,
        "chunk_overlap": settings.chunk_overlap,
        "app_top_k": settings.top_k,
        "candidates": settings.candidates,
        "max_per_source": settings.max_per_source,
        "max_distance": settings.max_distance,
        "max_context_chars": settings.max_context_chars,
        "retrieval_eval_k": RETRIEVAL_K,
        "distractors": use_distractors,
    }


def _fmt(value, percent: bool = True) -> str:
    if value is None:
        return "—"
    return f"{value:.0%}" if percent else f"{value:.2f}"


def to_markdown(report: dict) -> str:
    cfg, s = report["config"], report["summary"]
    r = s["retrieval"]
    lines = [
        f"# RAG evaluation — {report['tag']}",
        "",
        f"- Date: {cfg['timestamp']} · commit `{cfg['git_commit']}`",
        f"- Models: `{cfg['chat_model']}` + `{cfg['embed_model']}` · chunks "
        f"{cfg['chunk_size']}/{cfg['chunk_overlap']} · app top-k {cfg['app_top_k']}",
        f"- Index: {report['index']['documents']} documents, {report['index']['chunks']} chunks "
        f"(distractors: {cfg['distractors']})",
        f"- Questions: {s['questions']} ({s['answerable']} answerable, "
        f"{s['unanswerable']} unanswerable)",
        "",
        "## Retrieval (answerable questions)",
        "",
        "| Recall@1 | Recall@3 | Recall@5 | Doc recall@3 | MRR | Latency p50 |",
        "|---|---|---|---|---|---|",
        f"| {_fmt(r['recall@1'])} | {_fmt(r['recall@3'])} | {_fmt(r['recall@5'])} | "
        f"{_fmt(r['source_recall@3'])} | {_fmt(r['mrr'], False)} | "
        f"{_fmt(r['latency_ms_p50'], False)} ms |",
    ]

    if "generation" in s:
        g = s["generation"]
        lines += [
            "",
            "## Generation",
            "",
            "| Overall accuracy | Answer accuracy | Keyword score | Citation accuracy "
            "| False refusals | Correct abstentions | Latency p50 / p95 |",
            "|---|---|---|---|---|---|---|",
            f"| {_fmt(g['overall_accuracy'])} | {_fmt(g['answer_accuracy'])} | "
            f"{_fmt(g['mean_keyword_score'])} | {_fmt(g['citation_accuracy'])} | "
            f"{_fmt(g['false_refusal_rate'])} | {_fmt(g['abstention_accuracy'])} | "
            f"{_fmt(g['latency_s_p50'], False)} s / {_fmt(g['latency_s_p95'], False)} s |",
            "",
            "## Accuracy by question type",
            "",
            "| Type | N | Accuracy |",
            "|---|---|---|",
        ]
        for qtype, item in s["accuracy_by_type"].items():
            lines.append(f"| {qtype} | {item['n']} | {_fmt(item['accuracy'])} |")

    lines += [
        "",
        "## Per question",
        "",
        "| ID | Type | Recall@3 | Keywords | Cited | Refused | Correct | Time (s) |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for rec in report["records"]:
        lines.append(
            f"| {rec['id']} | {rec['type']} | {_fmt(rec.get('recall@3'))} | "
            f"{_fmt(rec.get('keyword_score'))} | "
            f"{'✓' if rec.get('citation_correct') else ('—' if 'citation_correct' not in rec else '✗')} | "
            f"{'✓' if rec.get('refused') else '✗'} | "
            f"{'✓' if rec.get('correct') else '✗'} | {rec.get('generation_s', '—')} |"
        )

    failures = [rec for rec in report["records"] if "correct" in rec and not rec["correct"]]
    if failures:
        lines += ["", "## Failed cases", ""]
        for rec in failures:
            answer = (rec.get("error") or rec.get("answer") or "").replace("\n", " ")
            lines += [
                f"**{rec['id']}** ({rec['type']}) — {rec['question']}",
                f"- Expected: {rec['expected_sources'] or 'abstention'} · retrieved top-3: "
                f"{rec['retrieved'][:3]}",
                f"- Answer: {answer[:400]}{'…' if len(answer) > 400 else ''}",
                "",
            ]

    return "\n".join(lines) + "\n"


def print_case(record: dict) -> None:
    print("\n" + "=" * 78)
    print(f"[{record['id']}] ({record['type']}) {record['question']}")
    if record["source_filter"]:
        print(f"  filter: {record['source_filter']}")
    print(f"  expected: {record['expected_sources'] or 'abstention (not in documents)'}")
    print(f"  retrieved top-3: {record['retrieved'][:3]}")
    if "answer" in record:
        print(f"  answer: {record['answer'] or record['error']}")
        print(f"  verdict: {'CORRECT' if record['correct'] else 'WRONG'} "
              f"({record['generation_s']} s)")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tag", default="latest", help="name of the result files")
    parser.add_argument("--sample", type=int, help="evaluate N random questions, print only")
    parser.add_argument("--seed", type=int, help="random seed for --sample")
    parser.add_argument("--retrieval-only", action="store_true")
    parser.add_argument("--no-distractors", action="store_true",
                        help="index only the sample corpus")
    parser.add_argument("--skip-index", action="store_true",
                        help="reuse the existing evaluation index")
    parser.add_argument("--rescore", action="store_true",
                        help="recompute metrics on the saved answers of --tag (no LLM calls)")
    args = parser.parse_args(argv)

    if args.rescore:
        report = rescore(args.tag)
        write_report(report)
        return 0

    use_distractors = not args.no_distractors
    questions = load_questions()
    if args.sample:
        questions = random.Random(args.seed).sample(questions, args.sample)

    print(f"Evaluation index: {EVAL_DB}")
    if args.skip_index:
        index = {"documents": len(vector_store.list_sources()),
                 "chunks": vector_store.get_collection().count(),
                 "chunks_per_document": {}, "indexing_seconds": 0}
    else:
        print("Building evaluation index...")
        index = build_index(use_distractors)

    records = []
    for number, question in enumerate(questions, start=1):
        print(f"[{number}/{len(questions)}] {question['id']} {question['question'][:60]}")
        record = evaluate_question(question, args.retrieval_only)
        records.append(record)
        if args.sample:
            print_case(record)

    report = {
        "tag": args.tag,
        "config": config_snapshot(use_distractors),
        "index": index,
        "summary": summarize(records, args.retrieval_only),
        "records": records,
    }

    if args.sample:
        return 0

    write_report(report)
    return 0


def write_report(report: dict) -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    json_path = RESULTS_DIR / f"{report['tag']}.json"
    md_path = RESULTS_DIR / f"{report['tag']}.md"
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    md_path.write_text(to_markdown(report), encoding="utf-8")

    print("\n" + json.dumps(report["summary"], indent=2))
    print(f"\nSaved {json_path.relative_to(ROOT)} and {md_path.relative_to(ROOT)}")


if __name__ == "__main__":
    sys.exit(main())
