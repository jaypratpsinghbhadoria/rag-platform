from app.chunking.chunker import build_chunks, recursive_chunk, fixed_chunk, semantic_chunk, structure_aware_chunk


def test_recursive_chunk_basic():
    text = "This is a paragraph. " * 200
    chunks = build_chunks(text, strategy='recursive', chunk_size=200, overlap=20)
    assert len(chunks) > 1
    assert all(c.text for c in chunks)
    assert all(c.text_hash for c in chunks)
    # no duplicates
    hashes = [c.text_hash for c in chunks]
    assert len(hashes) == len(set(hashes))


def test_fixed_chunk():
    text = 'A'*1000
    parts = fixed_chunk(text, chunk_size=200, overlap=20)
    assert len(parts) >= 5


def test_semantic_chunk():
    text = "Apples are fruits. They are red. \n\nCars are vehicles. They move fast. " * 10
    chunks = build_chunks(text, strategy='semantic', chunk_size=200, overlap=20)
    assert len(chunks) >= 1


def test_structure_aware_chunk():
    text = "# Heading One\nThis is section one.\n\n## Heading Two\nThis is section two with more content." * 5
    chunks = build_chunks(text, strategy='structure_aware', chunk_size=150, overlap=10)
    assert len(chunks) >= 2


def test_parent_child_chunk():
    text = "Parent content sentence. " * 200
    chunks = build_chunks(text, strategy='parent_child', chunk_size=200, overlap=20)
    assert len(chunks) >= 1
    assert any(c.meta.get('parent_text') for c in chunks)


def test_empty_text():
    assert build_chunks('', strategy='recursive') == []
