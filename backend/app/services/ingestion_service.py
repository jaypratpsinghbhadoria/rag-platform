
from __future__ import annotations
import os, uuid, shutil, hashlib, datetime
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.logging import get_logger
from app.models.models import Document, Chunk, IngestionJob
from app.ingestion.extractors.dispatcher import extract_file
from app.ingestion.loaders.web_loader import ingest_url, crawl_site
from app.ingestion.preprocessors.text_cleaner import normalize_text, content_hash, detect_language, quality_checks
from app.chunking.chunker import build_chunks
from app.embeddings.provider import get_embedding_provider, embed_texts_cached
from app.security.prompt_injection import sanitize_untrusted_text
from app.vectorstore.store import index_chunks_pgvector

logger = get_logger(__name__)


def _checksum(path: str) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            h.update(chunk)
    return h.hexdigest()


def save_upload(file_obj, filename: str) -> str:
    os.makedirs(settings.upload_dir, exist_ok=True)
    safe = os.path.basename(filename).replace('/', '_').replace('\\', '_')
    dest = os.path.join(settings.upload_dir, f"{uuid.uuid4().hex}_{safe}")
    with open(dest, 'wb') as f:
        shutil.copyfileobj(file_obj, f)
    return dest


def create_document(db: Session, *, workspace_id: int, owner_id: int, filename: str, source_type: str, source_uri: str, content_type: str, file_size: int, storage_path: str, checksum: str) -> Document:
    doc = Document(workspace_id=workspace_id, owner_id=owner_id, filename=filename, source_type=source_type,
                   source_uri=source_uri, content_type=content_type, file_size=file_size, storage_path=storage_path,
                   checksum=checksum, status='pending')
    db.add(doc)
    db.commit()
    db.refresh(doc)
    job = IngestionJob(document_id=doc.id, status='pending', stage='queued', progress=0.0)
    db.add(job)
    db.commit()
    return doc


