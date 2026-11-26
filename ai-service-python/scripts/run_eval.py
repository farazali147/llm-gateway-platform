from app.rag.evaluation.evaluate_retrieval import run_evaluation
from app.rag.evaluation.evaluation_store import save_results


def main() -> None:
    metrics = run_evaluation()
    save_results(metrics)


if __name__ == "__main__":
    main()
