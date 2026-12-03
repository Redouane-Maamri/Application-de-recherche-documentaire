# RAG evaluation — after_guardrails

- Date: 2026-12-03T19:33:38+00:00 · commit `921a6d00`
- Models: `qwen2.5:3b` + `nomic-embed-text` · chunks 1000/150 · app top-k 5
- Index: 11 documents, 633 chunks (distractors: True)
- Questions: 30 (25 answerable, 5 unanswerable)

## Retrieval (answerable questions)

| Recall@1 | Recall@3 | Recall@5 | Doc recall@3 | MRR | Latency p50 |
|---|---|---|---|---|---|
| 62% | 94% | 100% | 94% | 0.81 | 600.50 ms |

## Generation

| Overall accuracy | Answer accuracy | Keyword score | Citation accuracy | False refusals | Correct abstentions | Latency p50 / p95 |
|---|---|---|---|---|---|---|
| 97% | 96% | 98% | 76% | 0% | 100% | 5.86 s / 11.93 s |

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
| q01 | factual | 100% | 100% | ✓ | ✗ | ✓ | 11.52 |
| q02 | factual | 100% | 100% | ✓ | ✗ | ✓ | 4.99 |
| q03 | factual | 100% | 100% | ✓ | ✗ | ✓ | 5.54 |
| q04 | factual | 100% | 100% | ✓ | ✗ | ✓ | 4.02 |
| q05 | factual | 100% | 100% | ✓ | ✗ | ✓ | 7.06 |
| q06 | factual | 100% | 100% | ✓ | ✗ | ✓ | 5.63 |
| q07 | factual | 100% | 100% | ✓ | ✗ | ✓ | 5.9 |
| q08 | factual | 100% | 100% | ✓ | ✗ | ✓ | 8.76 |
| q09 | factual | 100% | 100% | ✓ | ✗ | ✓ | 8.6 |
| q10 | factual | 100% | 100% | ✓ | ✗ | ✓ | 4.93 |
| q11 | factual | 100% | 100% | ✗ | ✗ | ✓ | 5.76 |
| q12 | factual | 100% | 100% | ✓ | ✗ | ✓ | 6.03 |
| q13 | factual | 100% | 100% | ✗ | ✗ | ✓ | 4.79 |
| q14 | factual | 0% | 100% | ✗ | ✗ | ✓ | 6.43 |
| q15 | filtered | 100% | 100% | ✗ | ✗ | ✓ | 3.36 |
| q16 | filtered | 100% | 100% | ✗ | ✗ | ✓ | 4.04 |
| q17 | filtered | 100% | 100% | ✗ | ✗ | ✓ | 7.98 |
| q18 | filtered | 100% | 100% | ✓ | ✗ | ✓ | 12.26 |
| q19 | multi_passage | 100% | 100% | ✓ | ✗ | ✓ | 9.15 |
| q20 | multi_passage | 100% | 100% | ✓ | ✗ | ✓ | 9.5 |
| q21 | multi_passage | 100% | 100% | ✓ | ✗ | ✓ | 6.39 |
| q22 | multi_passage | 100% | 100% | ✓ | ✗ | ✓ | 14.68 |
| q23 | cross_document | 100% | 100% | ✓ | ✗ | ✓ | 8.17 |
| q24 | cross_document | 50% | 50% | ✓ | ✗ | ✗ | 10.46 |
| q25 | cross_document | 100% | 100% | ✓ | ✗ | ✓ | 5.82 |
| q26 | unanswerable | — | — | — | ✓ | ✓ | 4.61 |
| q27 | unanswerable | — | — | — | ✓ | ✓ | 5.42 |
| q28 | unanswerable | — | — | — | ✓ | ✓ | 5.61 |
| q29 | unanswerable | — | — | — | ✓ | ✓ | 0.04 |
| q30 | unanswerable | — | — | — | ✓ | ✓ | 5.8 |

## Failed cases

**q24** (cross_document) — Quelle est la durée de garantie de l'AquaSense 300 et quelle est la version de la politique de télétravail d'Atlas Conseil ?
- Expected: [['aquasense_manual_en.pdf', 4], ['politique_teletravail_fr.pdf', 1]] · retrieved top-3: [['politique_teletravail_fr.pdf', 1], ['politique_teletravail_fr.pdf', 2], ['politique_teletravail_fr.pdf', 3]]
- Answer: La durée de garantie de l'AquaSense 300 est de 2 ans, comme indiqué à la page [Source: aquasense_manual_en.pdf, page 4] du manuel utilisateur.  Pour la politique de télétravail d'Atlas Conseil, elle couvre les conditions pour le télétravail jusqu'à la date de mise en œuvre prévue, qui est au 1er septembre 2026. Cela se trouve à la page [Source: politique_teletravail_fr.pdf, page 1].

