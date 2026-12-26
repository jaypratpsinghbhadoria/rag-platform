
from __future__ import annotations
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from app.database.session import get_db, SessionLocal
from app.core.security import get_current_user
from app.models.models import EvaluationRun, Workspace
from app.schemas.schemas import EvaluationRequest
from app.evaluation.runner import run_evaluation

router = APIRouter(prefix='/evaluation', tags=['evaluation'])


def _ws(db, user):
    ws = db.query(Workspace).filter(Workspace.owner_id == user.id).order_by(Workspace.id.asc()).first()
    if not ws:
        raise HTTPException(status_code=400, detail='No workspace found')
    return ws


@router.post('/run')
def run(payload: EvaluationRequest, db: Session = Depends(get_db), user=Depends(get_current_user)):
    ws = _ws(db, user)
    try:
        report = run_evaluation(db, ws.id, user.id, name=payload.name)
        return report
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get('/runs')
def list_runs(db: Session = Depends(get_db), user=Depends(get_current_user)):
    ws = _ws(db, user)
    runs = db.query(EvaluationRun).filter(EvaluationRun.workspace_id == ws.id).order_by(EvaluationRun.created_at.desc()).limit(20).all()
    return [{'id': r.id, 'status': r.status, 'metrics': r.metrics, 'report_path': r.report_path, 'error': r.error, 'created_at': r.created_at.isoformat() if r.created_at else None, 'finished_at': r.finished_at.isoformat() if r.finished_at else None} for r in runs]


@router.get('/runs/{run_id}')
def get_run(run_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    ws = _ws(db, user)
    r = db.query(EvaluationRun).filter(EvaluationRun.id == run_id, EvaluationRun.workspace_id == ws.id).first()
    if not r:
        raise HTTPException(status_code=404, detail='Run not found')
    return {'id': r.id, 'status': r.status, 'metrics': r.metrics, 'report_path': r.report_path, 'error': r.error, 'config': r.config, 'created_at': r.created_at.isoformat() if r.created_at else None}
