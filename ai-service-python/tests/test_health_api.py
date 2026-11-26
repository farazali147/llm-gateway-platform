from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_reports_status_shape():
    response = client.get("/internal/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert "ragLoaded" in body
    assert "llmConfigured" in body
