from app.rag.ingestion.chunker import chunk_document
from app.rag.models import Document


def test_short_document_produces_single_chunk():
    doc = Document(
        doc_id="d1",
        source_type="confluence",
        title="T",
        content="Just one short paragraph.",
        selection_type="related",
    )
    chunks = chunk_document(doc)
    assert len(chunks) == 1
    assert chunks[0].total_chunks == 1


def test_long_document_produces_multiple_chunks():
    paragraph = "Sentence one. Sentence two. Sentence three. " * 40
    content = "\n\n".join([paragraph] * 5)
    doc = Document(
        doc_id="d2",
        source_type="slack",
        title="T",
        content=content,
        selection_type="ground_truth",
    )
    chunks = chunk_document(doc)
    assert len(chunks) > 1
    assert all(c.doc_id == "d2" for c in chunks)
    assert chunks[-1].chunk_index == len(chunks) - 1
