
from __future__ import annotations
from fastapi import APIRouter, Depends
from app.schemas.schemas import RagConfig
from app.core.config import settings
from app.core.security import get_current_user, require_admin

router = APIRouter(prefix='/config', tags=['config'])

# in-memory runtime config (overrides env defaults for the running process)
_runtime = {}


@router.get('/rag', response_model=RagConfig)
def get_rag_config(user=Depends(get_current_user)):
    cfg = RagConfig(
        embedding_provider=_runtime.get('embedding_provider', settings.embedding_provider),
        embedding_model=_runtime.get('embedding_model', settings.embedding_model),
        llm_provider=_runtime.get('llm_provider', settings.llm_provider),
        llm_model=_runtime.get('llm_model', settings.llm_model),
        chunk_size=_runtime.get('chunk_size', settings.chunk_size),
        chunk_overlap=_runtime.get('chunk_overlap', settings.chunk_overlap),
        chunking_strategy=_runtime.get('chunking_strategy', settings.chunking_strategy),
        retrieval_top_k=_runtime.get('retrieval_top_k', settings.retrieval_top_k),
        similarity_threshold=_runtime.get('similarity_threshold', settings.similarity_threshold),
        semantic_weight=_runtime.get('semantic_weight', settings.retrieval_semantic_weight),
        keyword_weight=_runtime.get('keyword_weight', settings.retrieval_keyword_weight),
        reranker_enabled=_runtime.get('reranker_enabled', settings.reranker_enabled),
        reranker_provider=_runtime.get('reranker_provider', settings.reranker_provider),
        reranker_model=_runtime.get('reranker_model', settings.reranker_model),
        rerank_top_n=_runtime.get('rerank_top_n', settings.rerank_top_n),
        context_token_budget=_runtime.get('context_token_budget', settings.context_token_budget),
    )
    return cfg


@router.put('/rag', response_model=RagConfig)
def update_rag_config(payload: RagConfig, admin=Depends(require_admin)):
    # basic validation
    if payload.chunk_overlap >= payload.chunk_size:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail='chunk_overlap must be less than chunk_size')
    if payload.retrieval_top_k < 1 or payload.rerank_top_n < 1:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail='top_k values must be >= 1')
    if payload.rerank_top_n > payload.retrieval_top_k:
        # allow but warn by clamping
        payload.rerank_top_n = payload.retrieval_top_k
    for k, v in payload.model_dump().items():
        _runtime[k] = v
        # also update settings for this process where names match
        attr = k
        if k == 'semantic_weight': attr = 'retrieval_semantic_weight'
        if k == 'keyword_weight': attr = 'retrieval_keyword_weight'
        if hasattr(settings, attr):
            setattr(settings, attr, v)
    return get_rag_config(admin)


def get_runtime_config() -> dict:
    return dict(_runtime)
