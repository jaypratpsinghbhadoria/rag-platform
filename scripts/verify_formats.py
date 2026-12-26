import os, io, json, time, zipfile, tempfile, shutil
from pathlib import Path

os.environ.setdefault('DATABASE_URL','sqlite:///./data/format_verify.db')
os.environ.setdefault('EMBEDDING_PROVIDER','local_hash')
os.environ.setdefault('LLM_PROVIDER','local_extract')
os.environ.setdefault('RERANKER_PROVIDER','local_heuristic')
os.environ.setdefault('SECRET_KEY','format-verify-secret-0123456789')
os.environ.setdefault('UPLOAD_DIR','./data/format_uploads')
# Use Groq if configured in .env; fallback will handle missing key.
from pathlib import Path as _P
_env=_P('.env')
if _env.exists():
    for line in _env.read_text().splitlines():
        if line.startswith('GROQ_API_KEY=') and 'GROQ_API_KEY' not in os.environ:
            os.environ['GROQ_API_KEY']=line.split('=',1)[1]
        if line.startswith('LLM_PROVIDER=') and 'LLM_PROVIDER' not in os.environ:
            os.environ['LLM_PROVIDER']=line.split('=',1)[1]
        if line.startswith('GROQ_MODEL=') and 'GROQ_MODEL' not in os.environ:
            os.environ['GROQ_MODEL']=line.split('=',1)[1]
        if line.startswith('LLM_MODEL=') and 'LLM_MODEL' not in os.environ:
            os.environ['LLM_MODEL']=line.split('=',1)[1]

from fastapi.testclient import TestClient
from app.main import app
from app.database.session import Base, engine, SessionLocal
from app.models.models import User, Workspace
from app.core.security import get_password_hash

# fresh DB
db_path = Path('./data/format_verify.db')
if db_path.exists(): db_path.unlink()
shutil.rmtree('./data/format_uploads', ignore_errors=True)
os.makedirs('./data/format_uploads', exist_ok=True)
Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)
db=SessionLocal()
admin=User(email='admin@example.com', hashed_password=get_password_hash('changeme123'), full_name='Admin', role='admin')
db.add(admin); db.commit(); db.refresh(admin)
ws=Workspace(name='Default Workspace', owner_id=admin.id)
db.add(ws); db.commit(); db.close()

client=TestClient(app)
login=client.post('/api/v1/auth/login', json={'email':'admin@example.com','password':'changeme123'})
login.raise_for_status()
h={'Authorization': f"Bearer {login.json()['access_token']}"}

fixtures_dir = Path('./data/fixtures')
if fixtures_dir.exists(): shutil.rmtree(fixtures_dir)
fixtures_dir.mkdir(parents=True)

# create fixtures
def write(name, content, mode='wb'):
    p=fixtures_dir/name
    p.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content,str): content=content.encode('utf-8')
    p.write_bytes(content)
    return p

# TXT
write('policy.txt', 'PTO Policy\nEmployees receive 15 days of PTO per year.\nManager approval is required.')
# MD
write('readme.md', '# API Guide\nThe production endpoint is https://api.acme.com/v1.\nUse Bearer tokens.')
# RTF
write('notes.rtf', r'{\rtf1\ansi This is an RTF document. The support email is support@acme.com.}')
# HTML
write('page.html', '<html><head><title>Acme FAQ</title></head><body><nav>menu</nav><h1>FAQ</h1><p>Widgets are manufactured in Ohio.</p></body></html>')
# XML
write('data.xml', '<root><product name="Widget A"><price>25</price><stock>100</stock></product></root>')
# CSV
write('sales.csv', 'product,region,units,revenue\nWidget A,North,100,15000\nWidget B,South,150,12000\n')
# TSV
write('sales.tsv', 'product\tregion\tunits\nWidget C\tWest\t30\n')
# JSON
write('config.json', json.dumps({"service":"billing","owner":"alice","retry_limit":3}))
# JSONL
write('events.jsonl', '{"event":"login","user":"alice"}\n{"event":"purchase","user":"bob"}\n')
# DOCX
from docx import Document
p=fixtures_dir/'handbook.docx'
d=Document(); d.add_heading('Handbook',1); d.add_paragraph('Vacation policy allows 10 days per year.'); d.save(str(p))
# PPTX
from pptx import Presentation
p=fixtures_dir/'roadmap.pptx'
prs=Presentation(); slide=prs.slides.add_slide(prs.slide_layouts[1]); slide.shapes.title.text='Roadmap'; slide.placeholders[1].text='Launch in Q4 2026'; prs.save(str(p))
# XLSX
import openpyxl
p=fixtures_dir/'finance.xlsx'
wb=openpyxl.Workbook(); ws=wb.active; ws.title='Q1'; ws.append(['item','amount']); ws.append(['Revenue',50000]); ws.append(['Cost',20000]); wb.save(str(p))
# XLS (write via pandas/xlwt not installed; fallback create as csv-like but named xls not honest) - skip if not possible
# We'll create a real .xls using xlwt if available else mark unsupported in this env
xls_created=False
try:
    import xlwt
    wb=xlwt.Workbook(); ws=wb.add_sheet('Sheet1'); ws.write(0,0,'item'); ws.write(0,1,'amount'); ws.write(1,0,'Rent'); ws.write(1,1,1200); wb.save(str(fixtures_dir/'budget.xls')); xls_created=True
except Exception:
    pass
