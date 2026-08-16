import re
from app.config import settings
from app.rag.models import Chunk, Document
from app.rag.ingestion.normalizer import normalize_text

_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")


def _split_paragraphs(text: str) -> list[str]:
    return [p.strip() for p in text.split("\n\n") if p.strip()]


def _split_long_paragraph(paragraph: str, max_chars: int) -> list[str]:
    if len(paragraph) <= max_chars:
        return [paragraph]
    sentences = _SENTENCE_SPLIT_RE.split(paragraph)
    pieces, current = [], ""
    for sentence in sentences:
        if len(current) + len(sentence) + 1 > max_chars and current:
            pieces.append(current.strip())
            current = sentence
        else:
            current = f"{current} {sentence}".strip()
    if current:
        pieces.append(current.strip())
    return pieces


def _pack_paragraphs(paragraphs: list[str]) -> list[str]:
    """Greedily merges paragraphs up to the target size. Only paragraphs that
    individually exceed the hard max (rare — long Slack threads) get split further."""
    target = settings.chunk_target_chars
    max_chars = settings.chunk_max_chars
    overlap = settings.chunk_overlap_chars

    units: list[str] = []
    for p in paragraphs:
        units.extend(_split_long_paragraph(p, max_chars))

    chunks: list[str] = []
    current = ""
    for unit in units:
        candidate = f"{current}\n\n{unit}".strip() if current else unit
        if len(candidate) > max_chars and current:
            chunks.append(current)
            tail = current[-overlap:] if overlap else ""
            current = f"{tail}\n\n{unit}".strip() if tail else unit
        elif target <= len(candidate) <= max_chars:
            chunks.append(candidate)
            current = ""
        else:
            current = candidate
    if current:
        chunks.append(current)
    return chunks


def chunk_document(document: Document) -> list[Chunk]:
    text = normalize_text(document.content)

    paragraphs = _split_paragraphs(text)

    if not paragraphs:
        return []

    texts = _pack_paragraphs(paragraphs)

    total = len(texts)

    return [
        Chunk(
            chunk_id=f"{document.doc_id}::{i}",
            doc_id=document.doc_id,
            source_type=document.source_type,
            title=document.title,
            content=text,
            chunk_index=i,
            total_chunks=total,
            selection_type=document.selection_type,
            relevance_score=document.relevance_score,
        )
        for i, text in enumerate(texts)
    ]