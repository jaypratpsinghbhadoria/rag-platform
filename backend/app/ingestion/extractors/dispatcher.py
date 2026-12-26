
from __future__ import annotations
import os
from typing import List
from .base import ExtractionResult, ExtractedBlock
from .text_extractor import extract_text_file
from .pdf_extractor import extract_pdf
from .docx_extractor import extract_docx
from .csv_extractor import extract_csv
from .excel_extractor import extract_excel
from .pptx_extractor import extract_pptx
from .html_extractor import extract_html_file
from .json_extractor import extract_json
from .image_extractor import extract_image

TEXT_EXTS = {'.txt', '.md', '.markdown', '.rtf', '.log', '.py', '.js', '.ts', '.tsx', '.java', '.go', '.rs', '.c', '.cpp', '.h', '.yaml', '.yml', '.toml', '.ini', '.cfg', '.sh'}
IMAGE_EXTS = {'.png', '.jpg', '.jpeg', '.tiff', '.bmp', '.webp'}


def extract_file(path: str, filename: str, ocr_enabled: bool = True) -> ExtractionResult:
    ext = os.path.splitext(filename)[1].lower()
    if ext == '.pdf':
        return extract_pdf(path, filename, ocr_enabled=ocr_enabled)
    if ext in {'.docx'}:
        return extract_docx(path, filename)
    if ext in {'.doc'}:
        # best-effort: try python-docx may fail; fallback to text
        try:
            return extract_docx(path, filename)
        except Exception:
            return extract_text_file(path, filename)
    if ext in TEXT_EXTS:
        return extract_text_file(path, filename)
    if ext in {'.csv'}:
        return extract_csv(path, filename, sep=',')
    if ext in {'.tsv'}:
        return extract_csv(path, filename, sep='\t')
    if ext in {'.xlsx', '.xls'}:
        return extract_excel(path, filename)
    if ext in {'.pptx', '.ppt'}:
        return extract_pptx(path, filename)
    if ext in {'.html', '.htm'}:
        return extract_html_file(path, filename)
    if ext in {'.json', '.jsonl'}:
        return extract_json(path, filename)
    if ext in {'.xml'}:
        # simple xml-to-text
        from bs4 import BeautifulSoup
        content = open(path, 'r', errors='ignore').read()
        try:
            soup = BeautifulSoup(content, 'xml')
        except Exception:
            soup = BeautifulSoup(content, 'html.parser')
        text = soup.get_text('\n', strip=True)
        # preserve some structure
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        if lines:
            structured = []
            for el in soup.find_all():
                attrs = ' '.join(f'{k}={v}' for k,v in (el.attrs or {}).items() if isinstance(v, str))
                direct = ''.join([t for t in el.find_all(string=True, recursive=False)]).strip()
                name = el.name or 'node'
                # include leaf nodes and nodes with attrs
                if direct:
                    # include parent context
                    parent = el.parent
                    pctx = ''
                    if parent and getattr(parent,'name',None) and parent.name not in ['[document]','root','xml']:
                        pattrs = ' '.join(f'{k}={v}' for k,v in (parent.attrs or {}).items() if isinstance(v,str))
                        pctx = f"{parent.name}{(' '+pattrs) if pattrs else ''} > "
                    structured.append(f"{pctx}{name}{(' '+attrs) if attrs else ''}: {direct}")
                elif attrs:
                    structured.append(f"{name} {attrs}")
            if structured:
                text = 'XML content from ' + filename + '\n' + '\n'.join(structured)
            else:
                text = 'XML content from ' + filename + '\n' + '\n'.join(lines)
        return ExtractionResult(blocks=[ExtractedBlock(text=text, section=filename, source_type='xml')] if text.strip() else [], metadata={'format':'xml'}, extractor='xml')
    if ext in {'.parquet'}:
        try:
            import pandas as pd
            df = pd.read_parquet(path).fillna('')
            # reuse csv-like rendering
            tmp = path + '.csv'
            df.to_csv(tmp, index=False)
            res = extract_csv(tmp, filename)
            os.remove(tmp)
            res.metadata['format'] = 'parquet'
            return res
        except Exception as e:
            return ExtractionResult(blocks=[], metadata={'format':'parquet'}, warnings=[f'Parquet extraction failed: {e}'], extractor='parquet')
    if ext in {'.epub'}:
        try:
            from ebooklib import epub
            from bs4 import BeautifulSoup
            book = epub.read_epub(path)
            blocks = []
            for item in book.get_items():
                if item.get_type() == 9: # DOCUMENT
                    soup = BeautifulSoup(item.get_content(), 'html.parser')
                    text = soup.get_text('\n', strip=True)
                    if text.strip():
                        blocks.append(ExtractedBlock(text=text, section=item.get_name(), source_type='epub'))
            return ExtractionResult(blocks=blocks, metadata={'format':'epub'}, extractor='epub')
        except Exception as e:
            return ExtractionResult(blocks=[], metadata={'format':'epub'}, warnings=[f'EPUB extraction failed: {e}'], extractor='epub')
    if ext in IMAGE_EXTS:
        if not ocr_enabled:
            return ExtractionResult(blocks=[], metadata={'format':'image'}, warnings=['OCR disabled for image'], extractor='ocr')
        return extract_image(path, filename)
    if ext == '.zip':
        # handled at service layer
        return ExtractionResult(blocks=[], metadata={'format':'zip'}, warnings=['ZIP should be expanded before extraction'], extractor='zip')

    # fallback: try as text
    try:
        return extract_text_file(path, filename)
    except Exception as e:
        return ExtractionResult(blocks=[], metadata={'format': ext.lstrip('.')}, warnings=[f'Unsupported or unreadable format {ext}: {e}'], extractor='unknown')