# PDF
import fitz
pdf=fixtures_dir/'policy.pdf'
doc=fitz.open(); page=doc.new_page(); page.insert_text((72,72),'Company Policy: Remote work is allowed 2 days per week.'); doc.save(str(pdf)); doc.close()
# EPUB (simple minimal epub using ebooklib)
epub_created=False
try:
    from ebooklib import epub
    book=epub.EpubBook(); book.set_identifier('id123'); book.set_title('Sample Book'); book.set_language('en')
    c1=epub.EpubHtml(title='Intro', file_name='intro.xhtml', lang='en')
    c1.content='<h1>Intro</h1><p>EPUB content says: Always backup data weekly.</p>'
    book.add_item(c1); book.toc=(epub.Link('intro.xhtml','Intro','intro'),); book.add_item(epub.EpubNcx()); book.add_item(epub.EpubNav())
    book.spine=['nav',c1]
    epub.write_epub(str(fixtures_dir/'book.epub'), book)
    epub_created=True
except Exception as e:
    print('EPUB_CREATE_ERROR', e)
# Parquet
parquet_created=False
try:
    import pandas as pd
    pd.DataFrame([{'city':'Austin','pop':100},{'city':'Boston','pop':200}]).to_parquet(fixtures_dir/'cities.parquet', index=False)
    parquet_created=True
except Exception as e:
    print('PARQUET_CREATE_ERROR', e)
# Source code / log
write('app.py', "def greet(name):\n    return f'Hello {name}'\n# TODO: add auth\n")
write('server.log', '2026-01-01 INFO Server started on port 8080\n2026-01-01 ERROR Database timeout\n')
# Image with text (for OCR) - create a simple image using PIL
img_created=False
try:
    from PIL import Image, ImageDraw
    img=Image.new('RGB',(800,200),color='white'); d=ImageDraw.Draw(img)
    d.text((20,80),'INVOICE TOTAL 12345 USD', fill='black')
    img.save(fixtures_dir/'invoice.png')
    img_created=True
except Exception as e:
    print('IMG_CREATE_ERROR', e)
# ZIP containing supported files
zip_path=fixtures_dir/'bundle.zip'
with zipfile.ZipFile(zip_path,'w') as z:
    z.write(fixtures_dir/'policy.txt','policy.txt')
    z.write(fixtures_dir/'sales.csv','sales.csv')

# map fixtures to questions
checks = [
    ('policy.txt','How many PTO days do employees get per year?','15'),
    ('readme.md','What is the production endpoint?','api.acme.com'),
    ('notes.rtf','What is the support email?','support@acme.com'),
    ('page.html','Where are widgets manufactured?','ohio'),
    ('data.xml','What is the price of Widget A?','25'),
    ('sales.csv','Which product had the highest units sold?','widget b'),
    ('sales.tsv','How many units did Widget C have?','30'),
    ('config.json','Who is the owner of the billing service?','alice'),
    ('events.jsonl','Which user made a purchase?','bob'),
    ('handbook.docx','How many vacation days are allowed per year?','10'),
    ('roadmap.pptx','When is the launch planned?','q4'),
    ('finance.xlsx','What was the revenue amount?','50000'),
    ('policy.pdf','How many days per week is remote work allowed?','2'),
    ('book.epub','How often should data be backed up?','weekly'),
    ('cities.parquet','What is the population of Boston?','200'),
    ('app.py','What does the greet function return?','hello'),
    ('server.log','What error occurred in the log?','timeout'),
    ('bundle.zip','How many PTO days do employees get per year?','15'),
    ('invoice.png','What is the invoice total?','12345'),
]
if xls_created:
    checks.append(('budget.xls','What is the rent amount?','1200'))

results=[]
for fname, question, expected in checks:
    path = fixtures_dir/fname
    if not path.exists():
        results.append({'file':fname,'status':'fixture_missing'})
        continue
    with path.open('rb') as f:
        files={'files':(fname, io.BytesIO(f.read()), 'application/octet-stream')}
        r=client.post('/api/v1/documents/upload', files=files, headers=h)
    if r.status_code != 200:
        results.append({'file':fname,'status':'upload_failed','detail':r.text[:200]})
        continue
    doc=r.json()[0]
    doc_id=doc['id']
    # wait
    status='pending'
    for _ in range(40):
        s=client.get(f'/api/v1/documents/{doc_id}/status', headers=h).json()
        status=s['status']
        if status in ('indexed','failed'): break
        time.sleep(0.2)
    row={'file':fname,'doc_status':status}
    if status!='indexed':
        row['error']=s.get('error')
        row['job']=s.get('job')
        results.append(row); continue
    # ask
    ar=client.post('/api/v1/chat/ask', json={'question':question,'use_hybrid':True,'use_reranker':True}, headers=h)
    if ar.status_code!=200:
        row['ask_status']=ar.status_code; row['ask_error']=ar.text[:200]; results.append(row); continue
    ans=ar.json()
    answer=(ans.get('answer') or '')
    row['answer_ok']=expected.lower() in answer.lower()
    row['grounded']=ans.get('grounded')
    row['citations']=len(ans.get('citations') or [])
    row['insufficient']=ans.get('insufficient_context')
    row['answer_snippet']=answer[:180]
    results.append(row)

# summary
indexed=[r for r in results if r.get('doc_status')=='indexed']
answered=[r for r in indexed if r.get('answer_ok')]
print(json.dumps({'total':len(results),'indexed':len(indexed),'answered_correctly':len(answered),'results':results}, ensure_ascii=False, indent=2))
