"""End-to-end flow on a real (temporary) Chroma index with fake embeddings."""

import hashlib

import numpy as np
import pytest

from scripts.build_sample_corpus import SOURCE_DIR, build_document
from src import pipeline, rag, vector_store
from src.documind import registry
from src.documind.config import settings


def fake_embed(model, input):
    """Deterministic bag-of-words embedding: similar texts get similar vectors."""
    vectors = []
    for text in input:
        vector = np.zeros(64)
        for word in text.lower().split():
            vector[int(hashlib.md5(word.encode()).hexdigest(), 16) % 64] += 1
        vectors.append((vector / (np.linalg.norm(vector) or 1)).tolist())
    return {"embeddings": vectors}


@pytest.fixture
def backend(monkeypatch, tmp_path):
    monkeypatch.setattr(vector_store.ollama, "embed", fake_embed)
    monkeypatch.setattr(pipeline, "classify_pdf",
                        lambda path: {"category": "technical", "confidence": 0.9, "scores": {}})
    for record in registry.list_documents():
        pipeline.delete_document(record.filename)
    return tmp_path


def _pdf(tmp_path, name):
    return build_document(SOURCE_DIR / f"{name}.md", tmp_path).read_bytes()


def test_upload_classify_index_search_and_manage(backend):
    result = pipeline.process_upload("aquasense_manual_en.pdf", _pdf(backend, "aquasense_manual_en"))
    assert result["category"] == "technical" and result["pages"] == 4 and result["chunks"] >= 4

    record = registry.get("aquasense_manual_en.pdf")
    assert record is not None and record.chunks == result["chunks"]
    assert (settings.documents_dir / "aquasense_manual_en.pdf").exists()

    passages = vector_store.search_chunks("membrane replacement part number", categories=["technical"])
    assert passages and passages[0]["source"] == "aquasense_manual_en.pdf"
    assert vector_store.search_chunks("membrane", categories=["legal"]) == []

    pipeline.set_document_category("aquasense_manual_en.pdf", "legal")
    assert registry.get("aquasense_manual_en.pdf").category_source == "user"
    assert vector_store.search_chunks("membrane", categories=["legal"])

    pipeline.delete_document("aquasense_manual_en.pdf")
    assert registry.get("aquasense_manual_en.pdf") is None
    assert vector_store.list_sources() == []
    assert not (settings.documents_dir / "aquasense_manual_en.pdf").exists()


def test_duplicate_content_under_another_name_is_rejected(backend):
    data = _pdf(backend, "nordatech_q3_2026_report_en")
    pipeline.process_upload("report.pdf", data)
    with pytest.raises(pipeline.DuplicateDocumentError, match="report.pdf"):
        pipeline.process_upload("report-copy.pdf", data)
    # Same name again = re-index, allowed.
    assert pipeline.process_upload("report.pdf", data)["replaced"]


def test_answer_question_streams_and_filters_by_category(backend, monkeypatch):
    pipeline.process_upload("aquasense_manual_en.pdf", _pdf(backend, "aquasense_manual_en"))

    class Part:
        def __init__(self, text):
            self.message = type("M", (), {"content": text})()

    monkeypatch.setattr(rag.ollama, "chat",
                        lambda **kw: iter([Part("The part is "), Part("HX-M300 [1].")]))
    monkeypatch.setattr(rag, "settings", settings.__class__(max_distance=0))
    partial = []
    result = rag.answer_question("membrane part number?", categories=["technical"],
                                 on_token=partial.append)
    assert partial == ["The part is ", "The part is HX-M300 [1]."]
    assert "[Source: aquasense_manual_en.pdf" in result["answer"]


def test_rebuild_index_keeps_user_categories(backend):
    pipeline.process_upload("aquasense_manual_en.pdf", _pdf(backend, "aquasense_manual_en"))
    pipeline.set_document_category("aquasense_manual_en.pdf", "academic")
    summary = pipeline.rebuild_index()
    assert summary == {"indexed": 1, "failed": {}}
    assert registry.get("aquasense_manual_en.pdf").category == "academic"
