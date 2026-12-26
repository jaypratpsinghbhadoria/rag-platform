
from __future__ import annotations
import re
import hashlib
from typing import List, Dict, Any

def normalize_text(text: str) -> str:
    if not text:
        return ''
    text = text.replace('\x00', ' ')
    text = re.sub(r'\r\n?', '\n', text)
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    # dehyphenate line breaks
    text = re.sub(r'(\w)-\n(\w)', r'\1\2', text)
    return text.strip()


def content_hash(text: str) -> str:
    return hashlib.sha256(normalize_text(text).encode('utf-8')).hexdigest()


def detect_language(text: str) -> str:
    try:
        from langdetect import detect
        sample = text[:4000]
        if len(sample.strip()) < 20:
            return 'unknown'
        return detect(sample)
    except Exception:
        return 'unknown'


def quality_checks(text: str) -> Dict[str, Any]:
    t = normalize_text(text)
    words = [w for w in re.split(r'\s+', t) if w]
    return {
        'char_count': len(t),
        'word_count': len(words),
        'is_empty': len(words) == 0,
        'is_very_short': len(words) < 5,
        'alpha_ratio': (sum(c.isalpha() for c in t) / max(1, len(t))),
    }
