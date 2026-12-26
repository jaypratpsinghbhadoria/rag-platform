
from __future__ import annotations
import os, shutil
from typing import List, Optional
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Form, BackgroundTasks, Query
from sqlalchemy.orm import Session
from app.database.session import get_db, SessionLocal
from app.core.security import get_current_user
from app.core.config import settings
from app.models.models import Document, Workspace, IngestionJob, Chunk
from app.schemas.schemas import DocumentOut, IngestURLRequest
from app.services.ingestion_service import save_upload, create_document, process_document, delete_document, _checksum
from app.security.ssrf import validate_url

router = APIRouter(prefix='/documents', tags=['documents'])

ALLOWED_EXTS = {'.pdf','.docx','.doc','.txt','.md','.markdown','.rtf','.html','.htm','.xml','.xlsx','.xls','.csv','.tsv','.json','.jsonl','.parquet','.pptx','.ppt','.epub','.zip','.png','.jpg','.jpeg','.tiff','.bmp','.webp','.log','.py','.js','.ts','.tsx','.java','.go','.rs','.c','.cpp','.h','.yaml','.yml','.toml','.ini','.cfg','.sh'}


def _get_workspace(db: Session, user, workspace_id: Optional[int] = None) -> Workspace:
    if workspace_id:
        ws = db.query(Workspace).filter(Workspace.id == workspace_id, Workspace.owner_id == user.id).first()
    else:
        ws = db.query(Workspace).filter(Workspace.owner_id == user.id).order_by(Workspace.id.asc()).first()
    if not ws:
        ws = Workspace(name='Default Workspace', owner_id=user.id)
        db.add(ws); db.commit(); db.refresh(ws)
    return ws


def _process_doc_bg(document_id: int):
    db = SessionLocal()
    try:
        process_document(db, document_id)
    except Exception:
        pass
    finally:
        db.close()


@router.post('/upload', response_model=List[DocumentOut])
async def upload_documents(background_tasks: BackgroundTasks, files: List[UploadFile] = File(...), workspace_id: Optional[int] = Form(None), db: Session = Depends(get_db), user=Depends(get_current_user)):
    ws = _get_workspace(db, user, workspace_id)
    docs = []
    for f in files:
        name = os.path.basename(f.filename or 'upload')
        ext = os.path.splitext(name)[1].lower()
        if ext not in ALLOWED_EXTS:
            raise HTTPException(status_code=400, detail=f'Unsupported file type: {ext}. Allowed: {sorted(list(ALLOWED_EXTS))}')
        # size check
        content = await f.read()
        size = len(content)
        if size > settings.max_upload_size_mb * 1024 * 1024:
            raise HTTPException(status_code=400, detail=f'File {name} exceeds max size {settings.max_upload_size_mb}MB')
        from io import BytesIO
        storage_path = save_upload(BytesIO(content), name)
        checksum = _checksum(storage_path)
        # duplicate detection
        existing = db.query(Document).filter(Document.workspace_id == ws.id, Document.checksum == checksum, Document.status == 'indexed').first()
        if existing:
            # still return existing but mark meta
            existing.meta = {**(existing.meta or {}), 'duplicate_detected': True}
            db.commit()
            docs.append(existing)
            continue
        doc = create_document(db, workspace_id=ws.id, owner_id=user.id, filename=name, source_type='upload', source_uri='', content_type=f.content_type or '', file_size=size, storage_path=storage_path, checksum=checksum)
        background_tasks.add_task(_process_doc_bg, doc.id)
        docs.append(doc)
    return docs


@router.post('/ingest-url', response_model=List[DocumentOut])
def ingest_url_endpoint(payload: IngestURLRequest, background_tasks: BackgroundTasks, workspace_id: Optional[int] = None, db: Session = Depends(get_db), user=Depends(get_current_user)):
    ws = _get_workspace(db, user, workspace_id)
    try:
        url = validate_url(payload.url)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    urls = [url]
    if payload.crawl:
        from app.ingestion.loaders.web_loader import crawl_site
        pages = crawl_site(url, max_pages=min(payload.max_pages, settings.crawl_max_pages), max_depth=min(payload.max_depth, settings.crawl_max_depth), timeout=settings.crawl_timeout_seconds)
        urls = [p['url'] for p in pages if p.get('status') == 'ok']
        if not urls:
            urls = [url]
    docs = []
    for u in urls:
        existing = db.query(Document).filter(Document.workspace_id == ws.id, Document.source_uri == u, Document.status == 'indexed').first()
        if existing:
            existing.meta = {**(existing.meta or {}), 'duplicate_detected': True}
            db.commit(); docs.append(existing); continue
        doc = create_document(db, workspace_id=ws.id, owner_id=user.id, filename=os.path.basename(u) or u[:80], source_type='url', source_uri=u, content_type='text/html', file_size=0, storage_path='', checksum='')
        background_tasks.add_task(_process_doc_bg, doc.id)
        docs.append(doc)
    return docs


@router.get('', response_model=List[DocumentOut])
def list_documents(status: Optional[str] = None, workspace_id: Optional[int] = None, db: Session = Depends(get_db), user=Depends(get_current_user)):
    ws = _get_workspace(db, user, workspace_id)
    q = db.query(Document).filter(Document.workspace_id == ws.id)
    if status:
        q = q.filter(Document.status == status)
    return q.order_by(Document.created_at.desc()).all()


@router.get('/{doc_id}', response_model=DocumentOut)
def get_document(doc_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    doc = db.query(Document).filter(Document.id == doc_id, Document.owner_id == user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail='Document not found')
    return doc


@router.get('/{doc_id}/status')
def get_document_status(doc_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    doc = db.query(Document).filter(Document.id == doc_id, Document.owner_id == user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail='Document not found')
    job = db.query(IngestionJob).filter(IngestionJob.document_id == doc.id).order_by(IngestionJob.id.desc()).first()
    chunk_count = db.query(Chunk).filter(Chunk.document_id == doc.id).count()
    return {'document_id': doc.id, 'status': doc.status, 'error': doc.error_message, 'chunk_count': chunk_count,
            'job': {'status': job.status, 'stage': job.stage, 'progress': job.progress, 'message': job.message, 'error': job.error} if job else None}


@router.post('/{doc_id}/reindex', response_model=DocumentOut)
def reindex_document(doc_id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db), user=Depends(get_current_user)):
    doc = db.query(Document).filter(Document.id == doc_id, Document.owner_id == user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail='Document not found')
    doc.status = 'pending'
    doc.error_message = ''
    job = IngestionJob(document_id=doc.id, status='pending', stage='queued', progress=0.0)
    db.add(job); db.commit()
    background_tasks.add_task(_process_doc_bg, doc.id)
    db.refresh(doc)
    return doc


@router.delete('/{doc_id}')
def delete_document_endpoint(doc_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    doc = db.query(Document).filter(Document.id == doc_id, Document.owner_id == user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail='Document not found')
    delete_document(db, doc)
    return {'status': 'deleted', 'id': doc_id}
