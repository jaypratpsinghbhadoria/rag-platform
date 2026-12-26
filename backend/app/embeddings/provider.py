
from __future__ import annotations
import hashlib
import math
import json
from typing import List, Optional, Dict, Any
import numpy as np
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class EmbeddingProvider:
    name: str = 'base'
    model_name: str = ''
    dimension: int = 0

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        raise NotImplementedError

    def embed_query(self, text: str) -> List[float]:
        return self.embed_texts([text])[0]

    def info(self) -> Dict[str, Any]:
        return {'provider': self.name, 'model': self.model_name, 'dimension': self.dimension}


class LocalHashEmbeddingProvider(EmbeddingProvider):
    """Deterministic local embedding using feature hashing (no external model download).
    Real vectors, stable for same input, suitable for offline/test environments."""
    name = 'local_hash'

    def __init__(self, model_name: str = 'local-hash-384', dimension: int = 384):
        self.model_name = model_name
        self.dimension = dimension

    def _tokenize(self, text: str) -> List[str]:
        import re
        toks = re.findall(r"[A-Za-z0-9_]+", (text or '').lower())
        # add char ngrams for robustness
        grams = []
        for t in toks:
            if len(t) >= 3:
                grams.extend([t[i:i+3] for i in range(len(t)-2)])
        return toks + grams

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        vecs = []
        for text in texts:
            v = np.zeros(self.dimension, dtype=np.float32)
            tokens = self._tokenize(text)
            if not tokens:
                vecs.append(v.tolist())
                continue
            for tok in tokens:
                h = hashlib.md5(tok.encode('utf-8')).digest()
                idx = int.from_bytes(h[:4], 'little') % self.dimension
                sign = 1.0 if (h[4] % 2 == 0) else -1.0
                v[idx] += sign
            norm = np.linalg.norm(v)
            if norm > 0:
                v = v / norm
            vecs.append(v.astype(float).tolist())
        return vecs


class SentenceTransformerProvider(EmbeddingProvider):
    name = 'sentence_transformers'

    def __init__(self, model_name: str, dimension: Optional[int] = None):
        from sentence_transformers import SentenceTransformer
        self.model_name = model_name
        self.model = SentenceTransformer(model_name)
        # detect dimension
        test = self.model.encode(['dimension probe'], normalize_embeddings=True)
        self.dimension = int(test.shape[1])
        if dimension and dimension != self.dimension:
            logger.warning('Configured dimension %s != model dimension %s; using model dimension', dimension, self.dimension)

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        emb = self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        return [e.astype(float).tolist() for e in emb]


class E5Provider(SentenceTransformerProvider):
    name = 'e5'
    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        texts = [f"passage: {t}" for t in texts]
        return super().embed_texts(texts)
    def embed_query(self, text: str) -> List[float]:
        return super().embed_texts([f"query: {text}"])[0]


class BGEProvider(SentenceTransformerProvider):
    name = 'bge'


class OpenAICompatibleEmbeddingProvider(EmbeddingProvider):
    name = 'openai_compatible'
    def __init__(self, model_name: str, base_url: str, api_key: str, dimension: int = 1536):
        self.model_name = model_name
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key
        self.dimension = dimension

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        import httpx
        headers = {'Authorization': f'Bearer {self.api_key}', 'Content-Type': 'application/json'}
        url = f"{self.base_url}/embeddings"
        resp = httpx.post(url, headers=headers, json={'model': self.model_name, 'input': texts}, timeout=60)
        resp.raise_for_status()
        data = resp.json()
        vecs = [item['embedding'] for item in data['data']]
        if vecs:
            self.dimension = len(vecs[0])
        return vecs


def get_embedding_provider(provider: Optional[str] = None, model_name: Optional[str] = None, dimension: Optional[int] = None) -> EmbeddingProvider:
    provider = (provider or settings.embedding_provider or 'local_hash').lower()
    model_name = model_name or settings.embedding_model
    dimension = dimension or settings.embedding_dimension

    if provider in {'local_hash', 'hash', 'local'}:
        return LocalHashEmbeddingProvider(model_name=model_name or 'local-hash-384', dimension=dimension or 384)

    if provider in {'sentence_transformers', 'sentence-transformer', 'st', 'bge', 'e5'}:
        try:
            if provider == 'e5' or 'e5' in (model_name or '').lower():
                return E5Provider(model_name=model_name, dimension=dimension)
            if provider == 'bge' or 'bge' in (model_name or '').lower():
                return BGEProvider(model_name=model_name, dimension=dimension)
            return SentenceTransformerProvider(model_name=model_name, dimension=dimension)
        except Exception as e:
            logger.warning('Falling back to local_hash embeddings because model load failed: %s', e)
            return LocalHashEmbeddingProvider(model_name='local-hash-384', dimension=dimension or 384)

    if provider in {'openai', 'openai_compatible'}:
        if not settings.openai_api_key or not settings.openai_api_base:
            logger.warning('OpenAI embedding config missing; falling back to local_hash')
            return LocalHashEmbeddingProvider(dimension=dimension or 384)
        return OpenAICompatibleEmbeddingProvider(model_name=model_name, base_url=settings.openai_api_base, api_key=settings.openai_api_key, dimension=dimension or 1536)

    logger.warning('Unknown embedding provider %s, using local_hash', provider)
    return LocalHashEmbeddingProvider(dimension=dimension or 384)


def embed_texts_cached(texts: List[str], provider: EmbeddingProvider, db=None) -> List[List[float]]:
    """Batch embed with optional DB cache."""
    if not texts:
        return []
    from app.ingestion.preprocessors.text_cleaner import content_hash
    results: List[Optional[List[float]]] = [None] * len(texts)
    to_compute = []
    to_compute_idx = []
    if db is not None and settings.embedding_cache_enabled:
        from app.models.models import EmbeddingCache
        for i, t in enumerate(texts):
            h = content_hash(t)
            row = db.query(EmbeddingCache).filter(EmbeddingCache.model == provider.model_name, EmbeddingCache.text_hash == h).first()
            if row and row.embedding:
                results[i] = row.embedding
            else:
                to_compute.append(t)
                to_compute_idx.append((i, h))
    else:
        to_compute = list(texts)
        to_compute_idx = [(i, content_hash(t)) for i, t in enumerate(texts)]

    if to_compute:
        computed = provider.embed_texts(to_compute)
        # validate dimensions
        for vec in computed:
            if len(vec) != provider.dimension:
                # adjust
                if len(vec) > provider.dimension:
                    vec = vec[:provider.dimension]
                else:
                    vec = vec + [0.0] * (provider.dimension - len(vec))
        for (i, h), vec in zip(to_compute_idx, computed):
            results[i] = vec
            if db is not None and settings.embedding_cache_enabled:
                try:
                    from app.models.models import EmbeddingCache
                    existing = db.query(EmbeddingCache).filter(EmbeddingCache.model == provider.model_name, EmbeddingCache.text_hash == h).first()
                    if not existing:
                        db.add(EmbeddingCache(model=provider.model_name, text_hash=h, embedding=vec))
                        db.commit()
                except Exception:
                    db.rollback()
    # fill any missing
    for i, v in enumerate(results):
        if v is None:
            results[i] = [0.0] * provider.dimension
    return results  # type: ignore
