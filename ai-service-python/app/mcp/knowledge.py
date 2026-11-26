import re
from pathlib import Path
from typing import Protocol

from app.rag.models import Chunk, Document
from app.rag.pipeline import RAGPipeline
from app.rag.ingestion.loader import load_documents

MAX_QUERY_LENGTH = 2_000
MAX_RESULT_LIMIT = 20
MAX_DOCUMENT_ID_LENGTH = 256
MAX_CONTENT_LENGTH = 12_000
MAX_SNIPPET_LENGTH = 2_000

_WINDOWS_PATH_RE = re.compile(r"(?i)\b[A-Z]:\\(?:[^\\\r\n]+\\)*[^\\\r\n]*")
_UNIX_PATH_RE = re.compile(r"(?<![\w:])/(?:[^/\s]+/)+[^/\s]*")
_SECRET_ASSIGNMENT_RE = re.compile(
    r"(?i)\b(api[_-]?key|secret|password|token)\b(\s*[:=]\s*)[^\s,;]+"
)


class RetrievalPipeline(Protocol):
    def retrieve(self, question: str) -> list[Chunk]:
        ...


def _validate_query(query: str) -> str:
    if not isinstance(query, str):
        raise ValueError("query must be a string")
    normalized = query.strip()
    if not normalized:
        raise ValueError("query must not be empty")
    if len(normalized) > MAX_QUERY_LENGTH:
        raise ValueError(f"query must be at most {MAX_QUERY_LENGTH} characters")
    return normalized


def _validate_limit(limit: int) -> int:
    if isinstance(limit, bool) or not isinstance(limit, int):
        raise ValueError("limit must be an integer")
    if limit < 1 or limit > MAX_RESULT_LIMIT:
        raise ValueError(f"limit must be between 1 and {MAX_RESULT_LIMIT}")
    return limit


def _validate_document_id(doc_id: str) -> str:
    if not isinstance(doc_id, str):
        raise ValueError("doc_id must be a string")
    normalized = doc_id.strip()
    if not normalized:
        raise ValueError("doc_id must not be empty")
    if len(normalized) > MAX_DOCUMENT_ID_LENGTH:
        raise ValueError(
            f"doc_id must be at most {MAX_DOCUMENT_ID_LENGTH} characters"
        )
    return normalized


def _safe_content(content: str, max_length: int) -> tuple[str, bool]:
    redacted = _WINDOWS_PATH_RE.sub("[redacted path]", content)
    redacted = _UNIX_PATH_RE.sub("[redacted path]", redacted)
    redacted = _SECRET_ASSIGNMENT_RE.sub(r"\1\2[redacted]", redacted)
    truncated = len(redacted) > max_length
    return redacted[:max_length], truncated


class KnowledgeDocumentStore:
    """Read-only lookup over the canonical documents.jsonl corpus."""

    def __init__(self, documents_path: Path):
        self.documents_path = documents_path
        self._documents = {
            document.doc_id: document
            for document in load_documents(documents_path)
        }

    def get(self, doc_id: str) -> Document | None:
        return self._documents.get(doc_id)

    def list_sources(self) -> list[dict[str, object]]:
        counts: dict[str, int] = {}
        for document in self._documents.values():
            counts[document.source_type] = counts.get(document.source_type, 0) + 1
        return [
            {"sourceType": source_type, "documentCount": counts[source_type]}
            for source_type in sorted(counts)
        ]


class KnowledgeTools:
    """Thin, read-only adapters over retrieval and canonical documents."""

    def __init__(
        self,
        pipeline: RetrievalPipeline,
        document_store: KnowledgeDocumentStore,
    ):
        self.pipeline = pipeline
        self.document_store = document_store

    def search_knowledge(self, query: str, limit: int = 5) -> dict[str, object]:
        normalized_query = _validate_query(query)
        bounded_limit = _validate_limit(limit)
        chunks = self.pipeline.retrieve(normalized_query)

        results: list[dict[str, object]] = []
        for chunk in chunks[:bounded_limit]:
            snippet, truncated = _safe_content(chunk.content, MAX_SNIPPET_LENGTH)
            result: dict[str, object] = {
                "chunkId": chunk.chunk_id,
                "docId": chunk.doc_id,
                "sourceType": chunk.source_type,
                "title": chunk.title,
                "snippet": snippet,
            }
            if chunk.relevance_score is not None:
                result["relevance"] = chunk.relevance_score
            if truncated:
                result["snippetTruncated"] = True
            results.append(result)

        return {"query": normalized_query, "results": results}

    def get_document(self, doc_id: str) -> dict[str, object]:
        normalized_doc_id = _validate_document_id(doc_id)
        document = self.document_store.get(normalized_doc_id)
        if document is None:
            return {"found": False, "docId": normalized_doc_id}

        content, truncated = _safe_content(document.content, MAX_CONTENT_LENGTH)
        result: dict[str, object] = {
            "found": True,
            "docId": document.doc_id,
            "sourceType": document.source_type,
            "title": document.title,
            "content": content,
            "selectionType": document.selection_type,
        }
        if document.relevance_score is not None:
            result["relevance"] = document.relevance_score
        if truncated:
            result["contentTruncated"] = True
        return result

    def list_sources(self) -> dict[str, object]:
        return {"sources": self.document_store.list_sources()}
