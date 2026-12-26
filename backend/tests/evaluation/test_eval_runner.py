import io, time
from app.evaluation.runner import evaluate_retrieval


def test_evaluation_runs(client, auth_headers):
    # seed docs
    docs = [
        ('pto.txt', b'Employees receive 15 days of PTO per year. PTO requests must be approved by a manager.'),
        ('api.txt', b'Production API endpoint is https://api.acme.com/v1. Authentication uses Bearer tokens. Database is PostgreSQL 16.'),
        ('sales.csv', b'product,region,units,revenue\nWidget A,North,100,15000\nWidget B,South,150,12000\nWidget C,West,30,9000\n'),
    ]
    for name, content in docs:
        files = {'files': (name, io.BytesIO(content), 'application/octet-stream')}
        r = client.post('/api/v1/documents/upload', files=files, headers=auth_headers)
        assert r.status_code == 200
    # wait
    for _ in range(30):
        r = client.get('/api/v1/documents', headers=auth_headers)
        docsj = r.json()
        if all(d['status'] in {'indexed','failed'} for d in docsj):
            break
        time.sleep(0.2)

    r = client.post('/api/v1/evaluation/run', json={'name':'test'}, headers=auth_headers)
    assert r.status_code == 200, r.text
    data = r.json()
    assert 'retrieval' in data
    assert 'generation' in data
    assert data['generation']['total'] > 0
