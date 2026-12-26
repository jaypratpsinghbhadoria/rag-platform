# API

Base: `/api/v1`

## Auth
- `POST /auth/register` `{email,password,full_name}`
- `POST /auth/login` `{email,password}` -> bearer token
- `GET /auth/me`

## Documents
- `POST /documents/upload` multipart `files[]`
- `POST /documents/ingest-url` `{url,crawl,max_pages,max_depth}`
- `GET /documents`
- `GET /documents/{id}`
- `GET /documents/{id}/status`
- `POST /documents/{id}/reindex`
- `DELETE /documents/{id}`

## Chat
- `POST /chat/sessions`
- `GET /chat/sessions`
- `GET /chat/sessions/{id}/messages`
- `DELETE /chat/sessions/{id}`
- `POST /chat/ask` `{question, conversation_id?, top_k?, rerank_top_n?, use_reranker?, use_hybrid?, use_query_rewrite?, filters?}`
- `POST /chat/ask/stream` (SSE)

## Config (admin for updates)
- `GET /config/rag`
- `PUT /config/rag`

## Evaluation / Analytics
- `POST /evaluation/run`
- `GET /evaluation/runs`
- `GET /evaluation/runs/{id}`
- `GET /analytics/overview`
- `GET /analytics/queries`
- `GET /health`
