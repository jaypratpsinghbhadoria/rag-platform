
from __future__ import annotations
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from sqlalchemy.pool import StaticPool
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

def _make_engine(url: str):
    kwargs = {}
    if url.startswith('sqlite'):
        kwargs['connect_args'] = {'check_same_thread': False}
        kwargs['poolclass'] = StaticPool
    else:
        kwargs['pool_pre_ping'] = True
        kwargs['pool_size'] = 5
        kwargs['max_overflow'] = 10
    return create_engine(url, **kwargs)

engine = _make_engine(settings.database_url)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def is_postgres() -> bool:
    return engine.dialect.name == 'postgresql'


def init_db():
    # create pgvector extension if postgres
    if is_postgres():
        with engine.connect() as conn:
            try:
                conn.execute(text('CREATE EXTENSION IF NOT EXISTS vector'))
                conn.commit()
            except Exception as e:
                logger.warning('Could not create vector extension (may already exist): %s', e)
    from app.models import models  # noqa
    Base.metadata.create_all(bind=engine)
    # pgvector column/index
    if is_postgres():
        from app.vectorstore.store import ensure_pgvector_column, create_hnsw_index
        try:
            ensure_pgvector_column(engine)
            create_hnsw_index(engine)
        except Exception as e:
            logger.warning('pgvector setup warning: %s', e)
        with engine.connect() as conn:
            try:
                conn.execute(text("""
                    CREATE INDEX IF NOT EXISTS ix_chunks_text_gin ON chunks USING gin(to_tsvector('english', coalesce(text,'')))
                """))
                conn.commit()
            except Exception as e:
                logger.warning('Could not create GIN index: %s', e)
