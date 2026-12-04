"""Compare evaluation runs side by side.

Usage:
    python -m evaluation.compare baseline after_guardrails
    python -m evaluation.compare baseline after_guardrails --output results/eval/comparison.md
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

RESULTS_DIR = Path(__file__).resolve().parents[1] / "results/eval"

ROWS = [
    ("Recall@1", "retrieval", "recall@1", True),
    ("Recall@3", "retrieval", "recall@3", True),
    ("Recall@5", "retrieval", "recall@5", True),
    ("MRR", "retrieval", "mrr", False),
    ("Overall accuracy", "generation", "overall_accuracy", True),
    ("Answer accuracy", "generation", "answer_accuracy", True),
    ("Keyword score", "generation", "mean_keyword_score", True),
    ("Citation accuracy", "generation", "citation_accuracy", True),
    ("False refusals", "generation", "false_refusal_rate", True),
    ("Correct abstentions", "generation", "abstention_accuracy", True),
    ("Latency p50 (s)", "generation", "latency_s_p50", False),
    ("Latency p95 (s)", "generation", "latency_s_p95", False),
]


def _fmt(value, percent: bool) -> str:
    if value is None:
        return "—"
    return f"{value:.0%}" if percent else f"{value:.2f}"


def compare(tags: list[str]) -> str:
    reports = [json.loads((RESULTS_DIR / f"{tag}.json").read_text(encoding="utf-8")) for tag in tags]

    lines = [
        "| Metric | " + " | ".join(tags) + " |",
        "|---|" + "---|" * len(tags),
    ]
    for label, section, key, percent in ROWS:
        values = [r["summary"].get(section, {}).get(key) for r in reports]
        lines.append(f"| {label} | " + " | ".join(_fmt(v, percent) for v in values) + " |")

    types = sorted({t for r in reports for t in r["summary"].get("accuracy_by_type", {})})
    for qtype in types:
        values = [r["summary"].get("accuracy_by_type", {}).get(qtype, {}).get("accuracy") for r in reports]
        lines.append(f"| Accuracy: {qtype} | " + " | ".join(_fmt(v, True) for v in values) + " |")

    lines += ["", "Per-question changes (correct → incorrect or the reverse):", ""]
    first, last = reports[0]["records"], reports[-1]["records"]
    last_by_id = {r["id"]: r for r in last}
    changed = [
        (r["id"], r.get("correct"), last_by_id[r["id"]].get("correct"))
        for r in first
        if r["id"] in last_by_id and r.get("correct") != last_by_id[r["id"]].get("correct")
    ]
    if changed:
        for qid, before, after in changed:
            lines.append(f"- {qid}: {'✓' if before else '✗'} → {'✓' if after else '✗'}")
    else:
        lines.append("- none")

    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("tags", nargs="+", help="result tags in results/eval/")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    table = compare(args.tags)
    print(table)
    if args.output:
        args.output.write_text(table, encoding="utf-8")


if __name__ == "__main__":
    main()
