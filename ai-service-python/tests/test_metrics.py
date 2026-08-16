from app.rag.evaluation.metrics import mean_reciprocal_rank, recall_at_k


def test_recall_at_k_partial_match():
    retrieved = ["d1", "d2", "d3"]
    expected = ["d2", "d5"]
    assert recall_at_k(retrieved, expected, k=3) == 0.5


def test_mrr_first_hit_position():
    retrieved = ["d1", "d2", "d3"]
    expected = ["d3"]
    assert mean_reciprocal_rank(retrieved, expected) == 1 / 3
