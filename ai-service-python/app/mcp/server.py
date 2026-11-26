from pathlib import Path
from typing import Callable

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

from app.config import settings
from app.dependencies import get_pipeline
from app.mcp.knowledge import KnowledgeDocumentStore, KnowledgeTools
from app.rag.pipeline import RAGPipeline


def create_mcp_server(
    pipeline: RAGPipeline | None = None,
    documents_path: Path | None = None,
    pipeline_provider: Callable[[], RAGPipeline] | None = None,
) -> FastMCP:
    """Create the read-only knowledge MCP server without loading models eagerly."""
    tools = KnowledgeTools(
        pipeline=pipeline or (pipeline_provider or get_pipeline)(),
        document_store=KnowledgeDocumentStore(
            documents_path or settings.data_dir / "documents.jsonl"
        ),
    )
    server = FastMCP(
        name="enterprise-ai-knowledge",
        instructions="Read-only access to enterprise knowledge documents.",
    )
    annotations = ToolAnnotations(readOnlyHint=True, destructiveHint=False)
    server.tool(
        name="search_knowledge",
        description="Search indexed enterprise knowledge without generating an answer.",
        annotations=annotations,
        structured_output=True,
    )(tools.search_knowledge)
    server.tool(
        name="get_document",
        description="Retrieve a source document by its stable document identifier.",
        annotations=annotations,
        structured_output=True,
    )(tools.get_document)
    server.tool(
        name="list_sources",
        description="List distinct source metadata in the enterprise corpus.",
        annotations=annotations,
        structured_output=True,
    )(tools.list_sources)
    return server
