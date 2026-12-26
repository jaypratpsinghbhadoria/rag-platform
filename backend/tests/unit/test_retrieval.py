from app.retrieval.hybrid import reciprocal_rank_fusion, weighted_fusion


def test_rrf():
    sem = [{'chunk_id': 1, 'score': 0.9, 'retrieval_method': 'semantic', 'text':'a'}, {'chunk_id': 2, 'score': 0.8, 'retrieval_method': 'semantic', 'text':'b'}]
    kw = [{'chunk_id': 2, 'score': 10, 'retrieval_method': 'bm25', 'text':'b'}, {'chunk_id': 3, 'score': 5, 'retrieval_method': 'bm25', 'text':'c'}]
    fused = reciprocal_rank_fusion([sem, kw], top_k=10)
    ids = [x['chunk_id'] for x in fused]
    assert 2 in ids
    assert len(ids) == 3


def test_weighted_fusion():
    sem = [{'chunk_id': 1, 'score': 0.9, 'text':'a'}, {'chunk_id': 2, 'score': 0.1, 'text':'b'}]
    kw = [{'chunk_id': 2, 'score': 10, 'text':'b'}, {'chunk_id': 1, 'score': 1, 'text':'a'}]
    fused = weighted_fusion(sem, kw, semantic_weight=0.7, keyword_weight=0.3, top_k=10)
    assert fused[0]['chunk_id'] in {1,2}
