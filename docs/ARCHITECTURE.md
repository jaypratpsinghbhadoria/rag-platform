# Architecture

## Overview
- **Frontend**: React + Vite + TypeScript + Tailwind. Pages: Dashboard, Documents, Chat, Evaluation, Settings.
- **Backend**: FastAPI (Python) with modular services.
- **DB**: PostgreSQL + pgvector (primary). SQLite supported for local tests/dev.
- **Cache/queue-ready**: Redis configured in compose; background tasks use FastAPI BackgroundTasks for local/dev.

## RAG Pipeline
1. Ingestion: upload/URL -> extraction -> normalization/sanitization -> metadata.
2. Chunking: strategy-based chunking with overlap, dedupe, min/max constraints.
3. Embedding: provider abstraction + caching + dimension tracking.
4. Indexing: chunks stored in DB; pgvector column/index updated on Postgres.
5. Retrieval: semantic (pgvector/cosine) + BM25 lexical; fusion (RRF/weighted).
6. Query transform: rewrite/expand/decompose for conversational and complex queries.
7. Reranking: cross-encoder (or heuristic fallback) over candidate set.
8. Context assembly: dedupe + token budget + source-labeled context.
9. Generation: grounded LLM/extractive answer with citations.
10. Verification: claim support check + citation verification + abstention fallback.
11. Logging/eval: query logs, security events, evaluation runs/reports.

## Modules
- `app/ingestion/*`: extractors, loaders, OCR, preprocessors
- `app/chunking/*`: chunking strategies
- `app/embeddings/*`: embedding providers/cache
- `app/vectorstore/*`: pgvector/cosine search
- `app/retrieval/*`: BM25, hybrid fusion, query transforms
- `app/reranking/*`: reranker providers
- `app/context/*`: context builder
- `app/generation/*`: LLM providers + verification
- `app/security/*`: prompt injection + SSRF
- `app/evaluation/*`: metrics and report runner
- `app/api/*`: REST endpoints
