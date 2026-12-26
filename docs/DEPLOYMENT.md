# Deployment

## Docker Compose (recommended baseline)
- Configure `.env` with production secrets.
- Set strong `SECRET_KEY`, admin password, CORS origins, DB credentials.
- Run: `docker compose up -d --build`

## Production Notes
- Put behind HTTPS reverse proxy.
- Use managed Postgres with pgvector.
- Use Redis for shared caching/background job backend.
- Configure persistent volumes for Postgres and uploads.
- Set `DEBUG=false`.
- Restrict CORS to trusted domains.
- Run migrations/startup checks in CI/CD.

## Verification Checklist
- `/api/v1/health` returns ok
- Upload/index a document
- Ask a grounded question and confirm citations
- Run evaluation and confirm report generation
