from __future__ import annotations

import asyncio
import json
from typing import Protocol

from pydantic import BaseModel, ValidationError

from app.rag.generation.gemini_client import GeminiLLMClient


class AgentModel(Protocol):
    async def generate_json(self, prompt: str, schema: type[BaseModel]) -> BaseModel:
        ...


class AgentModelError(RuntimeError):
    """Raised when the agent model cannot produce a valid bounded response."""


class GeminiAgentModel:
    def __init__(self, client: GeminiLLMClient | None = None):
        self.client = client or GeminiLLMClient()

    async def generate_json(self, prompt: str, schema: type[BaseModel]) -> BaseModel:
        response = await asyncio.to_thread(self.client.generate, prompt)
        try:
            payload = json.loads(response)
            return schema.model_validate(payload)
        except (json.JSONDecodeError, ValidationError, TypeError) as exc:
            raise AgentModelError("Agent model returned invalid structured output") from exc
