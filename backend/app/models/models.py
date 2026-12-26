
from __future__ import annotations
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean, Float, JSON, UniqueConstraint, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database.session import Base


class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), default='')
    role = Column(String(50), default='user')  # admin/user
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    workspaces = relationship('Workspace', back_populates='owner')


class Workspace(Base):
    __tablename__ = 'workspaces'
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    owner_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    owner = relationship('User', back_populates='workspaces')
    documents = relationship('Document', back_populates='workspace')


class Document(Base):
    __tablename__ = 'documents'
    id = Column(Integer, primary_key=True, index=True)
    workspace_id = Column(Integer, ForeignKey('workspaces.id'), nullable=False, index=True)
    owner_id = Column(Integer, ForeignKey('users.id'), nullable=False, index=True)
    filename = Column(String(512), nullable=False)
    source_type = Column(String(50), default='upload')  # upload/url/crawl
    source_uri = Column(Text, default='')
    content_type = Column(String(100), default='')
    file_size = Column(Integer, default=0)
    storage_path = Column(Text, default='')
    status = Column(String(50), default='pending')  # pending/processing/indexed/failed
    error_message = Column(Text, default='')
    title = Column(String(512), default='')
    language = Column(String(32), default='')
    page_count = Column(Integer, default=0)
    word_count = Column(Integer, default=0)
    checksum = Column(String(128), default='', index=True)
    meta = Column(JSON, default=dict)
    version = Column(Integer, default=1)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    workspace = relationship('Workspace', back_populates='documents')
    chunks = relationship('Chunk', back_populates='document', cascade='all, delete-orphan')
    ingestions = relationship('IngestionJob', back_populates='document')


class IngestionJob(Base):
    __tablename__ = 'ingestion_jobs'
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey('documents.id'), nullable=False, index=True)
    status = Column(String(50), default='pending')
    stage = Column(String(100), default='queued')
    progress = Column(Float, default=0.0)
    message = Column(Text, default='')
    error = Column(Text, default='')
    started_at = Column(DateTime(timezone=True), nullable=True)
    finished_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    document = relationship('Document', back_populates='ingestions')


class Chunk(Base):
    __tablename__ = 'chunks'
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey('documents.id'), nullable=False, index=True)
    workspace_id = Column(Integer, ForeignKey('workspaces.id'), nullable=False, index=True)
    chunk_index = Column(Integer, default=0)
    text = Column(Text, nullable=False)
    text_hash = Column(String(128), default='', index=True)
    token_count = Column(Integer, default=0)
    page_number = Column(Integer, nullable=True)
    section = Column(String(512), default='')
    source_type = Column(String(50), default='')
    source_uri = Column(Text, default='')
    meta = Column(JSON, default=dict)
    embedding = Column(JSON, nullable=True)  # stored as JSON list; pgvector index created via raw SQL when available
    embedding_model = Column(String(255), default='')
    embedding_dimension = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    document = relationship('Document', back_populates='chunks')

Index('ix_chunks_doc_idx', Chunk.document_id, Chunk.chunk_index)


class Conversation(Base):
    __tablename__ = 'conversations'
    id = Column(Integer, primary_key=True, index=True)
    workspace_id = Column(Integer, ForeignKey('workspaces.id'), nullable=False, index=True)
    owner_id = Column(Integer, ForeignKey('users.id'), nullable=False, index=True)
    title = Column(String(255), default='New Chat')
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    messages = relationship('Message', back_populates='conversation', cascade='all, delete-orphan')


class Message(Base):
    __tablename__ = 'messages'
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey('conversations.id'), nullable=False, index=True)
    role = Column(String(20), nullable=False)  # user/assistant/system
    content = Column(Text, nullable=False)
    citations = Column(JSON, default=list)
    retrieval_meta = Column(JSON, default=dict)
    confidence = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    conversation = relationship('Conversation', back_populates='messages')


class EvaluationRun(Base):
    __tablename__ = 'evaluation_runs'
    id = Column(Integer, primary_key=True, index=True)
    workspace_id = Column(Integer, ForeignKey('workspaces.id'), nullable=False, index=True)
    owner_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    status = Column(String(50), default='pending')
    config = Column(JSON, default=dict)
    metrics = Column(JSON, default=dict)
    report_path = Column(Text, default='')
    error = Column(Text, default='')
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    finished_at = Column(DateTime(timezone=True), nullable=True)


class QueryLog(Base):
    __tablename__ = 'query_logs'
    id = Column(Integer, primary_key=True, index=True)
    workspace_id = Column(Integer, ForeignKey('workspaces.id'), nullable=False, index=True)
    owner_id = Column(Integer, ForeignKey('users.id'), nullable=False, index=True)
    conversation_id = Column(Integer, ForeignKey('conversations.id'), nullable=True)
    query = Column(Text, nullable=False)
    answer = Column(Text, default='')
    latency_ms = Column(Float, default=0.0)
    retrieval_latency_ms = Column(Float, default=0.0)
    rerank_latency_ms = Column(Float, default=0.0)
    generation_latency_ms = Column(Float, default=0.0)
    retrieved_count = Column(Integer, default=0)
    reranked_count = Column(Integer, default=0)
    model = Column(String(255), default='')
    trace_id = Column(String(64), default='')
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class SecurityEvent(Base):
    __tablename__ = 'security_events'
    id = Column(Integer, primary_key=True, index=True)
    workspace_id = Column(Integer, ForeignKey('workspaces.id'), nullable=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=True)
    event_type = Column(String(100), nullable=False)
    severity = Column(String(20), default='medium')
    source = Column(String(100), default='')
    detail = Column(JSON, default=dict)
    trace_id = Column(String(64), default='')
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class EmbeddingCache(Base):
    __tablename__ = 'embedding_cache'
    id = Column(Integer, primary_key=True, index=True)
    model = Column(String(255), index=True)
    text_hash = Column(String(128), index=True)
    embedding = Column(JSON)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (UniqueConstraint('model', 'text_hash', name='uq_embedding_cache'),)
