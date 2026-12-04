import pytest

from scripts.build_sample_corpus import SOURCE_DIR, build_document
from src import pipeline
from src.pipeline import InvalidDocumentError, safe_filename, validate_pdf, validate_pdf_bytes
from src.vector_store import diversify


def test_safe_filename_strips_directories_and_unsafe_characters():
    assert safe_filename("../../etc/rapport été.pdf") == "rapport été.pdf"
    assert safe_filename("a<b>c.pdf") == "a_b_c.pdf"


@pytest.mark.parametrize("name", ["notes.txt", ".pdf", ""])
def test_safe_filename_rejects_non_pdf_names(name):
    with pytest.raises(InvalidDocumentError):
        safe_filename(name)


def test_validate_pdf_bytes_rejects_non_pdf_content():
    with pytest.raises(InvalidDocumentError):
        validate_pdf_bytes(b"MZ\x90\x00 not a pdf")


def test_validate_pdf_bytes_rejects_oversized_files(monkeypatch):
    monkeypatch.setattr(pipeline, "settings", pipeline.settings.__class__(max_file_mb=1))
    with pytest.raises(InvalidDocumentError, match="too large"):
        validate_pdf_bytes(b"%PDF-" + b"0" * (2 * 1_048_576))


def test_validate_pdf_counts_pages_and_enforces_limit(tmp_path, monkeypatch):
    pdf = build_document(SOURCE_DIR / "aquasense_manual_en.md", tmp_path)
    assert validate_pdf(pdf) == 4

    monkeypatch.setattr(pipeline, "settings", pipeline.settings.__class__(max_pages=2))
    with pytest.raises(InvalidDocumentError, match="Too many pages"):
        validate_pdf(pdf)


def _p(source, distance):
    return {"source": source, "page": 1, "text": "", "distance": distance}


def test_diversify_caps_passages_per_document():
    ranked = [_p("a", 0.1), _p("a", 0.2), _p("a", 0.3), _p("a", 0.4), _p("b", 0.5)]
    selected = diversify(ranked, k=4, max_per_source=3)
    assert [p["source"] for p in selected] == ["a", "a", "a", "b"]


def test_diversify_fills_up_when_only_one_document_exists():
    ranked = [_p("a", d / 10) for d in range(6)]
    assert len(diversify(ranked, k=5, max_per_source=2)) == 5

def test_validate_pdf_bytes_rejects_empty_file():
    with pytest.raises(InvalidDocumentError):
        validate_pdf_bytes(b"")


    