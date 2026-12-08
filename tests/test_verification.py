"""Sentence-level answer verification, with a deterministic fake embedding (no Ollama)."""

from __future__ import annotations

import re
import zlib

import pytest

from src import verification as v

PASSAGES = [
    {"source": "manual.pdf", "page": 1,
     "text": "The battery lasts up to 18 months. The probe must be cleaned every 30 days."},
    {"source": "manual.pdf", "page": 3,
     "text": "The replacement part number of the membrane is HX-M300. Replace it every 12 months."},
    {"source": "report.pdf", "page": 2,
     "text": "Revenue reached 4,2 millions d'euros in the third quarter."},
]


def fake_embed(texts: list[str]) -> list[list[float]]:
    """Bag of words hashed into 64 dimensions: same words, same direction."""
    vectors = []
    for text in texts:
        vector = [0.0] * 64
        for word in re.findall(r"\w+", text.lower()):
            vector[zlib.crc32(word.encode()) % 64] += 1.0
        vectors.append(vector)
    return vectors


def check(answer: str) -> dict:
    return v.verify_answer(answer, PASSAGES, embed=fake_embed)


def test_supported_sentence_with_the_right_citation_is_verified():
    result = check("The battery lasts up to 18 months [1].")
    claim = result["claims"][0]
    assert claim["status"] == v.VERIFIED
    assert claim["evidence"] == {"source": "manual.pdf", "page": 1,
                                 "sentence": "The battery lasts up to 18 months."}
    assert (result["verified"], result["checked"], result["score"]) == (1, 1, 1.0)


def test_a_number_absent_from_the_source_is_not_verified():
    claim = check("The battery lasts up to 24 months [1].")["claims"][0]
    assert claim["status"] == v.UNSUPPORTED
    assert claim["missing_facts"] == ["24"]


def test_proof_in_another_passage_is_reported_as_wrong_citation():
    claim = check("The replacement part number of the membrane is HX-M300 [1].")["claims"][0]
    assert claim["status"] == v.WRONG_CITATION
    assert (claim["evidence"]["source"], claim["evidence"]["page"]) == ("manual.pdf", 3)
    assert claim["cited"] == [("manual.pdf", 1)]


def test_each_sentence_is_checked_separately():
    result = check("The battery lasts up to 18 months [1]. The membrane is HX-M400 [2].")
    assert [c["status"] for c in result["claims"]] == [v.VERIFIED, v.UNSUPPORTED]
    assert result["score"] == 0.5


@pytest.mark.parametrize("answer", [
    "The documents do not contain the price of the sensor.",
    "To install the sensor, follow these steps:",
    "This information is directly stated in (manual.pdf, page 1).",
    "(manual.pdf, page 3)",
    "Yes [1].",
    "Regular expressions are not directly defined in the provided documents.",
    "Therefore, no answer can be derived from these sources regarding the part number.",
])
def test_sentences_without_a_fact_to_check_are_skipped(answer):
    result = check(answer)
    assert result["checked"] == 0 and result["score"] is None


def test_uncited_sentence_is_checked_against_all_passages():
    claim = check("You should replace it every 12 months.")["claims"][0]
    assert claim["status"] == v.VERIFIED
    assert claim["evidence"]["page"] == 3


def test_fact_tokens_handle_ordinals_codes_and_decimal_commas():
    assert v.fact_tokens("Due on the 15th, part HX-M300, 1er septembre") == ["15", "hx-m300", "1"]
    assert v.missing_facts("Revenue was 4.2 million euros", PASSAGES[2]["text"]) == []
    assert v.missing_facts("Revenue was 1 200 euros", "It cost 1200 euros.") == []


def test_source_labels_and_trailing_references_are_removed():
    assert v.strip_citations("It takes effect on 1 September [2], as stated in the policy.") == \
        "It takes effect on 1 September"
    assert v.strip_citations("[policy.pdf, page 1] Three days per week [1].") == "Three days per week"


def test_split_sentences_handles_lists_and_line_breaks():
    text = "Steps:\n- Mount the sensor.\n- Calibrate it. Then rinse.\n1. Done"
    assert v.split_sentences(text) == ["Steps:", "Mount the sensor.", "Calibrate it.", "Then rinse.", "Done"]


def test_no_passages_gives_an_empty_check():
    assert v.verify_answer("The battery lasts 18 months [1].", [], embed=fake_embed)["checked"] == 0
