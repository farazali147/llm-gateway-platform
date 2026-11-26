import json
import os
import tempfile
from datetime import datetime, timezone
from typing import Any

from app.config import settings


def _results_path():
    return settings.index_dir / "eval_results.json"


def save_results(metrics: dict[str, Any]) -> None:
    payload = {
        **metrics,
        "evaluated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    }
    path = _results_path()
    path.parent.mkdir(parents=True, exist_ok=True)

    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f"{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            json.dump(payload, temporary_file, indent=2)
            temporary_file.write("\n")
            temporary_path = temporary_file.name
        os.replace(temporary_path, path)
    except Exception:
        if temporary_path is not None:
            try:
                os.unlink(temporary_path)
            except OSError:
                pass
        raise


def load_results() -> dict[str, Any] | None:
    path = _results_path()
    if not path.exists():
        return None

    with path.open("r", encoding="utf-8") as results_file:
        results = json.load(results_file)

    if not isinstance(results, dict):
        raise ValueError("Evaluation results must be a JSON object")
    return results