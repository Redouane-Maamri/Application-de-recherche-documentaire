# RAG evaluation — after_summary_fix

- Date: 2026-12-03T20:12:39+00:00 · commit `04d56ef1`
- Models: `qwen2.5:3b` + `nomic-embed-text` · chunks 1000/150 · app top-k 5
- Index: 11 documents, 633 chunks (distractors: True)
- Questions: 30 (25 answerable, 5 unanswerable)

## Retrieval (answerable questions)

| Recall@1 | Recall@3 | Recall@5 | Doc recall@3 | MRR | Latency p50 |
|---|---|---|---|---|---|
| 62% | 94% | 100% | 94% | 0.81 | 528.90 ms |

## Generation

| Overall accuracy | Answer accuracy | Keyword score | Citation accuracy | False refusals | Correct abstentions | Latency p50 / p95 |
|---|---|---|---|---|---|---|
| 97% | 96% | 98% | 64% | 0% | 100% | 5.95 s / 9.78 s |

## Accuracy by question type

| Type | N | Accuracy |
|---|---|---|
| cross_document | 3 | 67% |
| factual | 14 | 100% |
| filtered | 4 | 100% |
| multi_passage | 4 | 100% |
| unanswerable | 5 | 100% |

## Per question

| ID | Type | Recall@3 | Keywords | Cited | Refused | Correct | Time (s) |
|---|---|---|---|---|---|---|---|
| q01 | factual | 100% | 100% | ✓ | ✗ | ✓ | 7.92 |
| q02 | factual | 100% | 100% | ✓ | ✗ | ✓ | 4.44 |
| q03 | factual | 100% | 100% | ✗ | ✗ | ✓ | 4.89 |
| q04 | factual | 100% | 100% | ✓ | ✗ | ✓ | 3.46 |
| q05 | factual | 100% | 100% | ✓ | ✗ | ✓ | 6.59 |
| q06 | factual | 100% | 100% | ✓ | ✗ | ✓ | 5.22 |
| q07 | factual | 100% | 100% | ✗ | ✗ | ✓ | 5.98 |
| q08 | factual | 100% | 100% | ✓ | ✗ | ✓ | 6.06 |
| q09 | factual | 100% | 100% | ✓ | ✗ | ✓ | 5.75 |
| q10 | factual | 100% | 100% | ✓ | ✗ | ✓ | 4.01 |
| q11 | factual | 100% | 100% | ✗ | ✗ | ✓ | 17.82 |
| q12 | factual | 100% | 100% | ✓ | ✗ | ✓ | 5.92 |
| q13 | factual | 100% | 100% | ✗ | ✗ | ✓ | 4.95 |
| q14 | factual | 0% | 100% | ✗ | ✗ | ✓ | 6.31 |
| q15 | filtered | 100% | 100% | ✗ | ✗ | ✓ | 3.21 |
| q16 | filtered | 100% | 100% | ✗ | ✗ | ✓ | 3.27 |
| q17 | filtered | 100% | 100% | ✗ | ✗ | ✓ | 4.69 |
| q18 | filtered | 100% | 100% | ✓ | ✗ | ✓ | 8.0 |
| q19 | multi_passage | 100% | 100% | ✓ | ✗ | ✓ | 7.85 |
| q20 | multi_passage | 100% | 100% | ✓ | ✗ | ✓ | 10.04 |
| q21 | multi_passage | 100% | 100% | ✓ | ✗ | ✓ | 6.92 |
| q22 | multi_passage | 100% | 100% | ✓ | ✗ | ✓ | 9.22 |
| q23 | cross_document | 100% | 100% | ✓ | ✗ | ✓ | 6.84 |
| q24 | cross_document | 50% | 50% | ✗ | ✗ | ✗ | 9.46 |
| q25 | cross_document | 100% | 100% | ✓ | ✗ | ✓ | 6.16 |
| q26 | unanswerable | — | — | — | ✓ | ✓ | 7.56 |
| q27 | unanswerable | — | — | — | ✓ | ✓ | 5.61 |
| q28 | unanswerable | — | — | — | ✓ | ✓ | 5.36 |
| q29 | unanswerable | — | — | — | ✓ | ✓ | 0.06 |
| q30 | unanswerable | — | — | — | ✓ | ✓ | 5.31 |

## Failed cases

**q24** (cross_document) — Quelle est la durée de garantie de l'AquaSense 300 et quelle est la version de la politique de télétravail d'Atlas Conseil ?
- Expected: [('aquasense_manual_en.pdf', 4), ('politique_teletravail_fr.pdf', 1)] · retrieved top-3: [('politique_teletravail_fr.pdf', 1), ('politique_teletravail_fr.pdf', 2), ('politique_teletravail_fr.pdf', 3)]
- Answer: La durée de garantie de l'AquaSense 300 est de 2 ans, comme indiqué sur la page 4 du document "aquasense_manual_en.pdf".  Pour la politique de télétravail d'Atlas Conseil, elle couvre les conditions pour le télétravail jusqu'à septembre 2026. C'est ce qui est mentionné à la page 1 du document "politique_teletravail_fr.pdf".

