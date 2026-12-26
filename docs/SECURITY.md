# Security

## Threats Addressed
- Prompt injection (direct and indirect)
- SSRF via URL ingestion
- Unauthorized access / cross-user data leakage
- Malicious file/URL inputs
- Secret leakage

## Controls
- **Auth**: JWT bearer auth; admin-only config updates.
- **Workspace isolation**: document/chat/query/evaluation operations scoped to user workspace.
- **Prompt injection**: pattern-based detection for queries and ingested content; suspicious lines redacted; events logged to `security_events`.
- **Untrusted context**: retrieved chunks wrapped in explicit untrusted delimiters; system prompt forbids following document instructions.
- **SSRF**: URL scheme allowlist (http/https), DNS resolution check, private/loopback/link-local/reserved IP blocking, redirect revalidation, localhost/internal hostname blocking.
- **File safety**: extension allowlist, size limit, checksum duplicate detection, safe filename handling.
- **Secrets**: environment variables only; `.env.example` provided; no credentials hardcoded.
- **Errors/logging**: structured logs with trace IDs; responses avoid stack traces/secrets.

## Adversarial Tests
See `backend/tests/security/test_adversarial.py`:
- malicious document with embedded prompt injection is sanitized but usable content remains
- prompt-injection query does not reveal system prompt

## Residual Risks / Recommendations
- Pattern-based injection detection is heuristic; add ML classifier/NLI for stronger coverage.
- Add rate limiting middleware and audit log export for production.
- Use HTTPS, managed secrets, and stricter CORS in deployment.
