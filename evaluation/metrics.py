"""Pure metric functions for the RAG evaluation (no Ollama, no Chroma)."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Sequence

Location = tuple[str, int]  # (source filename, page number)


def normalize(text: str) -> str:
    """Lowercase, strip accents and collapse whitespace for robust matching."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.replace(" ", " ").replace(" ", " ")
    text = text.replace("’", "'").lower()
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s+%", "%", text)
    return text.strip()


# ---------------------------------------------------------------------------
# Retrieval metrics
# ---------------------------------------------------------------------------

def _same_location(a: Location, b: Location) -> bool:
    return a[0].strip().lower() == b[0].strip().lower() and int(a[1]) == int(b[1])


def first_rank(retrieved: Sequence[Location], target: Location) -> int | None:
    """1-based rank of the first retrieved chunk at the target location."""
    for rank, location in enumerate(retrieved, start=1):
        if _same_location(location, target):
            return rank
    return None


def recall_at_k(
    retrieved: Sequence[Location],
    expected: Sequence[Location],
    k: int,
) -> float:
    """Fraction of expected (source, page) locations found in the top-k chunks."""
    if not expected:
        return 1.0
    top = list(retrieved)[:k]
    found = sum(1 for target in expected if first_rank(top, target) is not None)
    return found / len(expected)


def reciprocal_rank(
    retrieved: Sequence[Location],
    expected: Sequence[Location],
) -> float:
    """1 / rank of the first relevant chunk, or 0 if none is retrieved."""
    found = (first_rank(retrieved, target) for target in expected)
    ranks = [rank for rank in found if rank is not None]
    return 1.0 / min(ranks) if ranks else 0.0


def source_recall_at_k(
    retrieved: Sequence[Location],
    expected: Sequence[Location],
    k: int,
) -> float:
    """Like recall_at_k, but only the document has to match (page ignored)."""
    if not expected:
        return 1.0
    top_sources = {source.strip().lower() for source, _ in list(retrieved)[:k]}
    expected_sources = {source.strip().lower() for source, _ in expected}
    return len(expected_sources & top_sources) / len(expected_sources)


# ---------------------------------------------------------------------------
# Answer metrics
# ---------------------------------------------------------------------------

def keyword_score(answer: str, keyword_groups: Sequence[Sequence[str]]) -> float:
    """Fraction of expected facts present in the answer.

    Each group lists acceptable variants of one fact, e.g. ["4.2", "4,2"].
    """
    if not keyword_groups:
        return 1.0
    text = normalize(answer)
    matched = sum(
        1 for group in keyword_groups
        if any(normalize(variant) in text for variant in group)
    )
    return matched / len(keyword_groups)


_CITATION_RE = re.compile(
    r"\[\s*sources?\s*:\s*([^,\]]+?)\s*,\s*(?:page|p\.?)\s*(\d+)",
    re.IGNORECASE,
)


def extract_citations(answer: str) -> list[Location]:
    """Parse citations written as [Source: file.pdf, page N]."""
    return [(source.strip(), int(page)) for source, page in _CITATION_RE.findall(answer)]


def citation_correct(answer: str, expected: Sequence[Location]) -> bool:
    """True if the answer cites at least one expected (source, page)."""
    citations = extract_citations(answer)
    return any(
        _same_location(cited, target)
        for cited in citations
        for target in expected
    )


# Phrases (normalized: lowercase, no accents) that signal the model declined
# to answer because the information is not in the documents.
REFUSAL_PATTERNS = (
    "does not contain", "do not contain", "doesn't contain", "don't contain",
    "does not provide", "do not provide", "does not mention", "do not mention",
    "does not specify", "do not specify", "does not include",
    "not mentioned", "is not mentioned", "isn't mentioned", "no mention",
    "no information", "no relevant information", "not found",
    "couldn't find", "could not find", "cannot find", "can't find", "unable to find",
    "not available in", "not specified", "not provided", "not stated",
    "cannot answer", "can't answer", "cannot be answered", "unable to answer",
    "cannot provide", "can't provide", "unable to provide",
    "ne peux pas repondre", "ne peut pas repondre", "n'inclut pas", "n'incluent pas",
    "ne contient pas", "ne contiennent pas", "ne contient aucun", "ne contiennent aucun",
    "aucun element", "aucune donnee", "ne mentionne pas", "ne mentionnent pas",
    "ne precise pas", "ne precisent pas", "ne fournit pas", "ne fournissent pas",
    "n'est pas mentionne", "ne sont pas mentionne", "pas mentionne",
    "aucune information", "pas d'information", "aucune mention", "pas de mention",
    "introuvable", "je ne trouve pas", "je n'ai pas trouve", "impossible de repondre",
    "ne permet pas de repondre", "ne permettent pas de repondre",
)


def is_refusal(answer: str) -> bool:
    """Heuristic: does the answer say the information is not available?"""
    text = normalize(answer)
    return any(pattern in text for pattern in REFUSAL_PATTERNS)


# ---------------------------------------------------------------------------
# Aggregation helpers
# ---------------------------------------------------------------------------

def mean(values: Sequence[float]) -> float | None:
    return sum(values) / len(values) if values else None


def percentile(values: Sequence[float], q: float) -> float | None:
    """Linear-interpolated percentile, q in [0, 100]."""
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * q / 100
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction
