
from __future__ import annotations
import re
from typing import List, Dict, Any

STOP = set('a an the is are was were be been being do does did have has had to of in for on with at by from as into about than it its this that these those i you he she they we me him her them us my your his their our what which who when where why how and or but if then so not no yes can could should would may might will'.split())


def rewrite_query(query: str, conversation: List[Dict[str, str]] | None = None) -> str:
    """Simple conversational rewrite: resolve pronouns/follow-ups using last user/assistant context."""
    q = (query or '').strip()
    if not conversation:
        return q
    # if query is short or contains pronouns, append context keywords
    pronouns = {'it','its','they','them','their','this','that','those','he','she','his','her','him','previous','above','same'}
    q_tokens = set(re.findall(r"[A-Za-z0-9_]+", q.lower()))
    needs_context = len(q_tokens) <= 8 or bool(q_tokens & pronouns)
    if not needs_context:
        return q
    # get last user question
    last_user = ''
    for m in reversed(conversation):
        if m.get('role') == 'user' and m.get('content','').strip().lower() != q.lower():
            last_user = m['content']
            break
    if not last_user:
        return q
    # merge
    return f"{q} (context: {last_user[:300]})"


def expand_query(query: str) -> List[str]:
    q = (query or '').strip()
    if not q:
        return []
    terms = [t for t in re.findall(r"[A-Za-z0-9_]+", q.lower()) if t not in STOP and len(t) > 2]
    expanded = [q]
    if terms:
        expanded.append(' '.join(terms[:12]))
    # add a question form
    if not q.endswith('?'):
        expanded.append(q + '?')
    # unique
    out = []
    seen = set()
    for x in expanded:
        k = x.lower().strip()
        if k and k not in seen:
            seen.add(k); out.append(x)
    return out[:4]


def decompose_query(query: str) -> List[str]:
    q = (query or '').strip()
    if not q:
        return []
    # split on conjunctions for complex questions
    parts = re.split(r'\b(?:and|also|as well as|then|plus|,|;)\b', q, flags=re.IGNORECASE)
    parts = [p.strip(' ?.') for p in parts if len(p.strip()) > 10]
    if len(parts) <= 1:
        return [q]
    # keep original + parts
    out = [q]
    for p in parts[:3]:
        if p.lower() != q.lower():
            out.append(p)
    return out[:4]
