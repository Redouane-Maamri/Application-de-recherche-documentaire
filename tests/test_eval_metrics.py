import pytest

from evaluation import metrics

RETRIEVED = [("a.pdf", 2), ("b.pdf", 1), ("a.pdf", 3), ("c.pdf", 4)]


def test_normalize_strips_accents_case_and_spaces():
    assert metrics.normalize("  Télétravail :  50 %  ") == "teletravail : 50%"


def test_recall_at_k_single_and_multiple_targets():
    assert metrics.recall_at_k(RETRIEVED, [("b.pdf", 1)], 1) == 0.0
    assert metrics.recall_at_k(RETRIEVED, [("b.pdf", 1)], 2) == 1.0
    assert metrics.recall_at_k(RETRIEVED, [("a.pdf", 2), ("c.pdf", 4)], 3) == 0.5


def test_recall_is_case_insensitive_on_filenames():
    assert metrics.recall_at_k([("A.PDF", 2)], [("a.pdf", 2)], 1) == 1.0


def test_reciprocal_rank_uses_best_rank():
    assert metrics.reciprocal_rank(RETRIEVED, [("a.pdf", 3), ("b.pdf", 1)]) == 0.5
    assert metrics.reciprocal_rank(RETRIEVED, [("z.pdf", 1)]) == 0.0


def test_source_recall_ignores_page():
    assert metrics.source_recall_at_k(RETRIEVED, [("b.pdf", 9)], 2) == 1.0
    assert metrics.source_recall_at_k(RETRIEVED, [("c.pdf", 4)], 3) == 0.0


def test_keyword_score_accepts_variants_and_accents():
    answer = "Le chiffre d'affaires est de 4,2 M€ ; l'étalonnage a échoué."
    assert metrics.keyword_score(answer, [["4.2", "4,2"]]) == 1.0
    assert metrics.keyword_score(answer, [["etalonnage"], ["58"]]) == 0.5
    assert metrics.keyword_score("anything", []) == 1.0


def test_extract_and_check_citations():
    answer = "Answer [Source: aquasense_manual_en.pdf, page 2] and [source: x.pdf, p. 7]."
    assert metrics.extract_citations(answer) == [
        ("aquasense_manual_en.pdf", 2),
        ("x.pdf", 7),
    ]
    assert metrics.citation_correct(answer, [("aquasense_manual_en.pdf", 2)])
    assert not metrics.citation_correct(answer, [("aquasense_manual_en.pdf", 3)])


@pytest.mark.parametrize("answer", [
    "The provided context does not contain the price.",
    "Les documents ne précisent pas le salaire moyen.",
    "Je n'ai pas trouvé cette information.",
    "Le document n'inclut pas de détails sur les salaires.",
    "La documentation ne contient aucun élément concernant un numéro de téléphone.",
    "I couldn't find relevant information in the indexed documents.",
])
def test_is_refusal_detects_refusals(answer):
    assert metrics.is_refusal(answer)


def test_is_refusal_ignores_normal_answers():
    assert not metrics.is_refusal("The battery lasts up to 18 months [Source: a.pdf, page 1].")


def test_percentile_and_mean():
    assert metrics.percentile([1, 2, 3, 4], 50) == 2.5
    assert metrics.percentile([], 50) is None
    assert metrics.mean([1.0, 0.0]) == 0.5
