import os, time, json, io, tempfile
os.environ['DATABASE_URL']='sqlite:///./data/bench.db'
os.environ['EMBEDDING_PROVIDER']='local_hash'
os.environ['LLM_PROVIDER']='local_extract'
os.environ['RERANKER_PROVIDER']='local_heuristic'
os.environ['SECRET_KEY']='bench-secret-0123456789'
os.environ['UPLOAD_DIR']='./data/bench_uploads'
from fastapi.testclient import TestClient
from app.main import app
from app.database.session import Base, engine, SessionLocal
from app.models.models import User, Workspace
from app.core.security import get_password_hash

if os.path.exists('./data/bench.db'): os.remove('./data/bench.db')
Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)
db=SessionLocal()
admin=User(email='admin@example.com', hashed_password=get_password_hash('changeme123'), full_name='Admin', role='admin')
db.add(admin); db.commit(); db.refresh(admin)
ws=Workspace(name='Default Workspace', owner_id=admin.id)
db.add(ws); db.commit(); db.close()
client=TestClient(app)
r=client.post('/api/v1/auth/login', json={'email':'admin@example.com','password':'changeme123'})
h={'Authorization': f"Bearer {r.json()['access_token']}"}

docs = {
 'policy.txt': b'Employees receive 15 days of PTO per year. PTO requests must be approved by a manager.',
 'api.md': b'# API\nProduction endpoint is https://api.acme.com/v1. Authentication uses Bearer tokens. Database is PostgreSQL 16.',
 'sales.csv': b'product,region,units,revenue\nWidget A,North,100,15000\nWidget B,South,150,12000\nWidget C,West,30,9000\n',
}
# upload
t0=time.time()
ids=[]
for name,content in docs.items():
    files={'files':(name, io.BytesIO(content), 'application/octet-stream')}
    r=client.post('/api/v1/documents/upload', files=files, headers=h)
    r.raise_for_status()
    ids.append(r.json()[0]['id'])
# wait
for _ in range(30):
    r=client.get('/api/v1/documents', headers=h).json()
    if all(d['status'] in ('indexed','failed') for d in r): break
    time.sleep(0.1)
ingest_s=time.time()-t0

# queries
queries=['How many PTO days do employees get per year?','What is the production API endpoint?','Which product had the highest units sold?']
latencies=[]
for q in queries:
    t1=time.time()
    rr=client.post('/api/v1/chat/ask', json={'question':q,'use_hybrid':True,'use_reranker':True}, headers=h)
    rr.raise_for_status()
    latencies.append((time.time()-t1)*1000)

print(json.dumps({
 'docs_indexed': len([d for d in r if d['status']=='indexed']),
 'ingest_seconds_total': round(ingest_s,3),
 'avg_query_latency_ms': round(sum(latencies)/len(latencies),2),
 'query_latencies_ms': [round(x,2) for x in latencies],
}, indent=2))
