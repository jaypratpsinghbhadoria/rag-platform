# Database

## Primary
PostgreSQL + pgvector.

## Tables
- `users`: auth users (admin/user)
- `workspaces`: tenant/workspace ownership
- `documents`: ingested files/URLs, status, metadata, checksum
- `ingestion_jobs`: per-document processing status/stage/progress
- `chunks`: chunk text, provenance metadata, embedding JSON, embedding model/dimension
- `conversations`, `messages`: chat history + citations/confidence
- `evaluation_runs`: evaluation metrics/report path
- `query_logs`: latency and retrieval stats
- `security_events`: prompt injection/SSRF/security audit events
- `embedding_cache`: cached embeddings by model+text hash

## Vector Indexing
- `embedding` stored as JSON for portability.
- On Postgres, `embedding_vec` vector column is added and updated.
- HNSW index creation attempted (`vector_cosine_ops`).
- GIN index on chunk text attempted for lexical support.

## Migrations
- Runtime bootstrap: `init_db()` creates extension/tables/indexes.
- Alembic scaffold included (`backend/alembic.ini`, `backend/alembic/env.py`).
