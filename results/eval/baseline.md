# RAG evaluation — baseline

- Date: 2026-12-03T18:05:52+00:00 · commit `601bce63`
- Models: `qwen2.5:3b` + `nomic-embed-text` · chunks 1000/150 · app top-k 3
- Index: 11 documents, 633 chunks (distractors: True)
- Questions: 30 (25 answerable, 5 unanswerable)

## Retrieval (answerable questions)

| Recall@1 | Recall@3 | Recall@5 | Doc recall@3 | MRR | Latency p50 |
|---|---|---|---|---|---|
| 62% | 94% | 100% | 94% | 0.81 | 108.00 ms |

## Generation

| Overall accuracy | Answer accuracy | Keyword score | Citation accuracy | False refusals | Correct abstentions | Latency p50 / p95 |
|---|---|---|---|---|---|---|
| 90% | 88% | 92% | 16% | 12% | 100% | 4.52 s / 9.60 s |

## Accuracy by question type

| Type | N | Accuracy |
|---|---|---|
| cross_document | 3 | 33% |
| factual | 14 | 93% |
| filtered | 4 | 100% |
| multi_passage | 4 | 100% |
| unanswerable | 5 | 100% |

## Per question

| ID | Type | Recall@3 | Keywords | Cited | Refused | Correct | Time (s) |
|---|---|---|---|---|---|---|---|
| q01 | factual | 100% | 100% | ✗ | ✗ | ✓ | 9.35 |
| q02 | factual | 100% | 100% | ✗ | ✗ | ✓ | 2.97 |
| q03 | factual | 100% | 100% | ✗ | ✗ | ✓ | 4.07 |
| q04 | factual | 100% | 100% | ✓ | ✗ | ✓ | 4.63 |
| q05 | factual | 100% | 100% | ✗ | ✗ | ✓ | 3.51 |
| q06 | factual | 100% | 100% | ✗ | ✗ | ✓ | 3.66 |
| q07 | factual | 100% | 100% | ✗ | ✗ | ✓ | 3.83 |
| q08 | factual | 100% | 100% | ✗ | ✗ | ✓ | 5.24 |
| q09 | factual | 100% | 100% | ✗ | ✗ | ✓ | 3.05 |
| q10 | factual | 100% | 100% | ✗ | ✗ | ✓ | 2.2 |
| q11 | factual | 100% | 100% | ✓ | ✗ | ✓ | 4.92 |
| q12 | factual | 100% | 100% | ✗ | ✗ | ✓ | 3.77 |
| q13 | factual | 100% | 100% | ✓ | ✗ | ✓ | 4.52 |
| q14 | factual | 0% | 0% | ✗ | ✓ | ✗ | 4.52 |
| q15 | filtered | 100% | 100% | ✗ | ✗ | ✓ | 3.44 |
| q16 | filtered | 100% | 100% | ✗ | ✗ | ✓ | 3.93 |
| q17 | filtered | 100% | 100% | ✗ | ✗ | ✓ | 3.87 |
| q18 | filtered | 100% | 100% | ✗ | ✗ | ✓ | 9.8 |
| q19 | multi_passage | 100% | 100% | ✓ | ✗ | ✓ | 5.53 |
| q20 | multi_passage | 100% | 100% | ✗ | ✗ | ✓ | 7.01 |
| q21 | multi_passage | 100% | 100% | ✗ | ✗ | ✓ | 4.7 |
| q22 | multi_passage | 100% | 100% | ✗ | ✗ | ✓ | 5.81 |
| q23 | cross_document | 100% | 50% | ✗ | ✓ | ✗ | 5.36 |
| q24 | cross_document | 50% | 50% | ✗ | ✓ | ✗ | 13.12 |
| q25 | cross_document | 100% | 100% | ✗ | ✗ | ✓ | 3.74 |
| q26 | unanswerable | — | — | — | ✓ | ✓ | 3.28 |
| q27 | unanswerable | — | — | — | ✓ | ✓ | 6.27 |
| q28 | unanswerable | — | — | — | ✓ | ✓ | 4.74 |
| q29 | unanswerable | — | — | — | ✓ | ✓ | 4.42 |
| q30 | unanswerable | — | — | — | ✓ | ✓ | 5.05 |

## Failed cases

**q14** (factual) — When is the final project of the ENG-342 machine learning course due?
- Expected: [['ml_course_notes_fr.pdf', 4]] · retrieved top-3: [['UC_Merced_Machine_Learning_Notes.pdf', 1], ['Polytechnique_Machine_Learning_Notes.pdf', 1], ['Polytechnique_Machine_Learning_Notes.pdf', 2]]
- Answer: The provided documents do not contain any information regarding the ENG-342 machine learning course or its deadlines. Therefore, I cannot answer when the final project is due based on the given context.

**q23** (cross_document) — Who is the CEO of NordaTech and who teaches the ENG-342 course?
- Expected: [['nordatech_q3_2026_report_en.pdf', 1], ['ml_course_notes_fr.pdf', 1]] · retrieved top-3: [['nordatech_q3_2026_report_en.pdf', 1], ['nordatech_q3_2026_report_en.pdf', 2], ['ml_course_notes_fr.pdf', 1]]
- Answer: The CEO of NordaTech Solutions is Lina Duarte, as mentioned in the executive summary.  Regarding the teaching of ENG-342 course, based on the information provided in the document context, there is no mention of who teaches this specific course. Therefore, I cannot provide that information from the given text.

**q24** (cross_document) — Quelle est la durée de garantie de l'AquaSense 300 et quelle est la version de la politique de télétravail d'Atlas Conseil ?
- Expected: [['aquasense_manual_en.pdf', 4], ['politique_teletravail_fr.pdf', 1]] · retrieved top-3: [['politique_teletravail_fr.pdf', 1], ['politique_teletravail_fr.pdf', 2], ['politique_teletravail_fr.pdf', 3]]
- Answer: Based on the information provided in the document, there is no mention of an AquaSense 300 or its warranty duration. The policy details for Atlas Conseil's telework are as follows:  - The present policy defines conditions for teleworking within Atlas Conseil. - Teleworking is available to employees who have completed a three-month trial period. - It is limited to a maximum of three days per week. …

