
from __future__ import annotations
import io

def ocr_image_file(path: str) -> str:
    try:
        import pytesseract
        from PIL import Image
        img = Image.open(path)
        return pytesseract.image_to_string(img) or ''
    except Exception as e:
        return f""  # OCR unavailable


def ocr_pixmap(png_bytes: bytes) -> str:
    try:
        import pytesseract
        from PIL import Image
        img = Image.open(io.BytesIO(png_bytes))
        return pytesseract.image_to_string(img) or ''
    except Exception:
        return ''
