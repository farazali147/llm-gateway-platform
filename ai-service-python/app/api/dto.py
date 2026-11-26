from pydantic import BaseModel, ConfigDict, Field


class ChatRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    user_id: str = Field(alias="userId")
    conversation_id: str | None = Field(default=None, alias="conversationId")
    message: str = Field(min_length=1)


class SourceDTO(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    doc_id: str = Field(alias="docId")
    source_type: str = Field(alias="sourceType")
    title: str
    relevance: float


class ChatResponseDTO(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    answer: str
    sources: list[SourceDTO]
