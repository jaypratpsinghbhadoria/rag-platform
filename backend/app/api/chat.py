
from __future__ import annotations
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
import json
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.core.security import get_current_user
from app.models.models import Conversation, Message, Workspace, QueryLog
from app.schemas.schemas import ChatRequest, ChatResponse, ConversationOut, MessageOut
from app.services.rag_service import answer_question
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix='/chat', tags=['chat'])


def _get_workspace(db: Session, user, workspace_id: Optional[int] = None) -> Workspace:
    if workspace_id:
        ws = db.query(Workspace).filter(Workspace.id == workspace_id, Workspace.owner_id == user.id).first()
    else:
        ws = db.query(Workspace).filter(Workspace.owner_id == user.id).order_by(Workspace.id.asc()).first()
    if not ws:
        ws = Workspace(name='Default Workspace', owner_id=user.id)
        db.add(ws); db.commit(); db.refresh(ws)
    return ws


@router.post('/sessions', response_model=ConversationOut)
def create_session(workspace_id: Optional[int] = None, db: Session = Depends(get_db), user=Depends(get_current_user)):
    ws = _get_workspace(db, user, workspace_id)
    conv = Conversation(workspace_id=ws.id, owner_id=user.id, title='New Chat')
    db.add(conv); db.commit(); db.refresh(conv)
    return conv


@router.get('/sessions', response_model=List[ConversationOut])
def list_sessions(workspace_id: Optional[int] = None, db: Session = Depends(get_db), user=Depends(get_current_user)):
    ws = _get_workspace(db, user, workspace_id)
    return db.query(Conversation).filter(Conversation.workspace_id == ws.id, Conversation.owner_id == user.id).order_by(Conversation.updated_at.desc()).all()


@router.get('/sessions/{conversation_id}/messages', response_model=List[MessageOut])
def get_messages(conversation_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    conv = db.query(Conversation).filter(Conversation.id == conversation_id, Conversation.owner_id == user.id).first()
    if not conv:
        raise HTTPException(status_code=404, detail='Conversation not found')
    return db.query(Message).filter(Message.conversation_id == conv.id).order_by(Message.created_at.asc()).all()


@router.delete('/sessions/{conversation_id}')
def delete_session(conversation_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    conv = db.query(Conversation).filter(Conversation.id == conversation_id, Conversation.owner_id == user.id).first()
    if not conv:
        raise HTTPException(status_code=404, detail='Conversation not found')
    db.delete(conv); db.commit()
    return {'status': 'deleted'}


def _run_chat(payload: ChatRequest, request: Request, workspace_id: Optional[int], db: Session, user):
    ws = _get_workspace(db, user, workspace_id)
    trace_id = getattr(request.state, 'trace_id', '')
    if payload.conversation_id:
        conv = db.query(Conversation).filter(Conversation.id == payload.conversation_id, Conversation.owner_id == user.id).first()
        if not conv:
            raise HTTPException(status_code=404, detail='Conversation not found')
    else:
        conv = Conversation(workspace_id=ws.id, owner_id=user.id, title=payload.question[:60] or 'New Chat')
        db.add(conv); db.commit(); db.refresh(conv)

    # store user message
    user_msg = Message(conversation_id=conv.id, role='user', content=payload.question)
    db.add(user_msg); db.commit()

    history_rows = db.query(Message).filter(Message.conversation_id == conv.id).order_by(Message.created_at.asc()).all()
    history = [{'role': m.role, 'content': m.content} for m in history_rows[-10:]]

    result = answer_question(db, workspace_id=ws.id, user_id=user.id, question=payload.question, conversation_history=history,
                             top_k=payload.top_k, rerank_top_n=payload.rerank_top_n, use_reranker=payload.use_reranker,
                             use_hybrid=payload.use_hybrid, use_query_rewrite=payload.use_query_rewrite, filters=payload.filters or {}, trace_id=trace_id)

    asst = Message(conversation_id=conv.id, role='assistant', content=result['answer'], citations=result['citations'], retrieval_meta=result.get('retrieval', {}), confidence=result.get('confidence'))
    db.add(asst)
    if conv.title == 'New Chat':
        conv.title = payload.question[:60]
    db.commit()

    # log query
    try:
        db.add(QueryLog(workspace_id=ws.id, owner_id=user.id, conversation_id=conv.id, query=payload.question, answer=result['answer'][:2000],
                        latency_ms=result.get('latency_ms',0), retrieval_latency_ms=result.get('retrieval',{}).get('retrieval_latency_ms',0),
                        rerank_latency_ms=result.get('retrieval',{}).get('rerank_latency_ms',0), generation_latency_ms=result.get('retrieval',{}).get('generation_latency_ms',0),
                        retrieved_count=result.get('retrieval',{}).get('fused_count',0), reranked_count=result.get('retrieval',{}).get('reranked_count',0),
                        model=result.get('retrieval',{}).get('llm_model',''), trace_id=trace_id))
        db.commit()
    except Exception:
        db.rollback()

    return ChatResponse(conversation_id=conv.id, answer=result['answer'], citations=result['citations'], confidence=result.get('confidence'),
                        grounded=result.get('grounded', True), insufficient_context=result.get('insufficient_context', False),
                        verification=result.get('verification', {}), retrieval=result.get('retrieval', {}), trace_id=trace_id)


@router.post('/ask', response_model=ChatResponse)
def ask(payload: ChatRequest, request: Request, workspace_id: Optional[int] = None, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return _run_chat(payload, request, workspace_id, db, user)


@router.post('/ask/stream')
def ask_stream(payload: ChatRequest, request: Request, workspace_id: Optional[int] = None, db: Session = Depends(get_db), user=Depends(get_current_user)):
    result = _run_chat(payload, request, workspace_id, db, user)
    def gen():
        # stream answer in chunks for UI compatibility
        text = result.answer or ''
        for i in range(0, len(text), 60):
            yield f"data: {json.dumps({'type':'token','content': text[i:i+60]})}\n\n"
        yield f"data: {json.dumps({'type':'done','result': result.model_dump()})}\n\n"
    return StreamingResponse(gen(), media_type='text/event-stream')
