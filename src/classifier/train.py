"""Train, compare and evaluate the document classifier.

Methodology (see results/classifier/report.md for the latest numbers):

* Each document is split into segments; every document weighs 1 in total.
* Cross-validation is grouped by document, so segments of a test document
  are never seen during training (no leakage). Scores are computed per
  document by averaging its segment probabilities.
* Small datasets (< 5 documents in some class): leave-one-document-out.
  Otherwise: stratified group 5-fold, repeated 3 times. With >= 30 documents
  a stratified 20 % held-out test set is also kept aside.
* Several models are compared against a no-learning baseline; the best mean
  macro-F1 wins (ties go to the simpler model).
* An "uncertain" threshold is calibrated on out-of-fold confidences.
* The model is checked on the independent sample corpus (data/sample).
* The new model replaces the current one only if it is not worse
  (macro-F1 drop > 0.02) on the same classes, unless --force is given.

Usage:
    python -m src.classifier.train                # compare all models
    python -m src.classifier.train --no-embeddings  # without Ollama
    python -m src.classifier.train --force        # always promote
"""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_recall_fscore_support
from sklearn.model_selection import LeaveOneGroupOut, StratifiedGroupKFold, train_test_split

from src.classifier import dataset as ds
from src.classifier.models import CANDIDATES, NEEDS_OLLAMA, predict_scores

ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = ROOT / "models"
MODEL_FILE = MODEL_DIR / "document_classifier.joblib"
METRICS_FILE = MODEL_DIR / "classifier_metrics.json"
REPORT_FILE = ROOT / "results/classifier/report.md"
SAMPLE_LABELS = ROOT / "data/sample/labels.csv"

BUNDLE_VERSION = 2
KFOLD_MIN_DOCS = 5
HOLDOUT_MIN_DOCS = 30
PROMOTION_TOLERANCE = 0.02


def _fit(make_model, segments: pd.DataFrame):
    model = make_model()
    last_step = model.steps[-1][0]
    model.fit(segments["text"], segments["category"],
              **{f"{last_step}__sample_weight": segments["weight"].to_numpy()})
    return model


def document_scores(model, segments: pd.DataFrame, classes: list[str]) -> pd.DataFrame:
    """Average segment probabilities per document, aligned on ``classes``."""
    raw = predict_scores(model, segments["text"])
    aligned = np.zeros((len(segments), len(classes)))
    for j, cls in enumerate(model.classes_):
        aligned[:, classes.index(cls)] = raw[:, j]
    frame = pd.DataFrame(aligned, columns=classes)
    frame["doc_id"] = segments["doc_id"].to_numpy()
    return frame.groupby("doc_id").mean()


def make_splits(documents: pd.DataFrame, segments: pd.DataFrame) -> tuple[str, list]:
    """Return (scheme description, list of repeats of (train_idx, test_idx))."""
    groups = segments["doc_id"].to_numpy()
    labels = segments["category"].to_numpy()
    min_docs = int(documents["category"].value_counts().min())

    if min_docs < KFOLD_MIN_DOCS:
        splits = list(LeaveOneGroupOut().split(segments, labels, groups))
        return "leave-one-document-out", [splits]

    repeats = []
    for seed in (0, 1, 2):
        cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)
        repeats.append(list(cv.split(segments, labels, groups)))
    return "stratified group 5-fold x 3", repeats


def cross_validate(make_model, documents, segments, classes, repeats) -> dict:
    y_true = documents["category"].to_numpy()
    f1s, accs, oof_sum = [], [], np.zeros((len(documents), len(classes)))

    for splits in repeats:
        oof = np.zeros((len(documents), len(classes)))
        for train_idx, test_idx in splits:
            train, test = segments.iloc[train_idx], segments.iloc[test_idx]
            assert not set(train["doc_id"]) & set(test["doc_id"]), "document leakage"
            model = _fit(make_model, train)
            scores = document_scores(model, test, classes)
            oof[scores.index.to_numpy()] = scores.to_numpy()
        y_pred = np.array(classes)[oof.argmax(axis=1)]
        f1s.append(f1_score(y_true, y_pred, average="macro", zero_division=0))
        accs.append(accuracy_score(y_true, y_pred))
        oof_sum += oof

    oof_mean = oof_sum / len(repeats)
    return {
        "macro_f1": float(np.mean(f1s)),
        "macro_f1_std": float(np.std(f1s)),
        "accuracy": float(np.mean(accs)),
        "oof_scores": oof_mean,
    }


