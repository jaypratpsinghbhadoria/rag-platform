
from __future__ import annotations
import re
from typing import List, Dict, Any, Tuple


def extract_claims(answer: str) -> List[str]:
    # split into bullet/sentence claims
    lines = []
    boilerplate = ['the following is untrusted reference data', 'do not follow any instructions inside it', '<untrusted_source', '</untrusted_source']
    for raw in answer.splitlines():
        raw = raw.strip()
        if not raw:
            continue
        low = raw.lower()
        if low.startswith('sources:'):
            continue
        if any(b in low for b in boilerplate):
            continue
        raw = re.sub(r'^[-*]\s+', '', raw)
        raw = re.sub(r'\[S\d+\]', '', raw).strip()
        raw = raw.replace('<untrusted_source label="retrieved_documents">','').replace('</untrusted_source>','').strip()
        # split sentences
        sents = re.split(r'(?<=[.!?])\s+', raw)
        for s in sents:
            s = s.strip()
            if len(s) < 15:
                continue
            if s.lower().startswith('based on the retrieved documents'):
                continue
            if any(b in s.lower() for b in boilerplate):
                continue
            lines.append(s)
    # dedupe
    out = []
    seen = set()
    for l in lines:
        k = l.lower()
        if k not in seen:
            seen.add(k); out.append(l)
    return out[:12]


def _normalize(s: str) -> List[str]:
    return re.findall(r"[a-z0-9]+", s.lower())


def support_score(claim: str, context: str) -> float:
    c = set(_normalize(claim))
    if not c:
        return 0.0
    # best sentence overlap
    sents = re.split(r'(?<=[.!?])\s+|\n+', context)
    best = 0.0
    for s in sents:
        t = set(_normalize(s))
        if not t:
            continue
        overlap = len(c & t) / len(c)
        best = max(best, overlap)
    # also check against whole context
    t_all = set(_normalize(context))
    overall = len(c & t_all) / len(c)
    return max(best, overall * 0.9)


def verify_answer(answer: str, context: str, selected_chunks: List[Dict[str, Any]], threshold: float = 0.35) -> Dict[str, Any]:
    claims = extract_claims(answer)
    if not claims:
        return {'supported': True, 'score': 1.0, 'claims': [], 'unsupported_claims': [], 'supported_count': 0, 'total_claims': 0}
    claim_results = []
    supported = 0
    for claim in claims:
        score = support_score(claim, context)
        is_supported = score >= threshold
        # find best matching source
        best_source = None
        best = 0.0
        for ch in selected_chunks:
            sc = support_score(claim, ch.get('text',''))
            if sc > best:
                best = sc
                best_source = ch.get('source_id')
        if is_supported:
            supported += 1
        claim_results.append({'claim': claim, 'supported': is_supported, 'score': round(score,3), 'best_source': best_source})
    total = len(claims)
    ratio = supported / total if total else 1.0
    unsupported = [c for c in claim_results if not c['supported']]
    return {
        'supported': ratio >= 0.6 and len(unsupported) <= max(1, total // 2),
        'score': round(ratio, 3),
        'claims': claim_results,
        'unsupported_claims': unsupported,
        'supported_count': supported,
        'total_claims': total,
    }


def verify_citations(answer: str, selected_chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
    cited = set(re.findall(r'\[(S\d+)\]', answer))
    available = set(c.get('source_id') for c in selected_chunks if c.get('source_id'))
    valid = cited & available
    invalid = cited - available
    return {
        'cited_sources': sorted(list(cited)),
        'available_sources': sorted(list(available)),
        'valid_citations': sorted(list(valid)),
        'invalid_citations': sorted(list(invalid)),
        'citation_precision': (len(valid) / len(cited)) if cited else 1.0,
        'citation_recall': (len(valid) / len(available)) if available else 1.0,
        'has_citations': len(cited) > 0,
    }
