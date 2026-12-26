
from __future__ import annotations
from .base import ExtractionResult, ExtractedBlock
import chardet, os

def extract_text_file(path: str, filename: str) -> ExtractionResult:
    raw = open(path, 'rb').read()
    enc = chardet.detect(raw).get('encoding') or 'utf-8'
    try:
        text = raw.decode(enc, errors='replace')
    except Exception:
        text = raw.decode('utf-8', errors='replace')
    ext = os.path.splitext(filename)[1].lower()
    # basic markdown/html stripping is handled elsewhere; keep raw for md/txt
    if ext == '.rtf':
        try:
            from striprtf.striprtf import rtf_to_text
            text = rtf_to_text(text)
        except Exception:
            pass
    blocks = [ExtractedBlock(text=text.strip(), page_number=1, section=filename, source_type=ext.lstrip('.'), meta={'encoding': enc})] if text.strip() else []
    return ExtractionResult(blocks=blocks, metadata={'encoding': enc, 'format': ext.lstrip('.')}, extractor='text')
