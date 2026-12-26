# Setup

## Prerequisites
- Python 3.11+ (3.9+ may work for local dev; Docker uses 3.11)
- Node.js 20+
- Docker + Docker Compose (for full stack)

## Local Dev
1. Copy env: `cp .env.example .env`
2. Backend:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r backend/requirements.txt
   PYTHONPATH=backend uvicorn app.main:app --reload --port 8000
   ```
3. Frontend:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

## Docker
```bash
cp .env.example .env
docker compose up --build
```

## Database
- Docker uses `pgvector/pgvector:pg16`.
- App auto-creates schema on startup (`init_db()`).
- Alembic config is included in `backend/alembic*`.