def calibrate_threshold(oof: np.ndarray, y_true: np.ndarray, classes: list[str]) -> float:
    """10th percentile of the confidence of correct predictions (floored above chance)."""
    predicted = np.array(classes)[oof.argmax(axis=1)]
    confidence = oof.max(axis=1)
    correct = confidence[predicted == y_true]
    floor = 1.0 / len(classes) + 0.05
    if len(correct) == 0:
        return round(floor, 3)
    return round(float(max(floor, np.percentile(correct, 10))), 3)


def classification_details(y_true, y_pred, classes) -> dict:
    precision, recall, f1, support = precision_recall_fscore_support(
        y_true, y_pred, labels=classes, zero_division=0)
    return {
        "per_class": {
            cls: {"precision": float(p), "recall": float(r), "f1": float(f), "support": int(s)}
            for cls, p, r, f, s in zip(classes, precision, recall, f1, support, strict=True)
        },
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=classes).tolist(),
    }


def external_check(bundle: dict) -> list[dict]:
    """Classify the independent sample corpus (never used for training)."""
    if not SAMPLE_LABELS.exists():
        return []
    from src.classifier.predict import classify_text

    rows = []
    for row in pd.read_csv(SAMPLE_LABELS, dtype=str).itertuples(index=False):
        path = ds.SAMPLE_FOLDER / row.filename
        if not path.exists():
            continue
        result = classify_text(ds.extract_pdf_text(path), bundle)
        in_scope = row.category in bundle["classes"]
        expected = row.category if in_scope else "uncertain"
        rows.append({
            "filename": row.filename,
            "true_category": row.category,
            "in_trained_classes": in_scope,
            "predicted": result["category"],
            "confidence": round(result["confidence"], 3),
            "correct": result["category"] == expected,
        })
    return rows


