
from __future__ import annotations
from .base import ExtractionResult, ExtractedBlock

def extract_pptx(path: str, filename: str) -> ExtractionResult:
    from pptx import Presentation
    prs = Presentation(path)
    blocks = []
    for i, slide in enumerate(prs.slides, start=1):
        title = ''
        parts = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    txt = ''.join(run.text for run in para.runs).strip()
                    if not txt:
                        continue
                    if shape == slide.shapes.title:
                        title = txt
                    else:
                        parts.append(txt)
            if shape.has_table:
                table = shape.table
                rows = []
                for row in table.rows:
                    rows.append([cell.text.strip() for cell in row.cells])
                if rows:
                    header = rows[0]
                    lines = [' | '.join(header), ' | '.join(['---']*len(header))]
                    for r in rows[1:]:
                        lines.append(' | '.join(r))
                    parts.append('\n'.join(lines))
        slide_text = (f"Title: {title}\n" if title else '') + '\n'.join(parts)
        if slide_text.strip():
            blocks.append(ExtractedBlock(text=slide_text.strip(), page_number=i, section=f'Slide {i}: {title}' if title else f'Slide {i}', source_type='pptx', meta={'slide_number': i, 'title': title}))
    return ExtractionResult(blocks=blocks, metadata={'format': 'pptx', 'slides': len(prs.slides)}, extractor='pptx')
