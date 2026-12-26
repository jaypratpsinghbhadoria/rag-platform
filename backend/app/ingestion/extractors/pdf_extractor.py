
from __future__ import annotations
from .base import ExtractionResult, ExtractedBlock
from typing import List
import os

def extract_pdf(path: str, filename: str, ocr_enabled: bool = True) -> ExtractionResult:
    blocks: List[ExtractedBlock] = []
    warnings: List[str] = []
    meta = {'format': 'pdf'}
    used = []
    # Try PyMuPDF first
    try:
        import fitz
        doc = fitz.open(path)
        meta['page_count'] = len(doc)
        for i, page in enumerate(doc, start=1):
            text = page.get_text('text') or ''
            if text.strip():
                blocks.append(ExtractedBlock(text=text.strip(), page_number=i, section=f'Page {i}', source_type='pdf', meta={'extractor': 'pymupdf'}))
                used.append('pymupdf')
            else:
                # try table extraction via pdfplumber fallback later; mark for OCR
                if ocr_enabled:
                    try:
                        from app.ingestion.ocr.ocr_engine import ocr_pixmap
                        pix = page.get_pixmap(dpi=200)
                        ocr_text = ocr_pixmap(pix.tobytes('png'))
                        if ocr_text.strip():
                            blocks.append(ExtractedBlock(text=ocr_text.strip(), page_number=i, section=f'Page {i} (OCR)', source_type='pdf', meta={'extractor': 'ocr'}))
                            used.append('ocr')
                    except Exception as e:
                        warnings.append(f'OCR failed on page {i}: {e}')
            # extract tables with pdfplumber per page? handled below
        doc.close()
    except Exception as e:
        warnings.append(f'PyMuPDF extraction failed: {e}')

    # Table extraction with pdfplumber
    try:
        import pdfplumber
        with pdfplumber.open(path) as pdf:
            meta['page_count'] = len(pdf.pages)
            for i, page in enumerate(pdf.pages, start=1):
                try:
                    tables = page.extract_tables() or []
                except Exception:
                    tables = []
                for t_idx, table in enumerate(tables):
                    if not table:
                        continue
                    rows = []
                    for row in table:
                        rows.append([('' if c is None else str(c)).strip() for c in row])
                    # render as markdown-ish table
                    if rows:
                        header = rows[0]
                        lines = [' | '.join(header)]
                        lines.append(' | '.join(['---'] * len(header)))
                        for r in rows[1:]:
                            lines.append(' | '.join(r))
                        table_text = '\n'.join(lines)
                        if table_text.strip():
                            blocks.append(ExtractedBlock(text=table_text, page_number=i, section=f'Page {i} Table {t_idx+1}', source_type='pdf_table', meta={'extractor': 'pdfplumber', 'table_index': t_idx}))
                            used.append('pdfplumber')
    except Exception as e:
        warnings.append(f'pdfplumber table extraction failed: {e}')

    # If nothing extracted, try pypdf
    if not blocks:
        try:
            from pypdf import PdfReader
            reader = PdfReader(path)
            meta['page_count'] = len(reader.pages)
            for i, page in enumerate(reader.pages, start=1):
                text = page.extract_text() or ''
                if text.strip():
                    blocks.append(ExtractedBlock(text=text.strip(), page_number=i, section=f'Page {i}', source_type='pdf', meta={'extractor': 'pypdf'}))
                    used.append('pypdf')
        except Exception as e:
            warnings.append(f'pypdf extraction failed: {e}')

    if not blocks:
        warnings.append('No text extracted from PDF. It may be scanned without OCR available.')
    meta['extractors_used'] = sorted(list(set(used)))
    return ExtractionResult(blocks=blocks, metadata=meta, warnings=warnings, extractor='pdf')
