import io
from app.ingestion.extractors.excel_extractor import extract_excel
from app.ingestion.extractors.json_extractor import extract_json
from app.ingestion.extractors.dispatcher import extract_file


def test_xlsx_extraction(tmp_path):
    import openpyxl
    p = tmp_path / 'sales.xlsx'
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Sales'
    ws.append(['product','region','units','revenue'])
    ws.append(['Widget A','North',100,15000])
    ws.append(['Widget B','South',150,12000])
    wb.save(str(p))
    res = extract_excel(str(p), 'sales.xlsx')
    assert any('Widget A' in b.text for b in res.blocks)
    assert res.metadata['sheets'] == ['Sales']


def test_jsonl_extraction(tmp_path):
    p = tmp_path / 'data.jsonl'
    p.write_text('{"name":"Alice","role":"Engineer"}\n{"name":"Bob","role":"Designer"}\n')
    res = extract_json(str(p), 'data.jsonl')
    assert any('Alice' in b.text for b in res.blocks)


def test_dispatcher_csv(tmp_path):
    p = tmp_path / 'd.csv'
    p.write_text('a,b\n1,2\n')
    res = extract_file(str(p), 'd.csv')
    assert res.extractor == 'csv'


def test_pdf_extraction_minimal(tmp_path):
    # create a simple PDF with reportlab if available, else with PyMuPDF
    p = tmp_path / 'sample.pdf'
    try:
        import fitz
        doc = fitz.open()
        page = doc.new_page()
        page.insert_text((72, 72), "PTO Policy: Employees receive 15 days of PTO per year.")
        doc.save(str(p))
        doc.close()
    except Exception:
        from reportlab.pdfgen import canvas
        c = canvas.Canvas(str(p))
        c.drawString(72, 720, "PTO Policy: Employees receive 15 days of PTO per year.")
        c.save()
    res = extract_file(str(p), 'sample.pdf')
    assert 'PTO' in res.text or len(res.blocks) > 0
