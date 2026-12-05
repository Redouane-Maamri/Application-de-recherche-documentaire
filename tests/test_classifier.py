import random

import pandas as pd
import pytest

from scripts.build_sample_corpus import build_document
from src.classifier import dataset as ds
from src.classifier import train as tr
from src.classifier.add_document import add_document
from src.classifier.models import CANDIDATES
from src.classifier.predict import UNCERTAIN, classify_text

VOCAB = {
    "academic": "lecture theorem exam student professor semester proof course homework",
    "business": "revenue client margin quarter profit market sales strategy investor",
    "technical": "install sensor firmware calibration voltage error manual device configuration",
}
TFIDF_ONLY = {k: v for k, v in CANDIDATES.items() if k != "embed_logreg"}


def synthetic_documents(per_class: int, seed: int = 0) -> pd.DataFrame:
    rng = random.Random(seed)
    rows = []
    for category, words in VOCAB.items():
        vocab = words.split() + "the and of a to in is for with".split()
        for i in range(per_class):
            text = " ".join(rng.choice(vocab) for _ in range(rng.randint(300, 1500)))
            rows.append({"filename": f"{category}_{i}.pdf", "category": category,
                         "text": text, "sha256": f"{category}{i}"})
    return pd.DataFrame(rows)


def test_segment_text_short_and_long():
    assert ds.segment_text("a short text") == ["a short text"]
    long_text = " ".join(f"w{i}" for i in range(20000))
    segments = ds.segment_text(long_text, segment_chars=500, max_segments=8)
    assert len(segments) == 8
    assert segments[0].startswith("w0 ") and segments[-1].endswith("w19999")


def test_to_segments_gives_each_document_total_weight_one():
    segments = ds.to_segments(synthetic_documents(2))
    totals = segments.groupby("doc_id")["weight"].sum()
    assert totals.round(6).eq(1.0).all()


def test_small_dataset_uses_leave_one_document_out():
    bundle, metrics = tr.train(synthetic_documents(3), use_embeddings=False, candidates=TFIDF_ONLY)
    assert metrics["evaluation_scheme"] == "leave-one-document-out"
    assert metrics["selected_model"] != "dummy"
    assert metrics["cross_validation"]["macro_f1"] > metrics["comparison"]["dummy"]["macro_f1"]
    assert 0 < bundle["threshold"] < 1


def test_larger_dataset_uses_grouped_kfold_and_holdout():
    bundle, metrics = tr.train(synthetic_documents(11), use_embeddings=False, candidates=TFIDF_ONLY)
    assert metrics["evaluation_scheme"] == "stratified group 5-fold x 3"
    assert metrics["holdout"]["documents"] == 7
    assert metrics["cross_validation"]["macro_f1"] > 0.9


def test_grouped_splits_never_share_a_document():
    docs = synthetic_documents(5)
    segments = ds.to_segments(docs)
    _, repeats = tr.make_splits(docs, segments)
    for splits in repeats:
        for train_idx, test_idx in splits:
            assert not set(segments.iloc[train_idx]["doc_id"]) & set(segments.iloc[test_idx]["doc_id"])


def test_classify_text_returns_uncertain_below_threshold():
    bundle, _ = tr.train(synthetic_documents(3), use_embeddings=False, candidates=TFIDF_ONLY)
    new_docs = synthetic_documents(1, seed=99)  # unseen documents, same distribution
    text = new_docs.loc[new_docs["category"] == "business", "text"].iloc[0]
    assert classify_text(text, bundle)["category"] == "business"
    assert classify_text(text, {**bundle, "threshold": 0.99})["category"] == UNCERTAIN


def _make_pdf(folder, name, body):
    source = folder / f"{name}.md"
    source.write_text(f"# {name}\n\n{body}\n", encoding="utf-8")
    return build_document(source, folder)


def test_build_dataset_validation_rules(tmp_path):
    pdfs, sample = tmp_path / "pdfs", tmp_path / "sample"
    pdfs.mkdir(), sample.mkdir()
    text = "A sufficiently long paragraph about lectures and exams. " * 5
    for name in ("a1", "a2", "b1", "lonely"):
        _make_pdf(pdfs, name, text + name)
    (pdfs / "copy.pdf").write_bytes((pdfs / "a1.pdf").read_bytes())
    (sample / "eval.pdf").write_bytes((pdfs / "b1.pdf").read_bytes())
    labels = tmp_path / "labels.csv"
    labels.write_text(
        "filename,category\na1.pdf,academic\na2.pdf,academic\nb1.pdf,business\n"
        "copy.pdf,business\nlonely.pdf,legal\nmissing.pdf,business\nx.pdf,poetry\n",
        encoding="utf-8")

    data, report = ds.build_dataset(labels, pdfs, sample)
    errors = " | ".join(report.errors)
    assert "copy.pdf: same content as a1.pdf" in errors
    assert "b1.pdf: identical to evaluation document" in errors
    assert "missing.pdf: file not found" in errors
    assert "invalid category 'poetry'" in errors
    assert "legal" in report.excluded_classes


def test_add_document_appends_manifest_and_rejects_duplicates(tmp_path):
    pdf = _make_pdf(tmp_path, "notes", "Lecture notes about probability and exams. " * 5)
    labels, folder = tmp_path / "labels.csv", tmp_path / "training"
    add_document(pdf, "academic", "en", "https://example.org", "CC BY",
                 labels_file=labels, pdf_folder=folder)
    manifest = ds.load_manifest(labels)
    assert manifest.iloc[0]["category"] == "academic" and (folder / "notes.pdf").exists()

    with pytest.raises(ValueError, match="already"):
        add_document(pdf, "academic", labels_file=labels, pdf_folder=folder)
    with pytest.raises(ValueError, match="Unknown category"):
        add_document(pdf, "poetry", labels_file=labels, pdf_folder=folder)


def test_promotion_compares_only_models_with_the_same_classes(tmp_path):
    import joblib

    from src.classifier.train import should_promote

    current = tmp_path / "model.joblib"
    joblib.dump({"classes": ["academic", "business", "technical"], "macro_f1": 0.84}, current)
    three = ["academic", "business", "technical"]
    five = three + ["administrative", "legal"]

    assert not should_promote(0.70, False, three, current)  # same task, clearly worse
    assert should_promote(0.83, False, three, current)      # within tolerance
    assert should_promote(0.67, False, five, current)       # new classes: scores not comparable
    assert should_promote(0.10, True, three, current)       # --force
