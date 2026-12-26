
from __future__ import annotations
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from typing import List
import os

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    app_name: str = 'RAG Platform'
    app_env: str = 'development'
    debug: bool = True
    secret_key: str = 'change-me-in-production-use-a-long-random-string'
    api_v1_prefix: str = '/api/v1'
    cors_origins: str = 'http://localhost:5173,http://localhost:3000'

    database_url: str = 'sqlite:///./data/rag.db'
    redis_url: str = 'redis://localhost:6379/0'

    access_token_expire_minutes: int = 60
    default_admin_email: str = 'admin@example.com'
    default_admin_password: str = 'changeme123'

    embedding_provider: str = 'sentence_transformers'
    embedding_model: str = 'BAAI/bge-base-en-v1.5'
    embedding_dimension: int = 768
    embedding_batch_size: int = 32
    embedding_cache_enabled: bool = True

    llm_provider: str = 'groq'
    llm_model: str = 'llama-3.3-70b-versatile'
    ollama_base_url: str = 'http://localhost:11434'
    ollama_model: str = 'qwen2.5:7b-instruct'
    groq_api_key: str = ''
    groq_model: str = 'llama-3.3-70b-versatile'
    groq_base_url: str = 'https://api.groq.com/openai/v1'
    openai_api_base: str = ''
    openai_api_key: str = ''
    openai_model: str = 'gpt-4o-mini'
    hf_model: str = 'google/flan-t5-base'

    retrieval_top_k: int = 20
    retrieval_semantic_weight: float = 0.6
    retrieval_keyword_weight: float = 0.4
    reranker_enabled: bool = True
    reranker_provider: str = 'cross_encoder'
    reranker_model: str = 'BAAI/bge-reranker-base'
    rerank_top_n: int = 5
    context_token_budget: int = 3000
    similarity_threshold: float = 0.0

    chunk_size: int = 800
    chunk_overlap: int = 120
    chunking_strategy: str = 'recursive'

    max_upload_size_mb: int = 50
    upload_dir: str = './data/uploads'
    ocr_enabled: bool = True
    crawl_max_pages: int = 10
    crawl_max_depth: int = 2
    crawl_timeout_seconds: int = 10

    enable_prompt_injection_defense: bool = True
    enable_pii_log_redaction: bool = True

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(',') if o.strip()]

settings = Settings()
