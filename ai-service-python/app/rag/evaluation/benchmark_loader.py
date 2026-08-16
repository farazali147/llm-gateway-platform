import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class BenchmarkQuestion:
    question_id: str
    question: str
    expected_doc_ids: list[str] = field(default_factory=list)
    gold_answer: str | None = None
    category: str | None = None


def load_benchmark(path: Path) -> list[BenchmarkQuestion]:
    questions = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            questions.append(
                BenchmarkQuestion(
                    question_id=row.get("question_id", ""),
                    question=row["question"],
                    expected_doc_ids=row.get("expected_doc_ids", []),
                    gold_answer=row.get("gold_answer"),
                    category=row.get("category"),
                )
            )
    return questions