def process_document(db: Session, document_id: int, *, embedding_provider_name=None, embedding_model=None, chunking_strategy=None, chunk_size=None, chunk_overlap=None) -> Document:
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise ValueError('Document not found')
    job = db.query(IngestionJob).filter(IngestionJob.document_id == doc.id).order_by(IngestionJob.id.desc()).first()
    if not job:
        job = IngestionJob(document_id=doc.id)
        db.add(job); db.commit(); db.refresh(job)

    def update(stage, progress, message='', status='processing'):
        job.status = status
        job.stage = stage
        job.progress = progress
        job.message = message
        if status == 'processing' and not job.started_at:
            job.started_at = datetime.datetime.utcnow()
        db.commit()

    try:
        doc.status = 'processing'
        doc.error_message = ''
        db.commit()
        update('extracting', 0.1, 'Extracting content')

        if doc.source_type == 'url':
            result = ingest_url(doc.source_uri, timeout=settings.crawl_timeout_seconds)
        else:
            ext = os.path.splitext(doc.filename)[1].lower()
            if ext == '.zip':
                result = _extract_zip(doc.storage_path, doc.filename)
            else:
                result = extract_file(doc.storage_path, doc.filename, ocr_enabled=settings.ocr_enabled)

        # normalize and security-sanitize
        update('preprocessing', 0.3, 'Preprocessing and sanitizing')
        all_text_parts = []
        blocks = []
        for b in result.blocks:
            text = normalize_text(b.text)
            if not text:
                continue
            text, det = sanitize_untrusted_text(text, source=doc.filename)
            if det.get('is_suspicious'):
                # log security event
                try:
                    from app.models.models import SecurityEvent
                    db.add(SecurityEvent(workspace_id=doc.workspace_id, user_id=doc.owner_id, event_type='prompt_injection_detected_in_document', severity='medium', source='ingestion', detail={'document_id': doc.id, 'filename': doc.filename, 'matches': det.get('matches',[])[:5]}))
                    db.commit()
                except Exception:
                    db.rollback()
            qc = quality_checks(text)
            if qc['is_empty']:
                continue
            b.text = text
            b.meta = {**(b.meta or {}), 'quality': qc, 'injection_scan': {'is_suspicious': det.get('is_suspicious', False), 'score': det.get('score',0.0)}}
            blocks.append(b)
            all_text_parts.append(text)

        full_text = '\n\n'.join(all_text_parts)
        if not full_text.strip():
            raise ValueError('No extractable text found in document')

        lang = detect_language(full_text)
        doc.language = lang
        doc.page_count = result.metadata.get('page_count', 0) or 0
        doc.word_count = len(full_text.split())
        doc.title = result.metadata.get('title') or doc.filename
        doc.meta = {**(doc.meta or {}), **(result.metadata or {}), 'warnings': result.warnings, 'extractor': result.extractor}

        # chunking
        update('chunking', 0.5, 'Chunking document')
        strat = chunking_strategy or settings.chunking_strategy
        csize = int(chunk_size or settings.chunk_size)
        coverlap = int(chunk_overlap or settings.chunk_overlap)
        chunks_to_store = []
        for b in blocks:
            b_chunks = build_chunks(b.text, strategy=strat, chunk_size=csize, overlap=coverlap, min_size=30, max_size=csize*4, section=b.section)
            for ch in b_chunks:
                chunks_to_store.append({
                    'text': ch.text,
                    'token_count': ch.token_count,
                    'text_hash': ch.text_hash,
                    'page_number': b.page_number,
                    'section': b.section or '',
                    'source_type': b.source_type or doc.source_type,
                    'source_uri': b.source_uri or doc.source_uri,
                    'meta': {**(b.meta or {}), **(ch.meta or {}), 'filename': doc.filename, 'document_id': doc.id},
                })

        # dedupe across blocks
        seen = set()
        deduped = []
        for c in chunks_to_store:
            if c['text_hash'] in seen:
                continue
            seen.add(c['text_hash'])
            deduped.append(c)
        chunks_to_store = deduped
        if not chunks_to_store:
            raise ValueError('Chunking produced no chunks (document may be empty or too small)')

        # embeddings
        update('embedding', 0.7, f'Embedding {len(chunks_to_store)} chunks')
        provider = get_embedding_provider(embedding_provider_name, embedding_model)
        texts = [c['text'] for c in chunks_to_store]
        vectors = embed_texts_cached(texts, provider, db=db)

        # store
        update('storing', 0.85, 'Storing chunks and vectors')
        # delete existing chunks for this document (reindex case)
        db.query(Chunk).filter(Chunk.document_id == doc.id).delete()
        db.commit()
        db_chunks = []
        for i, (c, vec) in enumerate(zip(chunks_to_store, vectors)):
            db_chunks.append(Chunk(
                document_id=doc.id, workspace_id=doc.workspace_id, chunk_index=i,
                text=c['text'], text_hash=c['text_hash'], token_count=c['token_count'],
                page_number=c['page_number'], section=c['section'], source_type=c['source_type'],
                source_uri=c['source_uri'], meta=c['meta'], embedding=vec,
                embedding_model=provider.model_name, embedding_dimension=provider.dimension
            ))
        db.add_all(db_chunks)
        db.commit()

        # pgvector index update
        try:
            ids = [c.id for c in db.query(Chunk).filter(Chunk.document_id == doc.id).all()]
            index_chunks_pgvector(db, ids, provider.dimension)
        except Exception as e:
            logger.warning('pgvector indexing step failed: %s', e)

        doc.status = 'indexed'
        doc.error_message = ''
        update('completed', 1.0, f'Indexed {len(db_chunks)} chunks', status='completed')
        job.finished_at = datetime.datetime.utcnow()
        db.commit()
        db.refresh(doc)
        return doc
    except Exception as e:
        logger.exception('Ingestion failed for document %s', document_id)
        doc.status = 'failed'
        doc.error_message = str(e)[:2000]
        job.status = 'failed'
        job.error = str(e)[:4000]
        job.stage = 'failed'
        job.finished_at = datetime.datetime.utcnow()
        db.commit()
        raise


def _extract_zip(path: str, filename: str):
    import zipfile, tempfile
    from app.ingestion.extractors.base import ExtractionResult, ExtractedBlock
    blocks = []
    warnings = []
    with tempfile.TemporaryDirectory() as td:
        with zipfile.ZipFile(path) as z:
            z.extractall(td)
        for root, _, files in os.walk(td):
            for fn in files:
                if fn.startswith('.') or fn.startswith('__MACOSX'):
                    continue
                fp = os.path.join(root, fn)
                try:
                    res = extract_file(fp, fn)
                    for b in res.blocks:
                        b.meta = {**(b.meta or {}), 'zip_source': filename, 'inner_file': fn}
                        b.section = b.section or fn
                    blocks.extend(res.blocks)
                    warnings.extend(res.warnings)
                except Exception as e:
                    warnings.append(f'Failed to extract {fn} from zip: {e}')
    return ExtractionResult(blocks=blocks, metadata={'format':'zip', 'source': filename}, warnings=warnings, extractor='zip')


def delete_document(db: Session, doc: Document):
    # delete chunks (cascade should handle but be explicit)
    db.query(Chunk).filter(Chunk.document_id == doc.id).delete()
    db.query(IngestionJob).filter(IngestionJob.document_id == doc.id).delete()
    # delete file
    if doc.storage_path and os.path.exists(doc.storage_path):
        try:
            os.remove(doc.storage_path)
        except Exception:
            pass
    db.delete(doc)
    db.commit()
