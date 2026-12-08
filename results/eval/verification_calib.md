# RAG evaluation — verification_calib

- Date: 2026-12-08T17:07:09+00:00 · commit `e7d49068`
- Models: `qwen2.5:3b` + `nomic-embed-text` · chunks 1000/150 · app top-k 5
- Index: 11 documents, 633 chunks (distractors: True)
- Questions: 30 (25 answerable, 5 unanswerable)

## Retrieval (answerable questions)

| Recall@1 | Recall@3 | Recall@5 | Doc recall@3 | MRR | Latency p50 |
|---|---|---|---|---|---|
| 62% | 94% | 100% | 94% | 0.81 | 101.20 ms |

## Generation

| Overall accuracy | Answer accuracy | Keyword score | Citation accuracy | False refusals | Correct abstentions | Latency p50 / p95 |
|---|---|---|---|---|---|---|
| 97% | 96% | 98% | 80% | 0% | 100% | 12.74 s / 19.69 s |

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
| q01 | factual | 100% | 100% | ✓ | ✗ | ✓ | 18.12 |
| q02 | factual | 100% | 100% | ✓ | ✗ | ✓ | 12.65 |
| q03 | factual | 100% | 100% | ✓ | ✗ | ✓ | 9.28 |
| q04 | factual | 100% | 100% | ✓ | ✗ | ✓ | 7.46 |
| q05 | factual | 100% | 100% | ✓ | ✗ | ✓ | 19.73 |
| q06 | factual | 100% | 100% | ✓ | ✗ | ✓ | 10.16 |
| q07 | factual | 100% | 100% | ✓ | ✗ | ✓ | 8.91 |
| q08 | factual | 100% | 100% | ✓ | ✗ | ✓ | 9.11 |
| q09 | factual | 100% | 100% | ✓ | ✗ | ✓ | 16.11 |
| q10 | factual | 100% | 100% | ✓ | ✗ | ✓ | 15.7 |
| q11 | factual | 100% | 100% | ✗ | ✗ | ✓ | 16.86 |
| q12 | factual | 100% | 100% | ✓ | ✗ | ✓ | 12.69 |
| q13 | factual | 100% | 100% | ✓ | ✗ | ✓ | 10.54 |
| q14 | factual | 0% | 100% | ✗ | ✗ | ✓ | 12.94 |
| q15 | filtered | 100% | 100% | ✗ | ✗ | ✓ | 6.88 |
| q16 | filtered | 100% | 100% | ✗ | ✗ | ✓ | 5.39 |
| q17 | filtered | 100% | 100% | ✗ | ✗ | ✓ | 9.23 |
| q18 | filtered | 100% | 100% | ✓ | ✗ | ✓ | 10.93 |
| q19 | multi_passage | 100% | 100% | ✓ | ✗ | ✓ | 13.33 |
| q20 | multi_passage | 100% | 100% | ✓ | ✗ | ✓ | 24.85 |
| q21 | multi_passage | 100% | 100% | ✓ | ✗ | ✓ | 18.61 |
| q22 | multi_passage | 100% | 100% | ✓ | ✗ | ✓ | 18.54 |
| q23 | cross_document | 100% | 100% | ✓ | ✗ | ✓ | 14.27 |
| q24 | cross_document | 50% | 50% | ✓ | ✗ | ✗ | 12.73 |
| q25 | cross_document | 100% | 100% | ✓ | ✗ | ✓ | 9.05 |
| q26 | unanswerable | — | — | — | ✓ | ✓ | 15.8 |
| q27 | unanswerable | — | — | — | ✓ | ✓ | 12.75 |
| q28 | unanswerable | — | — | — | ✓ | ✓ | 19.64 |
| q29 | unanswerable | — | — | — | ✓ | ✓ | 0.07 |
| q30 | unanswerable | — | — | — | ✓ | ✓ | 14.26 |

## Failed cases

**q24** (cross_document) — Quelle est la durée de garantie de l'AquaSense 300 et quelle est la version de la politique de télétravail d'Atlas Conseil ?
- Expected: [('aquasense_manual_en.pdf', 4), ('politique_teletravail_fr.pdf', 1)] · retrieved top-3: [('politique_teletravail_fr.pdf', 1), ('politique_teletravail_fr.pdf', 2), ('politique_teletravail_fr.pdf', 3)]
- Answer: La durée de garantie de l'AquaSense 300 est de 2 ans, comme indiqué à la page [Source: aquasense_manual_en.pdf, page 4] du manuel utilisateur.  Pour la politique de télétravail d'Atlas Conseil, la durée n'est pas directement mentionnée dans les documents fournis. La dernière version de cette politique est révisée chaque année par la direction des ressources humaines, selon le passage [Source: poli…

