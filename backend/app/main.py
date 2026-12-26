
from __future__ import annotations
import os
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.core.config import settings
from app.core.logging import setup_logging, new_trace_id
from app.database.session import init_db, SessionLocal
from app.models.models import User, Workspace
from app.core.security import get_password_hash
from app.api import auth, documents, chat, config as config_api, evaluation, analytics

setup_logging('DEBUG' if settings.debug else 'INFO')

app = FastAPI(title=settings.app_name, version='1.0.0', openapi_url=f"{settings.api_v1_prefix}/openapi.json")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list or ['*'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)


@app.middleware('http')
async def add_trace_id(request: Request, call_next):
    trace_id = request.headers.get('x-trace-id') or new_trace_id()
    request.state.trace_id = trace_id
    response = await call_next(request)
    response.headers['x-trace-id'] = trace_id
    return response


@app.on_event('startup')
def on_startup():
    os.makedirs(settings.upload_dir, exist_ok=True)
    os.makedirs('./data', exist_ok=True)
    init_db()
    # seed default admin and workspace
    db = SessionLocal()
    try:
        admin = db.query(User).filter(User.email == settings.default_admin_email).first()
        if not admin:
            admin = User(email=settings.default_admin_email, hashed_password=get_password_hash(settings.default_admin_password), full_name='Admin', role='admin')
            db.add(admin)
            db.commit()
            db.refresh(admin)
        ws = db.query(Workspace).filter(Workspace.owner_id == admin.id).first()
        if not ws:
            ws = Workspace(name='Default Workspace', owner_id=admin.id)
            db.add(ws)
            db.commit()
    finally:
        db.close()


app.include_router(auth.router, prefix=settings.api_v1_prefix)
app.include_router(documents.router, prefix=settings.api_v1_prefix)
app.include_router(chat.router, prefix=settings.api_v1_prefix)
app.include_router(config_api.router, prefix=settings.api_v1_prefix)
app.include_router(evaluation.router, prefix=settings.api_v1_prefix)
app.include_router(analytics.router, prefix=settings.api_v1_prefix)


@app.get('/')
def root():
    return {'name': settings.app_name, 'status': 'ok', 'docs': f"{settings.api_v1_prefix}/docs"}


@app.get(f"{settings.api_v1_prefix}/health")
def health():
    # basic DB check
    from app.database.session import engine
    from sqlalchemy import text
    db_ok = False
    err = None
    try:
        with engine.connect() as conn:
            conn.execute(text('SELECT 1'))
        db_ok = True
    except Exception as e:
        err = str(e)
    return {'status': 'ok' if db_ok else 'degraded', 'database': db_ok, 'error': err}
