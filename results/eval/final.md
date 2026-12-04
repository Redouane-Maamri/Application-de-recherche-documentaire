# RAG evaluation — final

- Date: 2026-12-03T21:38:24+00:00 · commit `8d293722`
- Models: `qwen2.5:3b` + `nomic-embed-text` · chunks 1000/150 · app top-k 5
- Index: 11 documents, 633 chunks (distractors: True)
- Questions: 30 (25 answerable, 5 unanswerable)

## Retrieval (answerable questions)

| Recall@1 | Recall@3 | Recall@5 | Doc recall@3 | MRR | Latency p50 |
|---|---|---|---|---|---|
| 62% | 94% | 100% | 94% | 0.81 | 438.90 ms |

## Generation

| Overall accuracy | Answer accuracy | Keyword score | Citation accuracy | False refusals | Correct abstentions | Latency p50 / p95 |
|---|---|---|---|---|---|---|
| 93% | 92% | 94% | 68% | 0% | 100% | 5.32 s / 9.35 s |

## Accuracy by question type

| Type | N | Accuracy |
|---|---|---|
| cross_document | 3 | 100% |
| factual | 14 | 93% |
| filtered | 4 | 100% |
| multi_passage | 4 | 75% |
| unanswerable | 5 | 100% |

## Per question

| ID | Type | Recall@3 | Keywords | Cited | Refused | Correct | Time (s) |
|---|---|---|---|---|---|---|---|
| q01 | factual | 100% | 100% | ✓ | ✗ | ✓ | 10.01 |
| q02 | factual | 100% | 100% | ✓ | ✗ | ✓ | 4.72 |
| q03 | factual | 100% | 100% | ✓ | ✗ | ✓ | 5.26 |
| q04 | factual | 100% | 100% | ✓ | ✗ | ✓ | 3.69 |
| q05 | factual | 100% | 100% | ✓ | ✗ | ✓ | 6.93 |
| q06 | factual | 100% | 100% | ✓ | ✗ | ✓ | 5.85 |
| q07 | factual | 100% | 100% | ✗ | ✗ | ✓ | 5.59 |
| q08 | factual | 100% | 100% | ✓ | ✗ | ✓ | 5.64 |
| q09 | factual | 100% | 100% | ✓ | ✗ | ✓ | 5.62 |
| q10 | factual | 100% | 100% | ✓ | ✗ | ✓ | 3.95 |
| q11 | factual | 100% | 100% | ✗ | ✗ | ✓ | 5.38 |
| q12 | factual | 100% | 100% | ✓ | ✗ | ✓ | 5.7 |
| q13 | factual | 100% | 0% | ✗ | ✗ | ✗ | 4.25 |
| q14 | factual | 0% | 100% | ✗ | ✗ | ✓ | 5.81 |
| q15 | filtered | 100% | 100% | ✗ | ✗ | ✓ | 3.0 |
| q16 | filtered | 100% | 100% | ✗ | ✗ | ✓ | 3.04 |
| q17 | filtered | 100% | 100% | ✗ | ✗ | ✓ | 4.24 |
| q18 | filtered | 100% | 100% | ✓ | ✗ | ✓ | 6.97 |
| q19 | multi_passage | 100% | 100% | ✓ | ✗ | ✓ | 7.55 |
| q20 | multi_passage | 100% | 100% | ✓ | ✗ | ✓ | 9.63 |
| q21 | multi_passage | 100% | 50% | ✓ | ✗ | ✗ | 4.35 |
| q22 | multi_passage | 100% | 100% | ✓ | ✗ | ✓ | 9.0 |
| q23 | cross_document | 100% | 100% | ✓ | ✗ | ✓ | 5.99 |
| q24 | cross_document | 50% | 100% | ✗ | ✗ | ✓ | 8.35 |
| q25 | cross_document | 100% | 100% | ✓ | ✗ | ✓ | 5.19 |
| q26 | unanswerable | — | — | — | ✓ | ✓ | 4.17 |
| q27 | unanswerable | — | — | — | ✓ | ✓ | 4.87 |
| q28 | unanswerable | — | — | — | ✓ | ✓ | 4.86 |
| q29 | unanswerable | — | — | — | ✓ | ✓ | 0.03 |
| q30 | unanswerable | — | — | — | ✓ | ✓ | 4.81 |

## Failed cases

**q13** (factual) — Quelle valeur de k est recommandée pour la validation croisée dans le cours ENG-342 ?
- Expected: [('ml_course_notes_fr.pdf', 3)] · retrieved top-3: [('ml_course_notes_fr.pdf', 1), ('ml_course_notes_fr.pdf', 3), ('politique_teletravail_fr.pdf', 1)]
- Answer: La valeur de k recommandée pour la validation croisée stratefiée dans le cours ENG-342 est [Source: politique_teletravail_fr.pdf, page 1].

**q21** (multi_passage) — What are the operating temperature range and the protection rating of the AquaSense 300?
- Expected: [('aquasense_manual_en.pdf', 1)] · retrieved top-3: [('aquasense_manual_en.pdf', 1), ('aquasense_manual_en.pdf', 4), ('aquasense_manual_en.pdf', 2)]
- Answer: The operating temperature range is [Source: aquasense_manual_en.pdf, page 1], and the protection rating is IP68 [Source: aquasense_manual_en.pdf, page 1].

