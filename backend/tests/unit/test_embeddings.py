from app.embeddings.provider import LocalHashEmbeddingProvider


def test_local_hash_embeddings_deterministic():
    p = LocalHashEmbeddingProvider(dimension=128)
    v1 = p.embed_texts(['hello world'])[0]
    v2 = p.embed_texts(['hello world'])[0]
    assert len(v1) == 128
    assert v1 == v2


def test_local_hash_embeddings_different_texts():
    p = LocalHashEmbeddingProvider(dimension=128)
    v1 = p.embed_texts(['apple banana fruit'])[0]
    v2 = p.embed_texts(['database sql index vector'])[0]
    assert v1 != v2


def test_query_embed():
    p = LocalHashEmbeddingProvider(dimension=64)
    v = p.embed_query('test query')
    assert len(v) == 64
