
import json
from pathlib import Path

from datasets import load_dataset


ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT / "data" / "benchmark"
OUTPUT_PATH = OUTPUT_DIR / "questions.jsonl"


def main():
    print("Loading EnterpriseRAG-Bench questions...")

    dataset = load_dataset(
        "onyx-dot-app/EnterpriseRAG-Bench",
        "questions",
    )

    questions = dataset["test"]

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with OUTPUT_PATH.open("w", encoding="utf-8") as f:
        for row in questions:
            f.write(
                json.dumps(row, ensure_ascii=False)
                + "\n"
            )

    print("\n========== BENCHMARK PREPARED ==========")
    print(f"Questions: {len(questions)}")
    print(f"Output:    {OUTPUT_PATH}")

    print("\nQuestion types:")
    counts = {}
    for row in questions:
        question_type = row["question_type"]
        counts[question_type] = counts.get(question_type, 0) + 1

    for question_type, count in sorted(
        counts.items(),
        key=lambda x: x[1],
        reverse=True,
    ):
        print(f"  {question_type:<28} {count}")

    print("\nFirst question:")
    print(json.dumps(questions[0], indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()