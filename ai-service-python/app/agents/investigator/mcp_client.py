from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import AsyncIterator, Callable

from mcp import ClientSession
from mcp.shared.memory import create_client_server_memory_streams


class InvestigatorMCPError(RuntimeError):
    """Controlled error for MCP session, tool, or schema failures."""


EXPECTED_TOOLS = {"search_knowledge", "get_document", "list_sources"}


def _structured(result: object) -> dict:
    payload = getattr(result, "structuredContent", None)
    if not isinstance(payload, dict):
        raise InvestigatorMCPError("MCP tool returned malformed structured content")
    if getattr(result, "isError", False):
        raise InvestigatorMCPError("MCP tool returned an error")
    return payload


class InvestigatorMCPClient:
    def __init__(self, server_factory: Callable[[], object]):
        self._server_factory = server_factory
        self._streams = None
        self._server_task: asyncio.Task | None = None
        self._session: ClientSession | None = None

    async def __aenter__(self) -> "InvestigatorMCPClient":
        server = self._server_factory()
        self._streams_context = create_client_server_memory_streams()
        client_streams, server_streams = await self._streams_context.__aenter__()
        self._streams = (client_streams, server_streams)
        low_level = getattr(server, "_mcp_server", None)
        if low_level is None:
            raise InvestigatorMCPError("MCP server does not expose an in-memory session")
        self._server_task = asyncio.create_task(
            low_level.run(
                *server_streams,
                low_level.create_initialization_options(),
            )
        )
        self._session = ClientSession(*client_streams)
        await self._session.__aenter__()
        await self._session.initialize()
        tools = await self._session.list_tools()
        names = {tool.name for tool in tools.tools}
        if names != EXPECTED_TOOLS:
            raise InvestigatorMCPError("MCP server tool allowlist does not match")
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        if self._session is not None:
            await self._session.__aexit__(exc_type, exc, tb)
        if self._server_task is not None:
            self._server_task.cancel()
            await asyncio.gather(self._server_task, return_exceptions=True)
        if hasattr(self, "_streams_context"):
            await self._streams_context.__aexit__(exc_type, exc, tb)

    async def search(self, query: str, limit: int) -> dict:
        if self._session is None:
            raise InvestigatorMCPError("MCP session is not initialized")
        try:
            result = await self._session.call_tool(
                "search_knowledge", {"query": query, "limit": limit}
            )
            payload = _structured(result)
            if not isinstance(payload.get("results"), list):
                raise InvestigatorMCPError("MCP search result schema is invalid")
            return payload
        except InvestigatorMCPError:
            raise
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            raise InvestigatorMCPError("MCP search failed") from exc
