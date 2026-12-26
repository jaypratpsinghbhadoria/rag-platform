
from __future__ import annotations
from typing import List, Dict, Any

def reciprocal_rank_fusion(result_lists: List[List[Dict[str, Any]]], k: int = 60, top_k: int = 20) -> List[Dict[str, Any]]:
    scores: Dict[int, float] = {}
    items: Dict[int, Dict[str, Any]] = {}
    for results in result_lists:
        for rank, item in enumerate(results, start=1):
            cid = item['chunk_id']
            scores[cid] = scores.get(cid, 0.0) + 1.0 / (k + rank)
            if cid not in items:
                items[cid] = dict(item)
            # keep best component score info
            items[cid].setdefault('component_scores', {})[item.get('retrieval_method','unknown')] = item.get('score', 0.0)
    merged = []
    for cid, score in scores.items():
        it = items[cid]
        it['rrf_score'] = score
        it['score'] = score
        it['retrieval_method'] = 'hybrid_rrf'
        merged.append(it)
    merged.sort(key=lambda x: x['rrf_score'], reverse=True)
    return merged[:top_k]


def weighted_fusion(semantic: List[Dict[str, Any]], keyword: List[Dict[str, Any]], semantic_weight: float = 0.6, keyword_weight: float = 0.4, top_k: int = 20) -> List[Dict[str, Any]]:
    # normalize scores within each list
    def norm(results):
        if not results: return {}
        vals = [r['score'] for r in results]
        mx, mn = max(vals), min(vals)
        out = {}
        for r in results:
            if mx == mn:
                out[r['chunk_id']] = 1.0
            else:
                out[r['chunk_id']] = (r['score'] - mn) / (mx - mn)
        return out
    s_norm = norm(semantic)
    k_norm = norm(keyword)
    items = {}
    for r in semantic + keyword:
        items[r['chunk_id']] = dict(r)
    merged = []
    for cid, item in items.items():
        score = semantic_weight * s_norm.get(cid, 0.0) + keyword_weight * k_norm.get(cid, 0.0)
        item['score'] = score
        item['retrieval_method'] = 'hybrid_weighted'
        merged.append(item)
    merged.sort(key=lambda x: x['score'], reverse=True)
    return merged[:top_k]
