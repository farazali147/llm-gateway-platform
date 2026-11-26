import pytest

from scripts import run_eval


def test_runner_persists_successful_evaluation(monkeypatch):
    metrics = {
        "recall_at_5": 0.5,
        "recall_at_10": 0.75,
        "recall_at_20": 1.0,
        "mrr": 0.5,
    }
    saved = []

    monkeypatch.setattr(run_eval, "run_evaluation", lambda: metrics)
    monkeypatch.setattr(run_eval, "save_results", saved.append)

    run_eval.main()

    assert saved == [metrics]


def test_runner_does_not_persist_failed_evaluation(monkeypatch):
    saved = []

    def fail_evaluation():
        raise RuntimeError("evaluation failed")

    monkeypatch.setattr(run_eval, "run_evaluation", fail_evaluation)
    monkeypatch.setattr(run_eval, "save_results", saved.append)

    with pytest.raises(RuntimeError, match="evaluation failed"):
        run_eval.main()

    assert saved == []
