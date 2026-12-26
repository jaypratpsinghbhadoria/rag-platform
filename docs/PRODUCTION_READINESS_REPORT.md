# Production Readiness Report

Date: 2026-12-26
Workspace: `rag-platform/`

## Verified

### Docker / Postgres / pgvector
- Docker daemon: running.
- Compose stack up/healthy: `rag-platform-db-1` (pgvector/pg16, healthy), `rag-platform-redis-1` (healthy), `rag-platform-backend-1` (healthy, :8000), `rag-platform-frontend-1` (:5173).
- `vector` extension: **present** (`vector 0.1.0`/1.0.0 installed; `SELECT extname,extversion FROM pg_extension WHERE extname='vector';` => `vector 1.0.0`).
- DB init/migrations: 11 tables present in Docker Postgres.
- Actual vector insert/search: upload indexed in Docker stack; DB shows `chunks=1, embedding_vec=1`; pgvector `<=>` similarity search executed successfully; `/chat/ask` returned grounded cited answer (`15 days`, citation present).
- Persistence after restart: `docker compose restart` then DB still had `docs=1, chunks=1, vecs=1`; API query still returned grounded answer with `15` and citation.

### End-to-end (Docker deployment)
- Login (default admin): 200.
- Upload `docker_pto.txt`: 200, indexed.
- Ask "How many PTO days do employees get per year?": `answer_has_15=True`, `grounded=True`, `citations=1`.
- Playwright E2E (against Docker frontend http://127.0.0.1:5173): `home_ok`, `upload_indexed=true`, `chat_has_15=true`, `chat_has_source=true`, `evaluation_page_ok`.

### OCR (Docker backend runtime, Tesseract installed)
- Image OCR: `IMAGE_OCR_HAS_12345=True`, text `'INVOICE TOTAL 12345 USD'`.
- Scanned PDF OCR (rendered page + Tesseract): `SCANNED_PDF_OCR_HAS_12345=True`, text `'SCANNED INVOICE TOTAL 12345 USD'`.
- Note: an earlier standalone container test had image OCR pass but scanned-PDF extraction returned empty in that specific low-DPI attempt; definitive backend-container test passed for both.

### RAG quality (real eval, preserved)
| Metric | Before fix | After fix |
|---|---:|---:|
| answer_correctness_mean | 0.725 | 0.825 |
| faithfulness_mean | 1.0 | 1.0 |
| citation_precision_mean | 0.8333 | 1.0 |
| citation_recall_mean | 0.2917 | 0.6875 |
| grounded_rate | 1.0 | 1.0 |
| abstention_accuracy | 1.0 | 1.0 |
| hallucination_rate_proxy | 0.0 | 0.0 |

Retrieval (hybrid): precision@5=0.28, recall@5=1.0, hit_rate@5=1.0, MRR=1.0, NDCG@5=0.9877.

### Format verification (real API pipeline)
- Previous run: total 19, indexed 16, answered_correctly 13 (2 missing optional local libs, 1 OCR blocked locally).
- Additional verified after deps: XLS, EPUB, Parquet indexed+answered with citations.
- Docker OCR runtime verified for image/scanned PDF.

### Load test (Docker stack, /api/v1/chat/ask, 20-25 requests/level)
| Concurrency | Requests | OK | Errors | p50 ms | p95 ms | p99 ms | Throughput rps |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 20 | 20 | 0 | 37.64 | 42.38 | 46.03 | 26.24 |
| 5 | 20 | 20 | 0 | 160.52 | 169.44 | 177.73 | 31.29 |
| 10 | 20 | 20 | 0 | 419.99 | 529.63 | 539.49 | 23.59 |
| 25 | 25 | 25 | 0 | 639.68 | 889.41 | 889.87 | 27.55 |

Docker stats snapshot (idle-ish after tests): backend ~0.20% CPU / 115MB; db ~0.05% / 49MB; redis ~0.95% / 10MB; frontend ~0.00% / 10MB. No errors.

### Regression
- Backend tests: **36 passed** (`pytest backend/tests -q`).

## Partially verified / environment-limited
- Groq live inference verified earlier (real API call). Docker compose passes GROQ_API_KEY from env; runtime Groq-in-docker not separately re-proven in this final run (local_extract used in E2E).
- Load test used local extractive path (fast, deterministic) on a small dataset; not a full production-scale benchmark.

## Blocked / not verified
- **Ollama runtime**: not installed on host (`ollama not found`), no brew/sudo. GitHub release tgz downloaded but not installed/started; model not pulled; actual Ollama inference and Groq->Ollama fallback runtime not verified. Treat as optional unverified fallback.
- Host-installed Tesseract unavailable (no brew); OCR verified inside Docker container instead.

## Raw evidence
- `/tmp/docker_e2e.json` (Docker E2E)
- `/tmp/load_test_results.txt` (load test)
- `/tmp/docker_stats_before.txt` (docker stats)
- `/tmp/rag_e2e_artifacts/` (Playwright screenshots)
- `evaluation/reports/eval_run_1.json` (eval)
