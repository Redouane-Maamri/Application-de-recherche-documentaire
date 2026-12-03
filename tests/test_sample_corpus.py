import json
from pathlib import Path

from pypdf import PdfReader

from scripts.build_sample_corpus import SOURCE_DIR, build_corpus

ROOT = Path(__file__).resolve().parents[1]
QUESTIONS_FILE = ROOT / "data/eval/questions.jsonl"


def test_corpus_builds_deterministically(tmp_path):
    first = build_corpus(SOURCE_DIR, tmp_path / "a")
    second = build_corpus(SOURCE_DIR, tmp_path / "b")

    assert [p.name for p in first] == [p.name for p in second]
    for a, b in zip(first, second, strict=True):
        assert a.read_bytes() == b.read_bytes()


def test_corpus_text_is_extractable_with_known_pages(tmp_path):
    pdfs = {p.name: p for p in build_corpus(SOURCE_DIR, tmp_path)}

    manual = PdfReader(pdfs["aquasense_manual_en.pdf"])
    assert len(manual.pages) == 4
    assert "HX-M300" in manual.pages[2].extract_text()

    policy = PdfReader(pdfs["politique_teletravail_fr.pdf"])
    page_text = " ".join(policy.pages[1].extract_text().split())
    assert "indemnité forfaitaire de 30 euros" in page_text


def test_every_expected_location_exists_in_the_corpus(tmp_path):
    pdfs = {p.name: PdfReader(p) for p in build_corpus(SOURCE_DIR, tmp_path)}
    questions = [json.loads(line) for line in QUESTIONS_FILE.read_text().splitlines() if line]

    assert len({q["id"] for q in questions}) == len(questions)

    for question in questions:
        assert question["answerable"] == bool(question["expected_sources"]), question["id"]
        if question["source"]:
            assert question["source"] in pdfs, question["id"]
        for filename, page in question["expected_sources"]:
            assert filename in pdfs, question["id"]
            assert 1 <= page <= len(pdfs[filename].pages), question["id"]
