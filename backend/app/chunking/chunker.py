
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
import re
import hashlib
from app.ingestion.preprocessors.text_cleaner import normalize_text

@dataclass
class Chunk:
    text: str
    chunk_index: int
    meta: Dict[str, Any] = field(default_factory=dict)
    token_count: int = 0
    text_hash: str = ''

def _estimate_tokens(text: str) -> int:
    # rough but stable estimate
    return max(1, len(text) // 4)

def _hash(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def fixed_chunk(text: str, chunk_size: int = 800, overlap: int = 120) -> List[str]:
    text = normalize_text(text)
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        end = min(len(text), start + chunk_size)
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end == len(text):
            break
        start = max(0, end - overlap)
    return chunks


def recursive_chunk(text: str, chunk_size: int = 800, overlap: int = 120) -> List[str]:
    text = normalize_text(text)
    if not text:
        return []
    separators = ['\n\n', '\n', '. ', ' ', '']

    def split(t: str, seps: List[str]) -> List[str]:
        if len(t) <= chunk_size:
            return [t] if t.strip() else []
        if not seps:
            return fixed_chunk(t, chunk_size, overlap)
        sep = seps[0]
        rest = seps[1:]
        if sep == '':
            return fixed_chunk(t, chunk_size, overlap)
        parts = t.split(sep)
        out = []
        buf = ''
        for part in parts:
            candidate = (buf + sep + part) if buf else part
            if len(candidate) <= chunk_size:
                buf = candidate
            else:
                if buf:
                    out.append(buf)
                if len(part) > chunk_size:
                    out.extend(split(part, rest))
                    buf = ''
                else:
                    buf = part
        if buf:
            out.append(buf)
        return out

    raw = split(text, separators)
    # apply overlap
    result = []
    for i, c in enumerate(raw):
        c = c.strip()
        if not c:
            continue
        if overlap > 0 and result:
            prev = result[-1]
            tail = prev[-overlap:]
            if tail and not c.startswith(tail):
                c = (tail + ' ' + c).strip()
                if len(c) > chunk_size + overlap:
                    c = c[-(chunk_size + overlap):].strip()
        result.append(c)
    return [r for r in result if r.strip()]


def sentence_chunk(text: str, chunk_size: int = 800, overlap: int = 120) -> List[str]:
    text = normalize_text(text)
    if not text:
        return []
    # simple sentence split
    sents = re.split(r'(?<=[.!?])\s+(?=[A-Z0-9])', text)
    chunks = []
    buf = ''
    for s in sents:
        s = s.strip()
        if not s:
            continue
        cand = (buf + ' ' + s).strip() if buf else s
        if len(cand) <= chunk_size:
            buf = cand
        else:
            if buf:
                chunks.append(buf)
            if len(s) > chunk_size:
                chunks.extend(fixed_chunk(s, chunk_size, overlap))
                buf = ''
            else:
                buf = s
    if buf:
        chunks.append(buf)
    return chunks


def token_chunk(text: str, chunk_size_tokens: int = 200, overlap_tokens: int = 30) -> List[str]:
    text = normalize_text(text)
    if not text:
        return []
    words = text.split()
    # approx 0.75 words per token
    words_per_chunk = max(50, int(chunk_size_tokens * 0.75))
    overlap_words = max(0, int(overlap_tokens * 0.75))
    chunks = []
    i = 0
    while i < len(words):
        part = words[i:i+words_per_chunk]
        if not part: break
        chunks.append(' '.join(part))
        if i + words_per_chunk >= len(words):
            break
        i = i + words_per_chunk - overlap_words
    return chunks


def structure_aware_chunk(text: str, chunk_size: int = 800, overlap: int = 120, section: str = '') -> List[str]:
    # split on headings / double newlines but keep sections together
    text = normalize_text(text)
    if not text:
        return []
    parts = re.split(r'\n(?=#{1,6}\s)|\n\n(?=[A-Z][^\n]{0,80}\n)', text)
    out = []
    for p in parts:
        p = p.strip()
        if not p:
            continue
        if len(p) <= chunk_size:
            out.append(p)
        else:
            out.extend(recursive_chunk(p, chunk_size, overlap))
    return out or recursive_chunk(text, chunk_size, overlap)


def semantic_chunk(text: str, chunk_size: int = 800, overlap: int = 120) -> List[str]:
    # Lightweight semantic chunking: split into sentences, merge while "similar" by lexical overlap.
    text = normalize_text(text)
    if not text:
        return []
    sents = re.split(r'(?<=[.!?])\s+(?=[A-Z0-9])', text)
    if len(sents) <= 1:
        return recursive_chunk(text, chunk_size, overlap)

    def sim(a: str, b: str) -> float:
        sa = set(re.findall(r'\w+', a.lower()))
        sb = set(re.findall(r'\w+', b.lower()))
        if not sa or not sb: return 0.0
        return len(sa & sb) / len(sa | sb)

    chunks = []
    buf = sents[0].strip()
    for s in sents[1:]:
        s = s.strip()
        if not s: continue
        if len(buf) + 1 + len(s) <= chunk_size and sim(buf[-200:], s[:200]) >= 0.05:
            buf = (buf + ' ' + s).strip()
        else:
            if buf:
                chunks.append(buf)
            buf = s
    if buf:
        chunks.append(buf)
    # enforce max size
    final = []
    for c in chunks:
        if len(c) > chunk_size:
            final.extend(recursive_chunk(c, chunk_size, overlap))
        else:
            final.append(c)
    return final


def parent_child_chunk(text: str, chunk_size: int = 800, overlap: int = 120) -> List[Dict[str, Any]]:
    # returns child chunks with parent_text in meta
    parents = recursive_chunk(text, chunk_size * 3, overlap)
    out = []
    for p_idx, parent in enumerate(parents):
        children = recursive_chunk(parent, chunk_size, overlap)
        if not children:
            children = [parent]
        for child in children:
            out.append({'text': child, 'meta': {'parent_index': p_idx, 'parent_text': parent[:4000]}})
    return out


def build_chunks(text: str, strategy: str = 'recursive', chunk_size: int = 800, overlap: int = 120,
                 min_size: int = 40, max_size: int = 4000, section: str = '') -> List[Chunk]:
    text = normalize_text(text)
    if not text:
        return []
    metas = None
    if strategy == 'fixed':
        parts = fixed_chunk(text, chunk_size, overlap)
    elif strategy == 'sentence':
        parts = sentence_chunk(text, chunk_size, overlap)
    elif strategy == 'token':
        parts = token_chunk(text, max(50, chunk_size // 4), max(0, overlap // 4))
    elif strategy == 'semantic':
        parts = semantic_chunk(text, chunk_size, overlap)
    elif strategy == 'structure' or strategy == 'structure_aware':
        parts = structure_aware_chunk(text, chunk_size, overlap, section=section)
    elif strategy == 'parent_child':
        pc = parent_child_chunk(text, chunk_size, overlap)
        parts = [x['text'] for x in pc]
        metas = [x['meta'] for x in pc]
    else:
        parts = recursive_chunk(text, chunk_size, overlap)

    chunks = []
    seen = set()
    for p in parts:
        p = normalize_text(p)
        if not p:
            continue
        if len(p) < min_size:
            # merge into previous if possible
            if chunks and len(chunks[-1].text) + len(p) + 1 <= max_size:
                chunks[-1].text = (chunks[-1].text + '\n' + p).strip()
                chunks[-1].token_count = _estimate_tokens(chunks[-1].text)
                chunks[-1].text_hash = _hash(chunks[-1].text)
            continue
        if len(p) > max_size:
            sub = recursive_chunk(p, chunk_size, overlap)
            for s in sub:
                s = s.strip()
                if len(s) < min_size: continue
                h = _hash(s)
                if h in seen: continue
                seen.add(h)
                chunks.append(Chunk(text=s, chunk_index=len(chunks), token_count=_estimate_tokens(s), text_hash=h))
            continue
        h = _hash(p)
        if h in seen:
            continue
        seen.add(h)
        meta = {}
        if metas and len(metas) > len(chunks):
            # best effort
            pass
        chunks.append(Chunk(text=p, chunk_index=len(chunks), token_count=_estimate_tokens(p), text_hash=h))
    # attach parent meta for parent_child
    if strategy == 'parent_child':
        pc = parent_child_chunk(text, chunk_size, overlap)
        # rebuild with meta
        chunks = []
        seen = set()
        for item in pc:
            p = normalize_text(item['text'])
            if len(p) < min_size or len(p) > max_size:
                if len(p) > max_size:
                    for s in recursive_chunk(p, chunk_size, overlap):
                        h=_hash(s); 
                        if h in seen or len(s)<min_size: continue
                        seen.add(h); chunks.append(Chunk(text=s, chunk_index=len(chunks), meta=dict(item['meta']), token_count=_estimate_tokens(s), text_hash=h))
                continue
            h = _hash(p)
            if h in seen: continue
            seen.add(h)
            chunks.append(Chunk(text=p, chunk_index=len(chunks), meta=dict(item['meta']), token_count=_estimate_tokens(p), text_hash=h))
    # reindex
    for i, c in enumerate(chunks):
        c.chunk_index = i
    return chunks
