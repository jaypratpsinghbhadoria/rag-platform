"""API-level E2E smoke test against a running backend.
Usage:
  python scripts/e2e_smoke.py --base-url http://localhost:8000/api/v1
"""
import argparse, json, time, io, requests

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base-url', default='http://localhost:8000/api/v1')
    ap.add_argument('--email', default='admin@example.com')
    ap.add_argument('--password', default='changeme123')
    args = ap.parse_args()
    b = args.base_url.rstrip('/')

    r = requests.post(f'{b}/auth/login', json={'email': args.email, 'password': args.password})
    r.raise_for_status()
    token = r.json()['access_token']
    h = {'Authorization': f'Bearer {token}'}

    content = b"PTO Policy\nEmployees receive 15 days of PTO per year. PTO requests must be approved by a manager."
    files = {'files': ('pto.txt', io.BytesIO(content), 'text/plain')}
    r = requests.post(f'{b}/documents/upload', files=files, headers=h)
    r.raise_for_status()
    doc_id = r.json()[0]['id']
    for _ in range(30):
        s = requests.get(f'{b}/documents/{doc_id}/status', headers=h).json()
        if s['status'] in {'indexed','failed'}: break
        time.sleep(1)
    print('doc status:', s)

    q = requests.post(f'{b}/chat/ask', json={'question':'How many PTO days do employees get per year?'}, headers=h)
    q.raise_for_status()
    out = q.json()
    print('answer:', out['answer'])
    print('citations:', len(out.get('citations',[])))
    print('grounded:', out.get('grounded'))

if __name__ == '__main__':
    main()
