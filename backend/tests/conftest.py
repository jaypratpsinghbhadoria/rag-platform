import os, tempfile, shutil
import pytest
from fastapi.testclient import TestClient

# configure test env before importing app
os.environ['DATABASE_URL'] = 'sqlite:///./data/test.db'
os.environ['UPLOAD_DIR'] = './data/test_uploads'
os.environ['EMBEDDING_PROVIDER'] = 'local_hash'
os.environ['EMBEDDING_MODEL'] = 'local-hash-384'
os.environ['LLM_PROVIDER'] = 'local_extract'
os.environ['RERANKER_PROVIDER'] = 'local_heuristic'
os.environ['SECRET_KEY'] = 'test-secret'

from app.main import app
from app.database.session import Base, engine, SessionLocal
from app.models.models import User, Workspace
from app.core.security import get_password_hash


@pytest.fixture(autouse=True)
def setup_db():
    os.makedirs('./data/test_uploads', exist_ok=True)
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    admin = User(email='admin@example.com', hashed_password=get_password_hash('changeme123'), full_name='Admin', role='admin')
    db.add(admin); db.commit(); db.refresh(admin)
    ws = Workspace(name='Default Workspace', owner_id=admin.id)
    db.add(ws); db.commit()
    db.close()
    yield
    # cleanup
    try:
        Base.metadata.drop_all(bind=engine)
    except Exception:
        pass


@pytest.fixture()
def client():
    return TestClient(app)


@pytest.fixture()
def auth_headers(client):
    r = client.post('/api/v1/auth/login', json={'email': 'admin@example.com', 'password': 'changeme123'})
    assert r.status_code == 200, r.text
    token = r.json()['access_token']
    return {'Authorization': f'Bearer {token}'}
