# RAG Platform

A full-stack Retrieval-Augmented Generation (RAG) platform for document Q&A with hybrid retrieval, reranking, citations, security controls, and evaluation. The project includes a FastAPI backend, a React/Vite frontend, Docker Compose deployment, and reproducible verification artifacts.

## Overview

This repository contains a working RAG application that can ingest documents, chunk and embed them, retrieve relevant evidence, generate grounded answers with citations, and report evaluation metrics. It supports local/offline-friendly defaults for testing and Groq-backed generation when configured.

## Verified capabilities (from included reports)

- Docker Compose stack runs with Postgres + pgvector, Redis, backend, and frontend.
- pgvector extension verified (`vector 1.0.0`) and vector insert/similarity search verified.
- End-to-end Docker flow verified: upload → indexed → grounded cited answer.
- Persistence verified after container restart.
- OCR verified in Docker backend (Tesseract): image OCR and scanned-PDF OCR passed.
- Load test (Docker, `/api/v1/chat/ask`, 0 errors): 1/5/10/25 concurrency levels measured.
- Backend tests: 36 passed. Frontend production build: passes.
- RAG eval (real run): correctness 0.825, faithfulness 1.0, citation precision 1.0, grounded 1.0, abstention 1.0.

See:
- [Production Readiness Report](docs/PRODUCTION_READINESS_REPORT.md)
- [Implementation Status](docs/IMPLEMENTATION_STATUS.md)
- [Evaluation report](evaluation/reports/eval_run_1.json)

## Features

- **Document ingestion**: upload files or ingest URLs (public http/https only).
- **Extraction/chunking/indexing**: format-aware extraction, chunking, embeddings, vector + metadata storage.
- **Hybrid retrieval**: semantic + keyword retrieval with fusion.
- **Reranking**: local heuristic reranker (configurable).
- **Grounded generation**: answers with source citations (`[S1]` style) and insufficient-context handling.
- **Security controls**: prompt-injection detection/sanitization, SSRF protections for URL ingestion, auth-protected APIs.
- **Evaluation**: retrieval and generation metrics with saved report artifacts.
- **UI**: document management, chat with citations, evaluation page, settings page.

## Architecture

```mermaid
flowchart LR
    U[User / Browser] --> FE[React + Vite Frontend]
    FE -->|/api/v1| BE[FastAPI Backend]
    BE --> ING[Ingestion & Extraction]
    ING --> CH[Chunking]
    CH --> EMB[Embeddings]
    EMB --> PG[(Postgres + pgvector)]
    BE --> RET[Hybrid Retrieval\nsemantic + keyword]
    PG --> RET
    RET --> RR[Reranker]
    RR --> CTX[Context Builder]
    CTX --> LLM[LLM Provider\nGroq / Ollama / local fallback]
    LLM --> VER[Verification / Citation Check]
    VER --> FE
    BE --> EV[Evaluation Runner]
    EV --> REP[Reports]
```

## Tech stack

- **Backend**: Python, FastAPI, SQLAlchemy, Pydantic
- **Database**: PostgreSQL + pgvector
- **Cache/queue support**: Redis (compose service)
- **Frontend**: React, TypeScript, Vite, Tailwind
- **RAG**: custom ingestion/retrieval/reranking/context/verification pipeline
- **OCR**: Tesseract + pytesseract/Pillow/PyMuPDF (Docker runtime verified)
- **Testing**: pytest, Playwright (E2E script), evaluation scripts

## RAG workflow

1. Upload/ingest a document.
2. Extract text (format-specific; OCR for image/scanned content when available).
3. Clean and chunk content.
4. Generate embeddings and store chunks/vectors in Postgres+pgvector.
5. On question: run hybrid retrieval (semantic + keyword), fuse and rerank.
6. Build context within token budget.
7. Generate answer via configured provider (Groq/Ollama/local fallback).
8. Verify grounding/citations; abstain on insufficient or unsafe prompt-injection cases.

## Supported document formats

Verified end-to-end in project tests/reports (indexed + answer/citation where applicable):
- TXT, MD, RTF, HTML, XML
- CSV, TSV, JSON, JSONL
- DOCX, PPTX, XLSX, XLS
- PDF (text PDF verified; scanned PDF OCR verified in Docker)
- EPUB, Parquet
- Source code/log files (`.py`, `.log`)
- ZIP (containing supported files)
- Images (OCR path verified in Docker)