def train(
    documents: pd.DataFrame,
    use_embeddings: bool = True,
    candidates: dict | None = None,
) -> tuple[dict, dict]:
    """Compare models, pick the best, fit it on all documents.

    Returns (bundle to save, metrics).
    """
    candidates = dict(candidates or CANDIDATES)
    if not use_embeddings:
        candidates = {k: v for k, v in candidates.items() if k not in NEEDS_OLLAMA}

    documents = documents.reset_index(drop=True)
    classes = sorted(documents["category"].unique())

    holdout = None
    if len(documents) >= HOLDOUT_MIN_DOCS:
        dev_idx, test_idx = train_test_split(
            np.arange(len(documents)), test_size=0.2, random_state=42,
            stratify=documents["category"])
        holdout = documents.iloc[test_idx].reset_index(drop=True)
        dev = documents.iloc[dev_idx].reset_index(drop=True)
    else:
        dev = documents

    segments = ds.to_segments(dev)
    scheme, repeats = make_splits(dev, segments)
    y_true = dev["category"].to_numpy()

    comparison = {}
    for name, (label, make_model) in candidates.items():
        try:
            result = cross_validate(make_model, dev, segments, classes, repeats)
        except Exception as exc:  # e.g. Ollama not running for embeddings
            comparison[name] = {"label": label, "error": f"{type(exc).__name__}: {exc}"}
            print(f"  {name}: skipped ({exc})")
            continue
        comparison[name] = {"label": label, **{k: v for k, v in result.items() if k != "oof_scores"}}
        comparison[name]["_oof"] = result["oof_scores"]
        print(f"  {name:16s} macro-F1 {result['macro_f1']:.3f} ± {result['macro_f1_std']:.3f}"
              f"  accuracy {result['accuracy']:.3f}")

    eligible = [n for n, r in comparison.items() if n != "dummy" and "error" not in r]
    if not eligible:
        raise RuntimeError("No candidate model could be evaluated.")
    best = max(eligible, key=lambda n: (round(comparison[n]["macro_f1"], 3), -eligible.index(n)))

    oof = comparison[best]["_oof"]
    y_pred = np.array(classes)[oof.argmax(axis=1)]
    threshold = calibrate_threshold(oof, y_true, classes)
    details = classification_details(y_true, y_pred, classes)
    misclassified = [
        {"filename": f, "true": t, "predicted": p, "confidence": round(float(c), 3)}
        for f, t, p, c in zip(dev["filename"], y_true, y_pred, oof.max(axis=1), strict=True)
        if t != p
    ]

    holdout_metrics = None
    make_best = candidates[best][1]
    if holdout is not None:
        model = _fit(make_best, segments)
        hold_segments = ds.to_segments(holdout)
        scores = document_scores(model, hold_segments, classes).to_numpy()
        hold_pred = np.array(classes)[scores.argmax(axis=1)]
        holdout_metrics = {
            "documents": len(holdout),
            "macro_f1": float(f1_score(holdout["category"], hold_pred, average="macro", zero_division=0)),
            "accuracy": float(accuracy_score(holdout["category"], hold_pred)),
        }

    final_model = _fit(make_best, ds.to_segments(documents))

    for result in comparison.values():
        result.pop("_oof", None)

    metrics = {
        "trained_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "selected_model": best,
        "selected_label": candidates[best][0],
        "documents": int(len(documents)),
        "segments": int(len(ds.to_segments(documents))),
        "categories": {k: int(v) for k, v in documents["category"].value_counts().items()},
        "evaluation_scheme": scheme,
        "cross_validation": {
            "macro_f1": comparison[best]["macro_f1"],
            "macro_f1_std": comparison[best]["macro_f1_std"],
            "accuracy": comparison[best]["accuracy"],
            **details,
            "labels": classes,
            "misclassified": misclassified,
        },
        "holdout": holdout_metrics,
        "uncertainty_threshold": threshold,
        "comparison": comparison,
    }

    bundle = {
        "version": BUNDLE_VERSION,
        "pipeline": final_model,
        "model_name": best,
        "classes": classes,
        "threshold": threshold,
        "segment_chars": ds.SEGMENT_CHARS,
        "max_segments": ds.MAX_SEGMENTS,
        "trained_at": metrics["trained_at"],
        "macro_f1": comparison[best]["macro_f1"],
        "dataset_sha256": sorted(documents["sha256"]) if "sha256" in documents else [],
    }
    return bundle, metrics


def _fmt(value) -> str:
    return "—" if value is None else f"{value:.2f}"


