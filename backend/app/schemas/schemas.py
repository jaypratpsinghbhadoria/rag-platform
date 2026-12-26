
from __future__ import annotations
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

class Token(BaseModel):
    access_token: str
    token_type: str = 'bearer'

class UserCreate(BaseModel):
    email: str
    password: str
    full_name: str = ''

class UserOut(BaseModel):
    id: int
    email: str
    full_name: str = ''
    role: str
    class Config:
        from_attributes = True

class LoginRequest(BaseModel):
    email: str
    password: str

class WorkspaceCreate(BaseModel):
    name: str

class WorkspaceOut(BaseModel):
    id: int
    name: str
    owner_id: int
    created_at: datetime
    class Config:
        from_attributes = True

class DocumentOut(BaseModel):
    id: int
    workspace_id: int
    filename: str
    source_type: str
    source_uri: str = ''
    content_type: str = ''
    file_size: int = 0
    status: str
    error_message: str = ''
    title: str = ''
    language: str = ''
    page_count: int = 0
    word_count: int = 0
    meta: Dict[str, Any] = {}
    created_at: datetime
    updated_at: datetime
    class Config:
        from_attributes = True

class IngestURLRequest(BaseModel):
    url: str
    crawl: bool = False
    max_pages: int = 5
    max_depth: int = 1

class ChatRequest(BaseModel):
    question: str
    conversation_id: Optional[int] = None
    top_k: Optional[int] = None
    rerank_top_n: Optional[int] = None
    use_reranker: Optional[bool] = None
    use_hybrid: bool = True
    use_query_rewrite: bool = True
    filters: Dict[str, Any] = {}

class Citation(BaseModel):
    source_id: str
    document_id: Optional[int] = None
    filename: str = ''
    page_number: Optional[int] = None
    section: str = ''
    source_uri: str = ''
    chunk_id: Optional[int] = None
    excerpt: str = ''
    score: Optional[float] = None

class ChatResponse(BaseModel):
    conversation_id: int
    answer: str
    citations: List[Citation] = []
    confidence: Optional[float] = None
    grounded: bool = True
    insufficient_context: bool = False
    verification: Dict[str, Any] = {}
    retrieval: Dict[str, Any] = {}
    trace_id: str = ''

class ConversationOut(BaseModel):
    id: int
    title: str
    created_at: datetime
    updated_at: datetime
    class Config:
        from_attributes = True

class MessageOut(BaseModel):
    id: int
    role: str
    content: str
    citations: List[Any] = []
    confidence: Optional[float] = None
    created_at: datetime
    class Config:
        from_attributes = True

class RagConfig(BaseModel):
    embedding_provider: str = 'local_hash'
    embedding_model: str = 'sentence-transformers/all-MiniLM-L6-v2'
    llm_provider: str = 'local_extract'
    llm_model: str = 'local-extractive'
    chunk_size: int = 800
    chunk_overlap: int = 120
    chunking_strategy: str = 'recursive'
    retrieval_top_k: int = 20
    similarity_threshold: float = 0.0
    semantic_weight: float = 0.6
    keyword_weight: float = 0.4
    reranker_enabled: bool = True
    reranker_provider: str = 'local_heuristic'
    reranker_model: str = 'cross-encoder/ms-marco-MiniLM-L-6-v2'
    rerank_top_n: int = 5
    context_token_budget: int = 3000

class EvaluationRequest(BaseModel):
    name: str = 'default'
    use_reranker: bool = True
    use_hybrid: bool = True
