
from __future__ import annotations
from typing import List, Dict, Any, Optional
from app.core.logging import get_logger

logger = get_logger(__name__)


class Reranker:
    name = 'base'
    def rerank(self, query: str, candidates: List[Dict[str, Any]], top_n: int = 5) -> List[Dict[str, Any]]:
        raise NotImplementedError


class HeuristicReranker(Reranker):
    name = 'local_heuristic'

    def rerank(self, query: str, candidates: List[Dict[str, Any]], top_n: int = 5) -> List[Dict[str, Any]]:
        import re
        q_terms = set(re.findall(r"[A-Za-z0-9_]+", query.lower()))
        scored = []
        for c in candidates:
            text = (c.get('text') or '').lower()
            t_terms = set(re.findall(r"[A-Za-z0-9_]+", text))
            overlap = len(q_terms & t_terms) / max(1, len(q_terms))
            phrase_bonus = 0.1 if any(qt in text for qt in list(q_terms)[:5]) else 0.0
            # prefer shorter dense chunks slightly? no, prefer informative
            base = float(c.get('score', 0.0))
            rerank_score = 0.7 * overlap + 0.3 * min(1.0, base) + phrase_bonus
            item = dict(c)
            item['rerank_score'] = rerank_score
            item['original_score'] = c.get('score', 0.0)
            scored.append(item)
        scored.sort(key=lambda x: x['rerank_score'], reverse=True)
        return scored[:top_n]


class CrossEncoderReranker(Reranker):
    name = 'cross_encoder'
    def __init__(self, model_name: str = 'cross-encoder/ms-marco-MiniLM-L-6-v2'):
        from sentence_transformers import CrossEncoder
        self.model_name = model_name
        self.model = CrossEncoder(model_name)

    def rerank(self, query: str, candidates: List[Dict[str, Any]], top_n: int = 5) -> List[Dict[str, Any]]:
        if not candidates:
            return []
        pairs = [(query, c.get('text','')[:2000]) for c in candidates]
        scores = self.model.predict(pairs)
        scored = []
        for c, s in zip(candidates, scores):
            item = dict(c)
            item['rerank_score'] = float(s)
            item['original_score'] = c.get('score', 0.0)
            scored.append(item)
        scored.sort(key=lambda x: x['rerank_score'], reverse=True)
        return scored[:top_n]


def get_reranker(provider: Optional[str] = None, model_name: Optional[str] = None) -> Reranker:
    provider = (provider or 'local_heuristic').lower()
    model_name = model_name or 'cross-encoder/ms-marco-MiniLM-L-6-v2'
    if provider in {'cross_encoder', 'bge_reranker', 'sentence_transformers'}:
        try:
            return CrossEncoderReranker(model_name=model_name)
        except Exception as e:
            logger.warning('Cross-encoder reranker unavailable, falling back to heuristic: %s', e)
            return HeuristicReranker()
    return HeuristicReranker()
