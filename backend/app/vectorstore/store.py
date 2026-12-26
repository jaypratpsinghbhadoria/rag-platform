
from __future__ import annotations
from typing import List, Dict, Any, Optional
import json
import numpy as np
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.models.models import Chunk
from app.database.session import is_postgres
from app.core.logging import get_logger

logger = get_logger(__name__)


def ensure_pgvector_column(engine):
    if not is_postgres():
        return
    with engine.connect() as conn:
        try:
            conn.execute(text('CREATE EXTENSION IF NOT EXISTS vector'))
            conn.commit()
        except Exception as e:
            logger.warning('pgvector extension not available: %s', e)
            return
        # add column if not exists
        try:
            conn.execute(text("ALTER TABLE chunks ADD COLUMN IF NOT EXISTS embedding_vec vector"))
            conn.commit()
        except Exception as e:
            # older postgres or already exists
            logger.warning('Could not add embedding_vec column: %s', e)
            conn.rollback()


def index_chunks_pgvector(db: Session, chunk_ids: List[int], dimension: int):
    if not is_postgres() or not chunk_ids:
        return
    # set dimension-specific vector by updating with cast; pgvector column is untyped vector
    try:
        for cid in chunk_ids:
            db.execute(text("""
                UPDATE chunks SET embedding_vec = (embedding::text)::vector
                WHERE id = :id AND embedding IS NOT NULL
            """), {'id': cid})
        db.commit()
    except Exception as e:
        db.rollback()
        logger.warning('Could not update embedding_vec: %s', e)


def create_hnsw_index(engine, dimension: int = 384):
    if not is_postgres():
        return
    with engine.connect() as conn:
        try:
            # can't parameterize dimension in index easily; create generic index
            conn.execute(text("""
                CREATE INDEX IF NOT EXISTS ix_chunks_embedding_vec_hnsw
                ON chunks USING hnsw (embedding_vec vector_cosine_ops)
            """))
            conn.commit()
        except Exception as e:
            logger.warning('HNSW index creation skipped: %s', e)
            conn.rollback()


def cosine_sim(a: List[float], b: List[float]) -> float:
    va = np.array(a, dtype=np.float32)
    vb = np.array(b, dtype=np.float32)
    na = np.linalg.norm(va); nb = np.linalg.norm(vb)
    if na == 0 or nb == 0:
        return 0.0
    return float(np.dot(va, vb) / (na * nb))


def semantic_search(db: Session, workspace_id: int, query_embedding: List[float], top_k: int = 20,
                    filters: Optional[Dict[str, Any]] = None, embedding_model: Optional[str] = None) -> List[Dict[str, Any]]:
    filters = filters or {}
    # try pgvector SQL first
    if is_postgres():
        try:
            q = """
            SELECT c.id, c.document_id, c.workspace_id, c.chunk_index, c.text, c.page_number, c.section,
                   c.source_type, c.source_uri, c.meta, c.embedding_model, c.embedding_dimension,
                   d.filename, d.title,
                   1 - (c.embedding_vec <=> (:qvec)::vector) AS score
            FROM chunks c
            JOIN documents d ON d.id = c.document_id
            WHERE c.workspace_id = :workspace_id AND c.embedding_vec IS NOT NULL
            """
            params: Dict[str, Any] = {'workspace_id': workspace_id, 'qvec': json.dumps(query_embedding)}
            if embedding_model:
                q += " AND c.embedding_model = :embedding_model"
                params['embedding_model'] = embedding_model
            if filters.get('document_id'):
                q += " AND c.document_id = :document_id"
                params['document_id'] = int(filters['document_id'])
            q += " ORDER BY c.embedding_vec <=> (:qvec)::vector LIMIT :limit"
            params['limit'] = top_k
            rows = db.execute(text(q), params).mappings().all()
            if rows:
                out = []
                for r in rows:
                    out.append({
                        'chunk_id': r['id'], 'document_id': r['document_id'], 'workspace_id': r['workspace_id'],
                        'chunk_index': r['chunk_index'], 'text': r['text'], 'page_number': r['page_number'],
                        'section': r['section'], 'source_type': r['source_type'], 'source_uri': r['source_uri'],
                        'meta': r['meta'] or {}, 'embedding_model': r['embedding_model'], 'filename': r['filename'],
                        'title': r['title'] or r['filename'], 'score': float(r['score'] or 0.0), 'retrieval_method': 'semantic_pgvector'
                    })
                return out
        except Exception as e:
            logger.warning('pgvector search failed, falling back to python cosine: %s', e)
            db.rollback()

    # python fallback
    query = db.query(Chunk).filter(Chunk.workspace_id == workspace_id, Chunk.embedding.isnot(None))
    if embedding_model:
        query = query.filter(Chunk.embedding_model == embedding_model)
    if filters.get('document_id'):
        query = query.filter(Chunk.document_id == int(filters['document_id']))
    rows = query.all()
    scored = []
    for c in rows:
        emb = c.embedding
        if not emb:
            continue
        score = cosine_sim(query_embedding, emb)
        scored.append({
            'chunk_id': c.id, 'document_id': c.document_id, 'workspace_id': c.workspace_id,
            'chunk_index': c.chunk_index, 'text': c.text, 'page_number': c.page_number,
            'section': c.section or '', 'source_type': c.source_type or '', 'source_uri': c.source_uri or '',
            'meta': c.meta or {}, 'embedding_model': c.embedding_model, 'filename': c.document.filename if c.document else '',
            'title': (c.document.title if c.document else '') or (c.document.filename if c.document else ''),
            'score': score, 'retrieval_method': 'semantic_cosine'
        })
    scored.sort(key=lambda x: x['score'], reverse=True)
    return scored[:top_k]
