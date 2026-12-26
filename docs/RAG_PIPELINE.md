# RAG Pipeline

## Ingestion
- Upload API stores file, computes checksum, detects duplicates.
- Extractors parse by format and emit blocks with provenance metadata (filename, page/sheet/slide/section where available).
- Web loader validates URL (SSRF-safe), fetches content, strips boilerplate, supports crawl with limits.
- Text is normalized; suspicious instruction lines are redacted (not whole-document drop) and logged.

## Chunking
Strategies: `fixed`, `recursive`, `sentence`, `token`, `semantic`, `structure_aware`, `parent_child`.
Controls: chunk size, overlap, min/max size. Empty/duplicate chunks removed.

## Embeddings
Providers: `local_hash` (offline deterministic), `sentence_transformers`/`bge`/`e5`, `openai_compatible`.
Embeddings cached by (model, text hash). Dimension tracked per chunk.

## Retrieval
- Semantic top-K via pgvector (`embedding_vec <=> query_vec`) on Postgres, cosine fallback otherwise.
- BM25 lexical retrieval.
- Hybrid fusion via Reciprocal Rank Fusion (RRF), weighted fusion available.
- Query rewrite/expansion/decomposition for follow-ups and complex questions.

## Reranking
- Cross-encoder reranker (`cross-encoder/ms-marco-MiniLM-L-6-v2` default) when available.
- Heuristic fallback reranker for offline environments.
- Reranks candidate set then selects top-N for context.

## Context Construction
- Dedupes chunks/text.
- Applies token budget.
- Preserves source labels `[S1]...` and metadata for citations.

## Generation
- Prompt instructs model to use only untrusted evidence context.
- Default `local_extract` produces grounded extractive answers with citations (no external key).
- Ollama/OpenAI-compatible/HF providers supported by config.

## Verification
- Claim extraction + lexical support scoring against retrieved context.
- Citation validation.
- If unsupported, attempts extractive fallback; abstains when evidence insufficient.