Notes: some formats depend on optional runtime libs/system tools; see reports for exact evidence.

## Retrieval, embeddings, and reranking

- **Embeddings**: configurable provider (local hash for offline tests; sentence-transformers/openai-compatible supported by config).
- **Retrieval**: semantic vector search + keyword/BM25-style retrieval, fused.
- **Reranking**: local heuristic reranker (optional cross-encoder config).
- **Controls**: top-k, rerank top-n, semantic/keyword weights, similarity threshold, context token budget.

## Groq integration and fallback

- **Primary (configured)**: Groq OpenAI-compatible API (`LLM_PROVIDER=groq`, model configurable; tested with `openai/gpt-oss-20b`).
- **Fallback behavior**: provider fallback logic exists (Groq → Ollama/local extractive depending on config/availability). Local extractive fallback is verified; Ollama runtime is not verified in this environment (see limitations).

## Citations and hallucination controls

- Answers include source citations.
- Retrieval relevance gating and insufficient-context response when evidence is weak.
- Prompt-injection queries can be blocked/handled safely.
- Verification/citation checks included in pipeline.

Evaluation (real run): faithfulness 1.0, citation precision 1.0, grounded rate 1.0, abstention accuracy 1.0, hallucination proxy 0.0 (see report).

## Security

- Auth-protected API endpoints.
- SSRF protection for URL ingestion (blocks private/local targets).
- Prompt-injection detection/sanitization for document/query content.
- No secrets committed; `.env` ignored. Use `.env.example`.

## Quick start (Docker)

### Prerequisites
- Docker + Docker Compose

### Run

```bash
cd rag-platform
cp .env.example .env
# set GROQ_API_KEY in .env if you want Groq generation
docker compose up -d --build
```

Services:
- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- Health: http://localhost:8000/api/v1/health

## Local development (without full Docker stack)

### Backend

```bash
cd rag-platform
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
cp .env.example .env
PYTHONPATH=backend uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd rag-platform/frontend
npm install
npm run dev
```

## Environment variables

See [.env.example](.env.example). Key values:

- `DATABASE_URL` – Postgres/SQLite connection string
- `GROQ_API_KEY` – Groq API key (do not commit)
- `GROQ_MODEL` – e.g. `openai/gpt-oss-20b`
- `LLM_PROVIDER` – `groq` / `ollama` / `local_extract` / `openai_compatible`
- `EMBEDDING_PROVIDER` – embedding backend
- `RERANKER_PROVIDER` – reranker backend

## API examples

### Login
```bash
curl -s http://localhost:8000/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"admin@example.com","password":"changeme123"}'
```

### Upload
```bash
curl -s http://localhost:8000/api/v1/documents/upload \
  -H "Authorization: Bearer $TOKEN" \
  -F "files=@./policy.txt"
```

### Ask
```bash
curl -s http://localhost:8000/api/v1/chat/ask \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"question":"How many PTO days do employees get per year?","use_hybrid":true,"use_reranker":true}'
```

## Evaluation & performance

From [docs/PRODUCTION_READINESS_REPORT.md](docs/PRODUCTION_READINESS_REPORT.md):

- Correctness 0.825 / Faithfulness 1.0 / Citation precision 1.0 / Grounded 1.0 / Abstention 1.0
- Retrieval (hybrid): MRR 1.0, Hit@5 1.0, nDCG@5 0.9877, Precision@5 0.28
- Load test (Docker, 0 errors): p50 37.6–639.7ms across 1–25 concurrent users (see report for full table)

## Testing

```bash
# Backend tests
cd rag-platform
PYTHONPATH=backend .venv/bin/python -m pytest backend/tests -q

# Frontend build
cd rag-platform/frontend
npm run build

# Playwright E2E (requires running app)
E2E_BASE_URL=http://127.0.0.1:5173 node playwright_e2e.mjs
```

## Screenshots / demo

Run the app locally (`docker compose up -d --build`) and open http://localhost:5173. The UI includes Documents, Chat, Evaluation, and Settings pages. (Screenshots can be added to `docs/screenshots/`.)

## Known limitations

- Ollama local runtime/model inference not verified in this environment (no Ollama installed). Fallback logic exists.
- Host Tesseract not installed; OCR verified in Docker runtime.
- Load test is small-scope and uses deterministic local-extractive path.

## License

Add a license file if you plan to distribute publicly.
