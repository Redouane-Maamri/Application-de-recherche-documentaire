| Metric | baseline | after_guardrails | after_summary_fix |
|---|---|---|---|
| Recall@1 | 62% | 62% | 62% |
| Recall@3 | 94% | 94% | 94% |
| Recall@5 | 100% | 100% | 100% |
| MRR | 0.81 | 0.81 | 0.81 |
| Overall accuracy | 90% | 97% | 97% |
| Answer accuracy | 88% | 96% | 96% |
| Keyword score | 92% | 98% | 98% |
| Citation accuracy | 16% | 76% | 64% |
| False refusals | 12% | 0% | 0% |
| Correct abstentions | 100% | 100% | 100% |
| Latency p50 (s) | 4.52 | 5.86 | 5.95 |
| Latency p95 (s) | 9.60 | 11.93 | 9.78 |
| Accuracy: cross_document | 33% | 67% | 67% |
| Accuracy: factual | 93% | 100% | 100% |
| Accuracy: filtered | 100% | 100% | 100% |
| Accuracy: multi_passage | 100% | 100% | 100% |
| Accuracy: unanswerable | 100% | 100% | 100% |

Per-question changes (correct → incorrect or the reverse):

- q14: ✗ → ✓
- q23: ✗ → ✓
