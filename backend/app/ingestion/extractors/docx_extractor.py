
from __future__ import annotations
from .base import ExtractionResult, ExtractedBlock

def extract_docx(path: str, filename: str) -> ExtractionResult:
    from docx import Document
    doc = Document(path)
    blocks = []
    # paragraphs
    current_section = ''
    paras = []
    for p in doc.paragraphs:
        style = (p.style.name or '').lower() if p.style else ''
        text = p.text.strip()
        if not text:
            continue
        if 'heading' in style:
            if paras:
                blocks.append(ExtractedBlock(text='\n'.join(paras), section=current_section or filename, source_type='docx'))
                paras = []
            current_section = text
            blocks.append(ExtractedBlock(text=text, section=current_section, source_type='docx_heading', meta={'style': p.style.name if p.style else ''}))
        else:
            paras.append(text)
    if paras:
        blocks.append(ExtractedBlock(text='\n'.join(paras), section=current_section or filename, source_type='docx'))

    # tables
    for t_idx, table in enumerate(doc.tables):
        rows = []
        for row in table.rows:
            rows.append([cell.text.strip() for cell in row.cells])
        if rows:
            header = rows[0]
            lines = [' | '.join(header), ' | '.join(['---'] * len(header))]
            for r in rows[1:]:
                lines.append(' | '.join(r))
            blocks.append(ExtractedBlock(text='\n'.join(lines), section=f'Table {t_idx+1}', source_type='docx_table', meta={'table_index': t_idx}))

    return ExtractionResult(blocks=blocks, metadata={'format': 'docx', 'paragraphs': len(doc.paragraphs), 'tables': len(doc.tables)}, extractor='docx')
