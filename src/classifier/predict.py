"""Predict the category of a PDF with the trained classifier bundle."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import joblib

from src.classifier.dataset import extract_pdf_text, segment_text
from src.classifier.models import predict_scores

ROOT = Path(__file__).resolve().parents[2]
MODEL_FILE = ROOT / "models/document_classifier.joblib"
UNCERTAIN = "uncertain"
MIN_TEXT_CHARS = 100


@lru_cache(maxsize=1)
def _load_bundle(path: str, mtime: float) -> dict:
    loaded = joblib.load(path)
    if isinstance(loaded, dict):
        return loaded
    # Legacy (v1) file: a bare scikit-learn pipeline, no threshold.
    return {"version": 1, "pipeline": loaded, "classes": list(loaded.classes_),
            "threshold": 0.0, "model_name": "legacy", "segment_chars": 10**9, "max_segments": 1}


def load_bundle(model_file: Path = MODEL_FILE) -> dict:
    if not model_file.exists():
        raise FileNotFoundError(
            "Classifier not trained yet. Run: python -m src.classifier.train"
        )
    return _load_bundle(str(model_file), model_file.stat().st_mtime)


def classify_text(text: str, bundle: dict | None = None) -> dict:
    """Classify raw text; returns category, confidence and per-class scores."""
    bundle = bundle or load_bundle()
    segments = segment_text(text, bundle["segment_chars"], bundle["max_segments"]) or [text]

    scores = predict_scores(bundle["pipeline"], segments).mean(axis=0)
    pipeline_classes = list(bundle["pipeline"].classes_)
    score_by_category = {cls: float(scores[pipeline_classes.index(cls)]) for cls in bundle["classes"]}

    best = max(score_by_category, key=lambda c: score_by_category[c])
    confidence = score_by_category[best]
    category = best if confidence >= bundle["threshold"] else UNCERTAIN

    return {
        "category": category,
        "best_guess": best,
        "confidence": confidence,
        "threshold": bundle["threshold"],
        "scores": dict(sorted(score_by_category.items(), key=lambda kv: -kv[1])),
        "model": bundle.get("model_name"),
    }


def classify_pdf(pdf_path) -> dict:
    pdf_path = Path(pdf_path)

    if not pdf_path.is_file():
        raise FileNotFoundError(pdf_path)
    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError("Only PDF files are supported.")

    text = extract_pdf_text(pdf_path)
    if len(text) < MIN_TEXT_CHARS:
        raise ValueError("Not enough extractable text in this PDF.")

    result = classify_text(text)
    result["filename"] = pdf_path.name
    return result


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        print("Usage: python -m src.classifier.predict path/to/file.pdf")
        raise SystemExit(1)

    result = classify_pdf(sys.argv[1])
    print("\n===== DOCUMENT CLASSIFICATION =====")
    print("File:", result["filename"])
    print(f"Predicted category: {result['category']} "
          f"(best guess {result['best_guess']}, confidence {result['confidence']:.2f}, "
          f"threshold {result['threshold']:.2f})")
    for category, score in result["scores"].items():
        print(f"  {category}: {score:.3f}")
