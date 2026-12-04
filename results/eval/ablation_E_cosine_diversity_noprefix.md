# RAG evaluation — ablation_E_cosine_diversity_noprefix

- Date: 2026-12-03T19:28:29+00:00 · commit `921a6d00`
- Models: `qwen2.5:3b` + `nomic-embed-text` · chunks 1000/150 · app top-k 5
- Index: 11 documents, 633 chunks (distractors: True)
- Questions: 30 (25 answerable, 5 unanswerable)

## Retrieval (answerable questions)

| Recall@1 | Recall@3 | Recall@5 | Doc recall@3 | MRR | Latency p50 |
|---|---|---|---|---|---|
| 62% | 94% | 100% | 94% | 0.81 | 38.25 ms |

## Per question

| ID | Type | Recall@3 | Keywords | Cited | Refused | Correct | Time (s) |
|---|---|---|---|---|---|---|---|
| q01 | factual | 100% | — | — | ✗ | ✗ | — |
| q02 | factual | 100% | — | — | ✗ | ✗ | — |
| q03 | factual | 100% | — | — | ✗ | ✗ | — |
| q04 | factual | 100% | — | — | ✗ | ✗ | — |
| q05 | factual | 100% | — | — | ✗ | ✗ | — |
| q06 | factual | 100% | — | — | ✗ | ✗ | — |
| q07 | factual | 100% | — | — | ✗ | ✗ | — |
| q08 | factual | 100% | — | — | ✗ | ✗ | — |
| q09 | factual | 100% | — | — | ✗ | ✗ | — |
| q10 | factual | 100% | — | — | ✗ | ✗ | — |
| q11 | factual | 100% | — | — | ✗ | ✗ | — |
| q12 | factual | 100% | — | — | ✗ | ✗ | — |
| q13 | factual | 100% | — | — | ✗ | ✗ | — |
| q14 | factual | 0% | — | — | ✗ | ✗ | — |
| q15 | filtered | 100% | — | — | ✗ | ✗ | — |
| q16 | filtered | 100% | — | — | ✗ | ✗ | — |
| q17 | filtered | 100% | — | — | ✗ | ✗ | — |
| q18 | filtered | 100% | — | — | ✗ | ✗ | — |
| q19 | multi_passage | 100% | — | — | ✗ | ✗ | — |
| q20 | multi_passage | 100% | — | — | ✗ | ✗ | — |
| q21 | multi_passage | 100% | — | — | ✗ | ✗ | — |
| q22 | multi_passage | 100% | — | — | ✗ | ✗ | — |
| q23 | cross_document | 100% | — | — | ✗ | ✗ | — |
| q24 | cross_document | 50% | — | — | ✗ | ✗ | — |
| q25 | cross_document | 100% | — | — | ✗ | ✗ | — |
| q26 | unanswerable | — | — | — | ✗ | ✗ | — |
| q27 | unanswerable | — | — | — | ✗ | ✗ | — |
| q28 | unanswerable | — | — | — | ✗ | ✗ | — |
| q29 | unanswerable | — | — | — | ✗ | ✗ | — |
| q30 | unanswerable | — | — | — | ✗ | ✗ | — |
