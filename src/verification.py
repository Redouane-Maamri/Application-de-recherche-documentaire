"""Answer verification: check every sentence of an answer against the passage it cites.

Most RAG assistants show a source next to the answer but never check that the
source says what the answer says. DocuMind does: each sentence of the answer is
compared with the sentences of the passages it cites, on two signals.

* Meaning: cosine similarity between the embeddings of the answer sentence and of
  each source sentence (same local model as the search, nomic-embed-text).
* Exact facts: every number, date, code or amount of the answer sentence
  (``HX-M300``, ``18``, ``4,2``) must appear in the cited passage.

A sentence is "verified" when both hold for a cited passage. When the proof is in
another passage of the context, the citation is reported as wrong, with the right
file and page. Sentences that only say the information is missing are not claims.
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable, Sequence

from src.vector_store import embed_texts

# Calibrated on the 30 reference questions (see results/eval/verification.md): correct
# claims score >= 0.76 even when the answer is French and the source English.
VERIFIED_SIMILARITY = 0.75
PARTIAL_SIMILARITY = 0.60

VERIFIED = "verified"
WRONG_CITATION = "wrong_citation"
PARTIAL = "partial"
UNSUPPORTED = "unsupported"

_CITATION_RE = re.compile(r"\[(\d+(?:\s*[,;]\s*\d+)*)\]")
_SENTENCE_END_RE = re.compile(r"(?<=[.!?])\s+(?=[A-ZÀ-Ý0-9«\"(*-])")
_LIST_MARK_RE = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+")
# Tokens that carry an exact fact: anything containing a digit (18, 4,2, 2026, HX-M300).
_FACT_RE = re.compile(r"[\w€$£%][\w€$£%.,/:-]*")
_SPACE_IN_NUMBER_RE = re.compile(r"(?<=\d)[\s  ](?=\d)")
# Sentences that only report missing information are not claims to verify.
_NO_CLAIM_RE = re.compile(
    r"(do(es)? not (contain|mention|provide|include|specify|define)|"
    r"not (directly |explicitly |clearly )?"
    r"(found|mentioned|provided|specified|defined|stated|described|explained)|"
    r"no (information|mention|details?|answer)|couldn't find|could not find|"
    r"(cannot|can't|could not) be (derived|determined|answered|found|inferred)|"
    r"ne (contien|mentionn|précis|fourni|donn|défini)\w*|pas (directement |explicitement )?"
    r"(trouvé|mentionné|précisé|indiqué|défini|décrit|expliqué)|"
    r"aucune (information|mention|précision))",
    re.IGNORECASE,
)
_MIN_CLAIM_WORDS = 3
# Source labels the model sometimes writes itself: "[file.pdf, page 3]", "(file.pdf, page 3)".
_SOURCE_LABEL_RE = re.compile(r"\[[^\]]*\]|\([^()]*\bpages?\s*\d+[^()]*\)", re.IGNORECASE)
# "..., as stated in the manual" adds nothing to verify.
_TRAILING_META_RE = re.compile(
    r",?\s*(as|which is|this is) (directly )?(stated|mentioned|indicated|shown|written) (in|on|by)\b.*$"
    r"|,?\s*comme (indiqué|mentionné|précisé)\b.*$",
    re.IGNORECASE,
)
# Sentences about the answer itself, not facts: "This information is stated in...".
_META_RE = re.compile(
    r"^(this|the|that) (information|answer|passage)\b|^(cette|l'|l’)\s*(information|réponse)\b"
    r"|^(these|ces) (formulas|formules|informations?)\b.*\b(presented|présentées|given|données)\b",
    re.IGNORECASE,
)
# Ordinal suffixes: 15th, 1st, 1er, 2e are the numbers 15, 1, 1, 2.
_ORDINAL_RE = re.compile(r"(?<=\d)(st|nd|rd|th|er|ère|ème|e)\b", re.IGNORECASE)

Embed = Callable[[list[str]], list[list[float]]]


def split_sentences(text: str) -> list[str]:
    """Split a text into sentences, also on line breaks and list items."""
    sentences = []
    for line in text.splitlines():
        line = _LIST_MARK_RE.sub("", line).strip()
        sentences += [part.strip() for part in _SENTENCE_END_RE.split(line) if part.strip()]
    return sentences


def cited_numbers(sentence: str) -> list[int]:
    numbers: list[int] = []
    for group in _CITATION_RE.findall(sentence):
        numbers += [int(n) for n in re.split(r"\s*[,;]\s*", group)]
    return numbers


def strip_citations(sentence: str) -> str:
    text = _SOURCE_LABEL_RE.sub("", sentence)
    text = _TRAILING_META_RE.sub("", text.rstrip(". "))
    return re.sub(r"\s+([.,;:!?])", r"\1", text).strip(" ,;")


def is_claim(text: str, cited: bool) -> bool:
    """A sentence states a fact to check (not an intro, a reference or a 'not found')."""
    if len(text.split()) < _MIN_CLAIM_WORDS or text.endswith(":"):
        return False
    if _META_RE.search(text):
        return False
    return not (_NO_CLAIM_RE.search(text) and not cited)


def _normalize(text: str) -> str:
    text = _ORDINAL_RE.sub("", _SPACE_IN_NUMBER_RE.sub("", text.lower()))
    return text.replace("‑", "-").replace("–", "-")


def fact_tokens(sentence: str) -> list[str]:
    """Exact facts of a sentence: tokens containing a digit, normalised."""
    tokens = []
    for token in _FACT_RE.findall(_normalize(sentence)):
        token = token.strip(".,:/-")
        if any(c.isdigit() for c in token):
            tokens.append(token)
    return tokens


def _fact_present(token: str, text: str) -> bool:
    if token in text:
        return True
    # 4,2 and 4.2 are the same number.
    swapped = token.replace(",", "§").replace(".", ",").replace("§", ".")
    return swapped in text


def missing_facts(sentence: str, passage_text: str) -> list[str]:
    text = _normalize(passage_text)
    return [t for t in fact_tokens(sentence) if not _fact_present(t, text)]


def _unit(vector: Sequence[float]) -> list[float]:
    norm = math.sqrt(sum(x * x for x in vector)) or 1.0
    return [x / norm for x in vector]


def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


def _embed(texts: list[str]) -> list[list[float]]:
    return embed_texts(texts, kind="document")


def verify_answer(raw_answer: str, passages: Sequence[dict], embed: Embed = _embed) -> dict:
    """Verify each sentence of ``raw_answer`` (with ``[n]`` markers) against ``passages``.

    ``passages`` are the numbered passages given to the model, in order ([1] is
    ``passages[0]``). Returns the per-sentence results and a summary.
    """
    claims: list[dict] = []
    for sentence in split_sentences(raw_answer):
        text = strip_citations(sentence)
        numbers = [n for n in cited_numbers(sentence) if 1 <= n <= len(passages)]
        if not is_claim(text, bool(numbers)):
            continue
        claims.append({"text": text, "cited": numbers})

    if not claims or not passages:
        return {"claims": [], "checked": 0, "verified": 0, "score": None}

    source_sentences = [
        (index, sentence)
        for index, passage in enumerate(passages, start=1)
        for sentence in split_sentences(passage["text"])
        if len(sentence.split()) >= _MIN_CLAIM_WORDS
    ]
    vectors = [_unit(v) for v in embed([c["text"] for c in claims] + [s for _, s in source_sentences])]
    claim_vectors, source_vectors = vectors[:len(claims)], vectors[len(claims):]

    results = []
    for claim, claim_vector in zip(claims, claim_vectors, strict=True):
        scored = [
            (_cosine(claim_vector, vector), index, sentence)
            for (index, sentence), vector in zip(source_sentences, source_vectors, strict=True)
        ]
        cited = claim["cited"] or list(range(1, len(passages) + 1))
        best_cited = max((s for s in scored if s[1] in cited), default=(0.0, cited[0], ""))
        best_any = max(scored, default=best_cited)

        def facts_ok(index: int, text: str = claim["text"]) -> bool:
            return not missing_facts(text, passages[index - 1]["text"])

        similarity, index, evidence = best_cited
        missing = missing_facts(claim["text"], " ".join(passages[i - 1]["text"] for i in cited))
        if similarity >= VERIFIED_SIMILARITY and not missing:
            status = VERIFIED
        elif (best_any[1] not in cited and best_any[0] >= VERIFIED_SIMILARITY
              and facts_ok(best_any[1])):
            status = WRONG_CITATION
            similarity, index, evidence = best_any
            missing = []
        elif similarity >= PARTIAL_SIMILARITY and not missing:
            status = PARTIAL
        else:
            status = UNSUPPORTED

        passage = passages[index - 1]
        results.append({
            "text": claim["text"],
            "status": status,
            "similarity": round(similarity, 3),
            "missing_facts": missing,
            "cited": [(passages[i - 1]["source"], passages[i - 1]["page"]) for i in claim["cited"]],
            "evidence": {"source": passage["source"], "page": passage["page"], "sentence": evidence},
        })

    verified = sum(r["status"] == VERIFIED for r in results)
    return {
        "claims": results,
        "checked": len(results),
        "verified": verified,
        "score": round(verified / len(results), 3),
    }
