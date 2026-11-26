from fastapi.testclient import TestClient
import pytest

from app.config import settings
from app.main import app


settings.internal_service_key = "test-key"
client = TestClient(app)
VALID_HEADERS = {"X-Internal-Service-Key": "test-key"}


@pytest.fixture(autouse=True)
def restore_test_service_key():
    settings.internal_service_key = "test-key"


def test_evals_requires_internal_key():
    response = client.get("/internal/evals")

    assert response.status_code == 401


def test_evals_rejects_incorrect_internal_key():
    response = client.get(
        "/internal/evals",
        headers={"X-Internal-Service-Key": "wrong-key"},
    )

    assert response.status_code == 401


def test_evals_returns_404_when_results_are_missing(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "index_dir", tmp_path)

    response = client.get("/internal/evals", headers=VALID_HEADERS)

    assert response.status_code == 404
    assert response.json()["detail"] == "No evaluation results found"


def test_evals_returns_saved_results(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "index_dir", tmp_path)
    (tmp_path / "eval_results.json").write_text(
        '{"recall_at_5": 0.5, "recall_at_10": 0.75, '
        '"recall_at_20": 1.0, "mrr": 0.5, '
        '"evaluated_at": "2026-10-12T00:00:00Z"}',
        encoding="utf-8",
    )

    response = client.get("/internal/evals", headers=VALID_HEADERS)

    assert response.status_code == 200
    assert response.json()["mrr"] == 0.5
    assert response.json()["evaluated_at"] == "2026-10-12T00:00:00Z"


def test_evals_does_not_run_evaluation(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "index_dir", tmp_path)
    (tmp_path / "eval_results.json").write_text(
        '{"recall_at_5": 0.5, "recall_at_10": 0.75, '
        '"recall_at_20": 1.0, "mrr": 0.5, '
        '"evaluated_at": "2026-10-12T00:00:00Z"}',
        encoding="utf-8",
    )

    def fail_evaluation():
        raise AssertionError("evaluation must not run during an API request")

    monkeypatch.setattr(
        "app.rag.evaluation.evaluate_retrieval.run_evaluation",
        fail_evaluation,
    )

    response = client.get("/internal/evals", headers=VALID_HEADERS)

    assert response.status_code == 200


def test_evals_rejects_malformed_results(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "index_dir", tmp_path)
    (tmp_path / "eval_results.json").write_text("{not-json", encoding="utf-8")

    response = client.get("/internal/evals", headers=VALID_HEADERS)

    assert response.status_code == 500
    assert response.json()["detail"] == "Stored evaluation results are invalid"


def test_evals_route_is_registered():
    routes = {(route.path, tuple(route.methods or ())) for route in app.routes}

    assert ("/internal/evals", ("GET",)) in routes