import os
from app.ingestion.extractors.text_extractor import extract_text_file
from app.ingestion.extractors.csv_extractor import extract_csv
from app.ingestion.extractors.json_extractor import extract_json
from app.ingestion.extractors.html_extractor import extract_html_content


def test_text_extraction(tmp_path):
    p = tmp_path / 'sample.txt'
    p.write_text('Hello world. This is a test document.')
    res = extract_text_file(str(p), 'sample.txt')
    assert 'Hello world' in res.text


def test_csv_extraction(tmp_path):
    p = tmp_path / 'data.csv'
    p.write_text('name,age\nAlice,30\nBob,25\n')
    res = extract_csv(str(p), 'data.csv')
    assert any('Alice' in b.text for b in res.blocks)
    assert res.metadata['row_count'] == 2


def test_json_extraction(tmp_path):
    p = tmp_path / 'data.json'
    p.write_text('[{"name":"Alice","role":"Engineer"},{"name":"Bob","role":"Designer"}]')
    res = extract_json(str(p), 'data.json')
    assert any('Alice' in b.text for b in res.blocks)


def test_html_extraction():
    html = '<html><head><title>Test</title></head><body><nav>Nav</nav><main><h1>Hello</h1><p>This is content.</p><script>bad()</script></main></body></html>'
    res = extract_html_content(html, source_uri='http://example.com')
    assert any('This is content' in b.text for b in res.blocks)
    assert all('bad()' not in b.text for b in res.blocks)


def test_docx_extraction(tmp_path):
    from docx import Document
    p = tmp_path / 'sample.docx'
    doc = Document()
    doc.add_heading('Policy', 1)
    doc.add_paragraph('Employees get 15 days of PTO.')
    doc.save(str(p))
    from app.ingestion.extractors.docx_extractor import extract_docx
    res = extract_docx(str(p), 'sample.docx')
    assert 'PTO' in res.text


def test_pptx_extraction(tmp_path):
    from pptx import Presentation
    p = tmp_path / 'sample.pptx'
    prs = Presentation()
    slide_layout = prs.slide_layouts[1]
    slide = prs.slides.add_slide(slide_layout)
    slide.shapes.title.text = 'Roadmap'
    slide.placeholders[1].text = 'Launch in Q4'
    prs.save(str(p))
    from app.ingestion.extractors.pptx_extractor import extract_pptx
    res = extract_pptx(str(p), 'sample.pptx')
    assert 'Roadmap' in res.text
