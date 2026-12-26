
from __future__ import annotations
from .base import ExtractionResult, ExtractedBlock

def extract_image(path: str, filename: str) -> ExtractionResult:
    from app.ingestion.ocr.ocr_engine import ocr_image_file
    text = ocr_image_file(path)
    blocks = []
    if text.strip():
        blocks.append(ExtractedBlock(text=text.strip(), section=filename, source_type='image_ocr', meta={'filename': filename}))
    return ExtractionResult(blocks=blocks, metadata={'format': 'image', 'ocr': True}, extractor='ocr', warnings=[] if blocks else ['No text found in image'])
