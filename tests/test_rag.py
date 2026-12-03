from types import SimpleNamespace

import pytest

from src import rag

PASSAGES = [
    {"text": "Battery lasts 18 months.", "source": "manual.pdf", "page": 1, "distance": 0.2},
    {"text": "Calibrate with pH 4.01.", "source": "manual.pdf", "page": 2, "distance": 0.3},
    {"text": "Revenue was 4.2 M EUR.", "source": "report.pdf", "page": 1, "distance": 0.4},
]


@pytest.mark.parametrize("question, expected", [
    ("List all error codes", True),
    ("Quels sont tous les équipements fournis ?", True),
    ("How do I install the sensor?", False),     # regression: "install" contains "all "
    ("What is the overall margin?", False),
    ("Is it a small company?", False),
])
def test_exhaustive_detection_uses_whole_words(question, expected):
    assert rag.is_exhaustive_request(question) is expected


def test_not_found_message_follows_question_language():
    assert rag.not_found_message("Quel est le prix ?") == rag.NOT_FOUND_FR
    assert rag.not_found_message("What is the price?") == rag.NOT_FOUND_EN


def test_build_context_numbers_passages_and_respects_budget():
    context, used, truncated = rag.build_context(PASSAGES, max_chars=10_000)
    assert "[1] (manual.pdf, page 1)" in context
    assert "[3] (report.pdf, page 1)" in context
    assert len(used) == 3 and not truncated

    context, used, truncated = rag.build_context(PASSAGES, max_chars=60)
    assert len(used) == 1 and truncated


def test_build_context_always_keeps_at_least_one_passage():
    _, used, _ = rag.build_context(PASSAGES, max_chars=1)
    assert len(used) == 1


def test_resolve_citations_maps_numbers_to_sources():
    answer, cited = rag.resolve_citations("18 months [1], 4.2 M [3][1] and [1, 2].", PASSAGES)
    assert "[Source: manual.pdf, page 1]" in answer
    assert "[Source: report.pdf, page 1]" in answer
    assert "[Source: manual.pdf, page 2]" in answer
    assert [(p["source"], p["page"]) for p in cited] == [
        ("manual.pdf", 1), ("report.pdf", 1), ("manual.pdf", 2),
    ]


def test_resolve_citations_leaves_invalid_numbers_untouched():
    answer, cited = rag.resolve_citations("See [7].", PASSAGES)
    assert answer == "See [7]." and cited == []


@pytest.fixture
def fake_backend(monkeypatch, tmp_path):
    calls = {"chat": 0}

    def fake_chat(**kwargs):
        calls["chat"] += 1
        calls["messages"] = kwargs["messages"]
        return SimpleNamespace(message=SimpleNamespace(content="It lasts 18 months [1]."))

    monkeypatch.setattr(rag.ollama, "chat", fake_chat)
    monkeypatch.setattr(rag, "search_chunks", lambda *a, **k: list(PASSAGES))
    monkeypatch.setattr(rag, "log_event", lambda *a, **k: None)
    return calls


def test_answer_question_returns_resolved_citations(fake_backend):
    result = rag.answer_question("How long does the battery last?")
    assert "[Source: manual.pdf, page 1]" in result["answer"]
    assert result["citations"][0]["page"] == 1
    assert not result["abstained"]
    assert "untrusted" in fake_backend["messages"][0]["content"]
    assert "<documents>" in fake_backend["messages"][1]["content"]


def test_answer_question_abstains_without_llm_when_passages_are_far(fake_backend, monkeypatch):
    monkeypatch.setattr(rag, "settings", rag.settings.__class__(max_distance=0.1))
    result = rag.answer_question("What is the price?")
    assert result["abstained"] and result["answer"] == rag.NOT_FOUND_EN
    assert fake_backend["chat"] == 0


def test_answer_question_rejects_empty_question():
    with pytest.raises(ValueError):
        rag.answer_question("   ")
