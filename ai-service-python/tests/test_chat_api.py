from fastapi.testclient import TestClient
import pytest

from app.config import settings
from app.dependencies import get_pipeline
from app.main import app
from app.rag.models import Citation, RAGResponse


class _StubPipeline:
    def answer(self, question: str) -> RAGResponse:
        return RAGResponse(
            answer="Test answer",
            sources=[Citation(doc_id="d1", source_type="github", title="T", relevance=0.9)],
        )


settings.internal_service_key = "test-key"
app.dependency_overrides[get_pipeline] = lambda: _StubPipeline()
client = TestClient(app)

VALID_HEADERS = {"X-Internal-Service-Key": "test-key"}


@pytest.fixture(autouse=True)
def restore_test_service_key():
    settings.internal_service_key = "test-key"


def test_chat_returns_answer_with_sources():
    response = client.post(
        "/internal/chat",
        json={"userId": "user_1", "conversationId": "conv_1", "message": "What happened?"},
        headers=VALID_HEADERS,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["answer"] == "Test answer"
    assert body["sources"][0]["docId"] == "d1"
    assert body["sources"][0]["relevance"] == 0.9


def test_chat_rejects_missing_internal_key():
    response = client.post(
        "/internal/chat",
        json={"userId": "user_1", "message": "hi"},
    )
    assert response.status_code == 401


def test_chat_rejects_wrong_internal_key():
    response = client.post(
        "/internal/chat",
        json={"userId": "user_1", "message": "hi"},
        headers={"X-Internal-Service-Key": "wrong-key"},
    )
    assert response.status_code == 401


def test_chat_rejects_empty_message():
    response = client.post(
        "/internal/chat",
        json={"userId": "user_1", "message": ""},
        headers=VALID_HEADERS,
    )
    assert response.status_code == 400


def test_chat_rejects_missing_user_id():
    response = client.post(
        "/internal/chat",
        json={"message": "hi"},
        headers=VALID_HEADERS,
    )
    assert response.status_code == 400