def write_report(metrics: dict, warnings: list[str], promoted: bool) -> str:
    cv = metrics["cross_validation"]
    labels = cv["labels"]
    lines = [
        "# Document classifier — evaluation report",
        "",
        f"- Trained: {metrics['trained_at']} · selected model: **{metrics['selected_label']}**"
        f" ({'promoted' if promoted else 'NOT promoted, previous model kept'})",
        f"- Data: {metrics['documents']} documents, {metrics['segments']} segments · "
        + ", ".join(f"{k}: {v}" for k, v in sorted(metrics["categories"].items())),
        f"- Evaluation: {metrics['evaluation_scheme']}, grouped by document (no leakage)",
        f"- Uncertainty threshold: {metrics['uncertainty_threshold']}",
        "",
        "## Model comparison (document-level, out-of-fold)",
        "",
        "| Model | Macro-F1 | ± std | Accuracy |",
        "|---|---|---|---|",
    ]
    for name, result in metrics["comparison"].items():
        if "error" in result:
            lines.append(f"| {result['label']} | skipped: {result['error'][:60]} | | |")
        else:
            mark = " **(selected)**" if name == metrics["selected_model"] else ""
            lines.append(f"| {result['label']}{mark} | {result['macro_f1']:.2f} | "
                         f"{result['macro_f1_std']:.2f} | {result['accuracy']:.2f} |")

    lines += ["", "## Per-class results (selected model)", "",
              "| Class | Precision | Recall | F1 | Documents |", "|---|---|---|---|---|"]
    for cls, r in cv["per_class"].items():
        lines.append(f"| {cls} | {r['precision']:.2f} | {r['recall']:.2f} | {r['f1']:.2f} | {r['support']} |")

    lines += ["", "## Confusion matrix (rows = true, columns = predicted)", "",
              "| | " + " | ".join(labels) + " |", "|---|" + "---|" * len(labels)]
    for cls, row in zip(labels, cv["confusion_matrix"], strict=True):
        lines.append(f"| **{cls}** | " + " | ".join(str(v) for v in row) + " |")

    if cv["misclassified"]:
        lines += ["", "## Misclassified documents", ""]
        lines += [f"- {m['filename']}: true {m['true']}, predicted {m['predicted']} "
                  f"(confidence {m['confidence']})" for m in cv["misclassified"]]

    if metrics["holdout"]:
        h = metrics["holdout"]
        lines += ["", f"## Held-out test set ({h['documents']} documents)", "",
                  f"Macro-F1 {h['macro_f1']:.2f} · accuracy {h['accuracy']:.2f}"]

    if metrics.get("external_check"):
        lines += ["", "## External check: independent sample corpus", "",
                  "| Document | True category | Predicted | Confidence | Correct |", "|---|---|---|---|---|"]
        for r in metrics["external_check"]:
            note = "" if r["in_trained_classes"] else " (not a trained class → expect uncertain)"
            true = r["true_category"] + note
            lines.append(f"| {r['filename']} | {true} | {r['predicted']} | {r['confidence']} | "
                         f"{'✓' if r['correct'] else '✗'} |")

    lines += ["", "## Limitations", ""]
    if metrics["documents"] < HOLDOUT_MIN_DOCS:
        lines.append(f"- Only {metrics['documents']} documents: no held-out test set; scores have a "
                     "high variance and must not be read as real-world performance.")
    lines += [f"- {w}" for w in warnings]

    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    text = "\n".join(lines) + "\n"
    REPORT_FILE.write_text(text, encoding="utf-8")
    return text


def should_promote(new_f1: float, force: bool, new_classes: list[str] | None = None,
                   model_file: Path | None = None) -> bool:
    """Keep the current model unless the new one is not worse on the same task.

    Scores are only comparable when both models predict the same classes: a
    5-class macro-F1 cannot be compared with a 3-class one, so a change of
    classes always promotes the new model.
    """
    model_file = model_file or MODEL_FILE
    if force or not model_file.exists():
        return True
    try:
        current = joblib.load(model_file)
    except Exception:
        return True
    if not isinstance(current, dict):
        return True
    if new_classes is not None and sorted(current.get("classes", [])) != sorted(new_classes):
        return True
    old_f1 = current.get("macro_f1")
    return old_f1 is None or new_f1 >= old_f1 - PROMOTION_TOLERANCE


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--no-embeddings", action="store_true",
                        help="skip the embedding model (no Ollama needed)")
    parser.add_argument("--force", action="store_true", help="always replace the current model")
    args = parser.parse_args(argv)

    print("Validating training data...")
    documents, report = ds.build_dataset()
    for warning in report.warnings:
        print("WARNING:", warning)
    if not report.ok:
        print("ERRORS:\n- " + "\n- ".join(report.errors))
        return 1

    print(f"{len(documents)} documents, classes: {documents['category'].value_counts().to_dict()}")
    print("Comparing models...")
    bundle, metrics = train(documents, use_embeddings=not args.no_embeddings)

    metrics["external_check"] = external_check(bundle)
    promoted = should_promote(bundle["macro_f1"], args.force, bundle["classes"])

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    if promoted:
        joblib.dump(bundle, MODEL_FILE)
        METRICS_FILE.write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")
    write_report(metrics, report.warnings, promoted)

    print(f"\nSelected: {metrics['selected_label']} — macro-F1 "
          f"{metrics['cross_validation']['macro_f1']:.3f} ({metrics['evaluation_scheme']})")
    print(f"Uncertainty threshold: {metrics['uncertainty_threshold']}")
    print("Model promoted." if promoted else "New model is worse: previous model kept (use --force).")
    print(f"Report: {REPORT_FILE.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
