from __future__ import annotations

import asyncio
from pathlib import Path

import pytest
from mcp.client.session import ClientSession
from mcp.shared.memory import create_client_server_memory_streams

from app.mcp.knowledge import KnowledgeDocumentStore, KnowledgeTools
from app.mcp.server import create_mcp_server
from app.rag.models import Chunk


class _StubPipeline:
    def __init__(self) -> None:
        self.queries: list[str] = []

    def retrieve(self, question: str) -> list[Chunk]:
        self.queries.append(question)
        return [
            Chunk(
                chunk_id="chunk-1",
                doc_id="doc-1",
                source_type="fixture",
                title="Fixture document",
                content="Evidence from C:\\private\\file.txt. API_KEY=do-not-leak.",
                chunk_index=0,
                total_chunks=1,
                selection_type="related",
            ),
            Chunk(
                chunk_id="chunk-2",
                doc_id="doc-2",
                source_type="fixture",
                title="Second fixture",
                content="Second evidence.",
                chunk_index=0,
                total_chunks=1,
                selection_type="related",
            ),
        ]


@pytest.fixture
def documents_path(tmp_path: Path) -> Path:
    path = tmp_path / "documents.jsonl"
    path.write_text(
        "\n".join(
            [
                '{"doc_id":"doc-1","source_type":"fixture","title":"Fixture document",'
                '"content":"Full source C:\\\\private\\\\file.txt. SECRET=hidden.",'
                '"selection_type":"related"}',
                '{"doc_id":"doc-2","source_type":"other","title":"Other document",'
                '"content":"Other content.","selection_type":"ground_truth"}',
            ]
        ),
        encoding="utf-8",
    )
    return path


def _make_tools(documents_path: Path) -> tuple[KnowledgeTools, _StubPipeline]:
    pipeline = _StubPipeline()
    return KnowledgeTools(pipeline, KnowledgeDocumentStore(documents_path)), pipeline


def test_mcp_client_can_call_all_three_tools(documents_path: Path):
    tools, _ = _make_tools(documents_path)
    server = create_mcp_server(pipeline=tools.pipeline, documents_path=documents_path)

    async def call_tools() -> list[object]:
        async with create_client_server_memory_streams() as (client_streams, server_streams):
            server_task = asyncio.create_task(
                server._mcp_server.run(
                    *server_streams,
                    server._mcp_server.create_initialization_options(),
                )
            )
            async with ClientSession(*client_streams) as client:
                await client.initialize()
                results = [
                    await client.call_tool("search_knowledge", {"query": "evidence", "limit": 1}),
                    await client.call_tool("get_document", {"doc_id": "doc-1"}),
                    await client.call_tool("list_sources", {}),
                ]
            server_task.cancel()
            await asyncio.gather(server_task, return_exceptions=True)
            return results

    search_result, document_result, sources_result = asyncio.run(call_tools())
    assert search_result.structuredContent["results"][0]["chunkId"] == "chunk-1"
    assert document_result.structuredContent["found"] is True
    assert sources_result.structuredContent["sources"] == [
        {"sourceType": "fixture", "documentCount": 1},
        {"sourceType": "other", "documentCount": 1},
    ]


def test_search_delegates_without_answer_generation(documents_path: Path):
    tools, pipeline = _make_tools(documents_path)
    result = tools.search_knowledge("  evidence  ", limit=1)

    assert pipeline.queries == ["evidence"]
    assert len(result["results"]) == 1
    assert "answer" not in result


def test_invalid_queries_and_limits_are_rejected(documents_path: Path):
    tools, _ = _make_tools(documents_path)

    with pytest.raises(ValueError):
        tools.search_knowledge(" ", limit=1)
    with pytest.raises(ValueError):
        tools.search_knowledge("query", limit=0)
    with pytest.raises(ValueError):
        tools.search_knowledge("query", limit=21)


def test_unknown_documents_return_controlled_not_found(documents_path: Path):
    tools, _ = _make_tools(documents_path)

    assert tools.get_document("missing") == {"found": False, "docId": "missing"}


def test_sources_are_stable_and_derived_from_fixture(documents_path: Path):
    tools, _ = _make_tools(documents_path)

    assert tools.list_sources() == {
        "sources": [
            {"sourceType": "fixture", "documentCount": 1},
            {"sourceType": "other", "documentCount": 1},
        ]
    }


def test_outputs_redact_paths_and_secret_assignments(documents_path: Path):
    tools, _ = _make_tools(documents_path)

    search = tools.search_knowledge("evidence", limit=1)
    document = tools.get_document("doc-1")
    output = str(search) + str(document)

    assert "C:\\private\\file.txt" not in output
    assert "API_KEY=do-not-leak" not in output
    assert "SECRET=hidden" not in output


def test_tools_are_read_only_and_bounded(documents_path: Path):
    tools, _ = _make_tools(documents_path)

    assert sorted(vars(tools)) == ["document_store", "pipeline"]
    assert len(tools.search_knowledge("evidence", limit=20)["results"]) <= 20
    assert not hasattr(tools.document_store, "save")
    assert not hasattr(tools.document_store, "delete")
