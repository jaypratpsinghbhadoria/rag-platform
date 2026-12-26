# Deployment (Production)

## Live URLs (verified)
- Frontend (Vercel): https://rag-platform-frontend-delta.vercel.app
- Backend (Railway): https://rag-platform-production-55e0f070.up.railway.app
- Backend health: https://rag-platform-production-55e0f070.up.railway.app/api/v1/health

## Hosting
- **Frontend:** Vercel (project: `rag-platform-frontend`)
- **Backend:** Railway (service from GitHub repo `jaypratpsinghbhadoria/rag-platform`, Dockerfile `backend/Dockerfile`)
- **Postgres + pgvector:** Railway Docker image service (`pgvector/pgvector:pg16`)
- **Redis:** Railway Redis service

## Environment variables (names only)

### Backend (Railway)
- `DATABASE_URL` (Postgres connection string; uses Railway private networking)
- `REDIS_URL`
- `UPLOAD_DIR` (e.g. `/app/data/uploads`)
- `EMBEDDING_PROVIDER`
- `RERANKER_PROVIDER`
- `LLM_PROVIDER`
- `GROQ_MODEL`
- `GROQ_BASE_URL`
- `GROQ_API_KEY` (**set manually in Railway dashboard; do not commit**)
- `SECRET_KEY`
- `APP_ENV`
- `CORS_ORIGINS` (include Vercel frontend origin)

### Postgres service (Railway)
- `POSTGRES_USER`
- `POSTGRES_PASSWORD`
- `POSTGRES_DB`
- `PGDATA` (set to subdirectory under volume mount, e.g. `/var/lib/postgresql/data/pgdata`)

### Frontend (Vercel)
- `VITE_API_BASE_URL` (Railway backend API base, e.g. `https://<railway-backend>/api/v1`)

## Deployment steps

### Backend (Railway)
1. Create Railway project and connect GitHub repo `jaypratpsinghbhadoria/rag-platform`.
2. Add Redis service.
3. Add Postgres service using image `pgvector/pgvector:pg16`; set Postgres env vars and volume; set `PGDATA` to a subdirectory to avoid lost+found mount issue.
4. Add backend service from repo with Dockerfile `backend/Dockerfile` (repo-root build context).
5. Set backend env vars (names above). Add `GROQ_API_KEY` in Railway dashboard.
6. Generate public domain for backend.
7. Deploy and verify `/api/v1/health`.

### Frontend (Vercel)
1. Deploy `frontend/` with Vercel.
2. Set `VITE_API_BASE_URL` to Railway backend `/api/v1` URL.
3. Redeploy production build.
4. Update backend `CORS_ORIGINS` to include Vercel URL.

## Smoke tests (verified)
- Frontend loads: PASS (200)
- CORS preflight allows Vercel origin: PASS
- Login/register: PASS
- Document upload + indexing: PASS
- Chat grounded answer with citation: PASS (`15 days`, citation present)
- Evaluation page: PASS (Playwright)
- Persistence after Railway backend restart: PASS (document/chunk still present, query still answered)

## Notes
- Do not commit `.env` or secrets.
- If Groq key is not set, provider may fall back to local extractive mode.
