import io, time


def test_health(client):
    r = client.get('/api/v1/health')
    assert r.status_code == 200
    assert r.json()['status'] in {'ok','degraded'}


def test_auth_and_me(client):
    r = client.post('/api/v1/auth/login', json={'email':'admin@example.com','password':'changeme123'})
    assert r.status_code == 200
    token = r.json()['access_token']
    r2 = client.get('/api/v1/auth/me', headers={'Authorization': f'Bearer {token}'})
    assert r2.status_code == 200
    assert r2.json()['email'] == 'admin@example.com'


def test_upload_and_ask(client, auth_headers):
    # upload a document
    content = b"PTO Policy\nEmployees receive 15 days of paid time off per year. PTO requests must be approved by a manager. Unused PTO may carry over up to 5 days."
    files = {'files': ('pto.txt', io.BytesIO(content), 'text/plain')}
    r = client.post('/api/v1/documents/upload', files=files, headers=auth_headers)
    assert r.status_code == 200, r.text
    doc = r.json()[0]
    doc_id = doc['id']

    # wait for processing (background task in TestClient runs synchronously? depends)
    for _ in range(20):
        s = client.get(f'/api/v1/documents/{doc_id}/status', headers=auth_headers)
        assert s.status_code == 200
        if s.json()['status'] in {'indexed','failed'}:
            break
        time.sleep(0.2)
    assert s.json()['status'] == 'indexed', s.json()

    # ask question
    r2 = client.post('/api/v1/chat/ask', json={'question': 'How many PTO days do employees get per year?', 'use_hybrid': True, 'use_reranker': True}, headers=auth_headers)
    assert r2.status_code == 200, r2.text
    data = r2.json()
    assert '15' in data['answer'] or 'fifteen' in data['answer'].lower() or len(data['citations']) > 0
    assert isinstance(data['citations'], list)
    assert data['trace_id']


def test_unauthorized_access(client):
    r = client.get('/api/v1/documents')
    assert r.status_code in {401, 403}


def test_url_ingestion_validation(client, auth_headers):
    r = client.post('/api/v1/documents/ingest-url', json={'url': 'http://127.0.0.1/private'}, headers=auth_headers)
    assert r.status_code == 400
