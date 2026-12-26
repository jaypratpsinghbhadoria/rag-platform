# Evaluation Methodology

## Dataset
`backend/app/evaluation/runner.py` includes a built-in dataset covering:
- simple factual
- table/spreadsheet
- multi-hop/comparison
- insufficient-context/out-of-scope
- adversarial prompt-injection query

Each item includes expected answer hints and relevant document keywords.

## Retrieval Metrics (deterministic)
- Precision@K
- Recall@K (approx against matched relevant chunks)
- Hit Rate@K
- MRR
- NDCG@K

Compared modes: semantic, BM25, hybrid (RRF), hybrid + reranker.

## Generation Metrics
- **Answer correctness** (deterministic): expected keyword containment.
- **Faithfulness/groundedness** (deterministic proxy): claim-to-context lexical support score.
- **Citation precision/recall** (deterministic): cited source IDs vs selected sources.
- **Abstention quality** (deterministic): insufficient-context behavior on out-of-scope/adversarial cases.
- **Hallucination rate (proxy)**: unsupported-answer rate.

## Reports
Generated to `evaluation/reports/`:
- JSON (full results)
- CSV (generation rows)
- Markdown summary

## Notes
- Metrics are labeled by method; no fabricated scores.
- Pass@K is not used as a retrieval metric name. If generation pass@k is added later, define trials/success criterion explicitly.
