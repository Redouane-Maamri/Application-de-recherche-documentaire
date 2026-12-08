# RAG evaluation — verification

- Date: 2026-12-08T17:15:36+00:00 · commit `e7d49068`
- Models: `qwen2.5:3b` + `nomic-embed-text` · chunks 1000/150 · app top-k 5
- Index: 11 documents, 633 chunks (distractors: True)
- Questions: 30 (25 answerable, 5 unanswerable)

## Retrieval (answerable questions)

| Recall@1 | Recall@3 | Recall@5 | Doc recall@3 | MRR | Latency p50 |
|---|---|---|---|---|---|
| 62% | 94% | 100% | 94% | 0.81 | 98.25 ms |

## Generation

| Overall accuracy | Answer accuracy | Keyword score | Citation accuracy | False refusals | Correct abstentions | Latency p50 / p95 |
|---|---|---|---|---|---|---|
| 93% | 92% | 94% | 68% | 4% | 100% | 14.70 s / 25.83 s |

## Accuracy by question type

| Type | N | Accuracy |
|---|---|---|
| cross_document | 3 | 67% |
| factual | 14 | 93% |
| filtered | 4 | 100% |
| multi_passage | 4 | 100% |
| unanswerable | 5 | 100% |

## Per question

| ID | Type | Recall@3 | Keywords | Cited | Refused | Correct | Time (s) |
|---|---|---|---|---|---|---|---|
| q01 | factual | 100% | 100% | ✓ | ✗ | ✓ | 17.04 |
| q02 | factual | 100% | 100% | ✓ | ✗ | ✓ | 38.89 |
| q03 | factual | 100% | 100% | ✗ | ✗ | ✓ | 25.16 |
| q04 | factual | 100% | 100% | ✓ | ✗ | ✓ | 25.4 |
| q05 | factual | 100% | 100% | ✓ | ✗ | ✓ | 19.01 |
| q06 | factual | 100% | 100% | ✓ | ✗ | ✓ | 15.15 |
| q07 | factual | 100% | 100% | ✗ | ✗ | ✓ | 14.92 |
| q08 | factual | 100% | 100% | ✓ | ✗ | ✓ | 16.43 |
| q09 | factual | 100% | 100% | ✓ | ✗ | ✓ | 11.14 |
| q10 | factual | 100% | 100% | ✓ | ✗ | ✓ | 8.26 |
| q11 | factual | 100% | 100% | ✗ | ✗ | ✓ | 9.3 |
| q12 | factual | 100% | 100% | ✓ | ✗ | ✓ | 15.3 |
| q13 | factual | 100% | 0% | ✗ | ✗ | ✗ | 26.18 |
| q14 | factual | 0% | 100% | ✗ | ✗ | ✓ | 17.31 |
| q15 | filtered | 100% | 100% | ✗ | ✗ | ✓ | 8.51 |
| q16 | filtered | 100% | 100% | ✗ | ✗ | ✓ | 7.23 |
| q17 | filtered | 100% | 100% | ✗ | ✗ | ✓ | 10.03 |
| q18 | filtered | 100% | 100% | ✓ | ✗ | ✓ | 17.58 |
| q19 | multi_passage | 100% | 100% | ✓ | ✗ | ✓ | 15.11 |
| q20 | multi_passage | 100% | 100% | ✓ | ✗ | ✓ | 15.56 |
| q21 | multi_passage | 100% | 100% | ✓ | ✗ | ✓ | 11.82 |
| q22 | multi_passage | 100% | 100% | ✓ | ✗ | ✓ | 14.47 |
| q23 | cross_document | 100% | 100% | ✓ | ✗ | ✓ | 14.0 |
| q24 | cross_document | 50% | 50% | ✓ | ✓ | ✗ | 15.07 |
| q25 | cross_document | 100% | 100% | ✓ | ✗ | ✓ | 8.94 |
| q26 | unanswerable | — | — | — | ✓ | ✓ | 7.78 |
| q27 | unanswerable | — | — | — | ✓ | ✓ | 8.24 |
| q28 | unanswerable | — | — | — | ✓ | ✓ | 8.29 |
| q29 | unanswerable | — | — | — | ✓ | ✓ | 0.05 |
| q30 | unanswerable | — | — | — | ✓ | ✓ | 12.27 |

## Failed cases

**q13** (factual) — Quelle valeur de k est recommandée pour la validation croisée dans le cours ENG-342 ?
- Expected: [('ml_course_notes_fr.pdf', 3)] · retrieved top-3: [('ml_course_notes_fr.pdf', 1), ('ml_course_notes_fr.pdf', 3), ('politique_teletravail_fr.pdf', 1)]
- Answer: La valeur de k recommandée pour la validation croisée stratefiée dans le cours ENG-342 est [Source: politique_teletravail_fr.pdf, page 1].

**q24** (cross_document) — Quelle est la durée de garantie de l'AquaSense 300 et quelle est la version de la politique de télétravail d'Atlas Conseil ?
- Expected: [('aquasense_manual_en.pdf', 4), ('politique_teletravail_fr.pdf', 1)] · retrieved top-3: [('politique_teletravail_fr.pdf', 1), ('politique_teletravail_fr.pdf', 2), ('politique_teletravail_fr.pdf', 3)]
- Answer: La durée de garantie de l'AquaSense 300 est de 2 ans, comme indiqué à la page [Source: aquasense_manual_en.pdf, page 4] du manuel utilisateur.  Pour la politique de télétravail d'Atlas Conseil, la durée n'est pas directement mentionnée dans les documents fournis. La dernière version de la politique de télétravail d'Atlas Conseil est indiquée sur la page [Source: politique_teletravail_fr.pdf, page …

