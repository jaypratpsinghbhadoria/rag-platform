
from __future__ import annotations
from typing import List, Dict, Any, Optional
import re
from rank_bm25 import BM25Okapi
from sqlalchemy.orm import Session
from app.models.models import Chunk

def _tokenize(text: str) -> List[str]:
    return re.findall(r"[A-Za-z0-9_]+", (text or '').lower())


def bm25_search(db: Session, workspace_id: int, query: str, top_k: int = 20, filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    filters = filters or {}
    q = db.query(Chunk).filter(Chunk.workspace_id == workspace_id)
    if filters.get('document_id'):
        q = q.filter(Chunk.document_id == int(filters['document_id']))
    rows = q.all()
    if not rows:
        return []
    corpus = [_tokenize(r.text) for r in rows]
    bm25 = BM25Okapi(corpus)
    scores = bm25.get_scores(_tokenize(query))
    ranked = []
    for row, score in zip(rows, scores):
        ranked.append({
            'chunk_id': row.id, 'document_id': row.document_id, 'workspace_id': row.workspace_id,
            'chunk_index': row.chunk_index, 'text': row.text, 'page_number': row.page_number,
            'section': row.section or '', 'source_type': row.source_type or '', 'source_uri': row.source_uri or '',
            'meta': row.meta or {}, 'embedding_model': row.embedding_model,
            'filename': row.document.filename if row.document else '',
            'title': (row.document.title if row.document else '') or (row.document.filename if row.document else ''),
            'score': float(score), 'retrieval_method': 'bm25'
        })
    ranked.sort(key=lambda x: x['score'], reverse=True)
    return ranked[:top_k]
