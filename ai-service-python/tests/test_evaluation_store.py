import json
from datetime import datetime

import pytest

from app.config import settings
from app.rag.evaluation.evaluation_store import load_results, save_results


def test_save_and_load_results(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "index_dir", tmp_path / "nested" / "index")
    metrics = {
        "recall_at_5": 0.5,
        "recall_at_10": 0.75,
        "recall_at_20": 1.0,
        "mrr": 0.5,
    }

    save_results(metrics)
    results = load_results()

    assert results is not None
    assert results["recall_at_5"] == 0.5
    assert results["recall_at_10"] == 0.75
    assert results["recall_at_20"] == 1.0
    assert results["mrr"] == 0.5
    datetime.fromisoformat(results["evaluated_at"].replace("Z", "+00:00"))


def test_load_results_returns_none_when_missing(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "index_dir", tmp_path)

    assert load_results() is None


def test_load_results_rejects_malformed_json(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "index_dir", tmp_path)
    (tmp_path / "eval_results.json").write_text("{not-json", encoding="utf-8")

    with pytest.raises(json.JSONDecodeError):
        load_results()