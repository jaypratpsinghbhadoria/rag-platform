
from __future__ import annotations
from typing import List, Dict, Any, Tuple
import re

def _estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)


def dedupe_candidates(candidates: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen = set()
    out = []
    for c in candidates:
        key = c.get('chunk_id') or (c.get('document_id'), c.get('chunk_index'), (c.get('text') or '')[:120])
        if key in seen:
            continue
        seen.add(key)
        out.append(c)
    return out


def build_context(candidates: List[Dict[str, Any]], token_budget: int = 3000, max_chunks: int = 8) -> Tuple[str, List[Dict[str, Any]]]:
    candidates = dedupe_candidates(candidates)
    selected = []
    total = 0
    seen_text = set()
    for c in candidates:
        text = (c.get('text') or '').strip()
        if not text:
            continue
        norm = re.sub(r'\s+', ' ', text.lower())[:300]
        if norm in seen_text:
            continue
        t = _estimate_tokens(text)
        # allow one chunk even if slightly over
        if selected and total + t > token_budget:
            continue
        block = dict(c)
        block['context_tokens'] = t
        selected.append(block)
        seen_text.add(norm)
        total += t
        if len(selected) >= max_chunks:
            break
    # assemble context with source labels
    parts = []
    for i, c in enumerate(selected, start=1):
        label = f"[S{i}] {c.get('filename','document')}"
        if c.get('page_number'):
            label += f" p.{c['page_number']}"
        if c.get('section'):
            label += f" | {c['section']}"
        if c.get('source_uri'):
            label += f" | {c['source_uri']}"
        parts.append(f"{label}\n{c.get('text','')}")
        c['source_id'] = f"S{i}"
    return '\n\n---\n\n'.join(parts), selected
