from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Document:
    doc_id: str
    source_type: str
    title: str
    content: str
    selection_type: str
    relevance_score: Optional[float] = None


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    source_type: str
    title: str
    content: str
    chunk_index: int
    total_chunks: int
    selection_type: str
    relevance_score: Optional[float] = None


@dataclass
class ScoredChunk:
    chunk: Chunk
    score: float
    rank: int = 0


@dataclass
class Citation:
    doc_id: str
    source_type: str
    title: str
    relevance: float


@dataclass
class RAGResponse:
    answer: str
    sources: list[Citation] = field(default_factory=list)
