
from __future__ import annotations
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database.session import get_db
from app.core.security import get_current_user
from app.models.models import Document, Chunk, Conversation, Message, QueryLog, EvaluationRun, SecurityEvent, Workspace

router = APIRouter(prefix='/analytics', tags=['analytics'])


def _ws(db, user):
    ws = db.query(Workspace).filter(Workspace.owner_id == user.id).order_by(Workspace.id.asc()).first()
    return ws


@router.get('/overview')
def overview(db: Session = Depends(get_db), user=Depends(get_current_user)):
    ws = _ws(db, user)
    if not ws:
        return {'documents': 0}
    ws_id = ws.id
    total_docs = db.query(Document).filter(Document.workspace_id == ws_id).count()
    indexed = db.query(Document).filter(Document.workspace_id == ws_id, Document.status == 'indexed').count()
    failed = db.query(Document).filter(Document.workspace_id == ws_id, Document.status == 'failed').count()
    processing = db.query(Document).filter(Document.workspace_id == ws_id, Document.status.in_(['pending','processing'])).count()
    total_chunks = db.query(Chunk).filter(Chunk.workspace_id == ws_id).count()
    conversations = db.query(Conversation).filter(Conversation.workspace_id == ws_id).count()
    messages = db.query(Message).join(Conversation, Message.conversation_id == Conversation.id).filter(Conversation.workspace_id == ws_id).count()
    questions = db.query(QueryLog).filter(QueryLog.workspace_id == ws_id).count()
    avg_latency = db.query(func.avg(QueryLog.latency_ms)).filter(QueryLog.workspace_id == ws_id).scalar() or 0
    recent_docs = db.query(Document).filter(Document.workspace_id == ws_id).order_by(Document.created_at.desc()).limit(5).all()
    last_eval = db.query(EvaluationRun).filter(EvaluationRun.workspace_id == ws_id).order_by(EvaluationRun.created_at.desc()).first()
    sec_events = db.query(SecurityEvent).filter(SecurityEvent.workspace_id == ws_id).count()
    return {
        'total_documents': total_docs,
        'indexed_documents': indexed,
        'failed_documents': failed,
        'processing_documents': processing,
        'total_chunks': total_chunks,
        'total_conversations': conversations,
        'total_messages': messages,
        'total_questions': questions,
        'avg_latency_ms': round(float(avg_latency), 2),
        'security_events': sec_events,
        'last_evaluation': {'id': last_eval.id, 'status': last_eval.status, 'created_at': last_eval.created_at.isoformat() if last_eval.created_at else None, 'metrics': last_eval.metrics} if last_eval else None,
        'recent_documents': [
            {'id': d.id, 'filename': d.filename, 'status': d.status, 'created_at': d.created_at.isoformat() if d.created_at else None, 'error': d.error_message}
            for d in recent_docs
        ]
    }


@router.get('/queries')
def query_stats(db: Session = Depends(get_db), user=Depends(get_current_user)):
    ws = _ws(db, user)
    if not ws:
        return []
    rows = db.query(QueryLog).filter(QueryLog.workspace_id == ws.id).order_by(QueryLog.created_at.desc()).limit(50).all()
    return [
        {'id': r.id, 'query': r.query, 'latency_ms': r.latency_ms, 'retrieval_latency_ms': r.retrieval_latency_ms,
         'rerank_latency_ms': r.rerank_latency_ms, 'generation_latency_ms': r.generation_latency_ms,
         'retrieved_count': r.retrieved_count, 'reranked_count': r.reranked_count, 'model': r.model, 'created_at': r.created_at.isoformat() if r.created_at else None}
        for r in rows
    ]
