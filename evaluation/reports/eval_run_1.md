# Evaluation Report (Run 1)

- Created: 2026-12-26T08:19:38.739650Z
- Duration: 0.25s
- Chunks: 4

## Retrieval Summary

| Mode | P@5 | R@5 | Hit@5 | MRR | NDCG@5 |
|---|---:|---:|---:|---:|---:|
| semantic | 0.28 | 1.0 | 1.0 | 1.0 | 1.0 |
| bm25 | 0.28 | 1.0 | 1.0 | 0.9333 | 0.9202 |
| hybrid | 0.28 | 1.0 | 1.0 | 1.0 | 0.9877 |
| hybrid_rerank | 0.28 | 1.0 | 1.0 | 1.0 | 1.0 |

## Generation Summary

- total: 12
- answer_correctness_mean: 0.825
- faithfulness_mean: 1.0
- citation_precision_mean: 1.0
- citation_recall_mean: 0.6875
- grounded_rate: 1.0
- abstention_accuracy: 1.0
- avg_latency_ms: 14.6992
- hallucination_rate_proxy: 0.0

## Notes

- **faithfulness**: deterministic lexical claim-support check against retrieved context (proxy).
- **answer_correctness**: keyword containment against expected answer hints (deterministic).
- **retrieval_relevance**: keyword match against relevant_doc_keywords (deterministic).
