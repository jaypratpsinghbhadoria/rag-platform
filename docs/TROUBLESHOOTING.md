# Troubleshooting

## Backend won't start
- Check Python deps: `pip install -r backend/requirements.txt`
- Ensure `PYTHONPATH=backend` when running from repo root.

## DB errors
- For Postgres, confirm `DATABASE_URL` and pgvector extension availability.
- For local quick run, use SQLite: `DATABASE_URL=sqlite:///./data/rag.db`.

## Upload/index fails
- Check file extension/size limits.
- Inspect document status endpoint for error message.
- For scanned PDFs/images, install `tesseract-ocr`.

## Poor answers
- Confirm documents are indexed (chunk count > 0).
- Increase retrieval top-k / rerank top-n.
- Use better embedding model (e.g., sentence-transformers/bge/e5) and reindex.

## Docker issues
- Ensure Docker daemon is running.
- Rebuild: `docker compose build --no-cache`.

## Evaluation fails
- Run only after at least one document is indexed.
- Check `evaluation/reports/` and API error detail.
