def recall_at_k(retrieved_doc_ids: list[str], expected_doc_ids: list[str], k: int) -> float:
    if not expected_doc_ids:
        return 1.0
    retrieved_set = set(retrieved_doc_ids[:k])
    found = sum(1 for d in expected_doc_ids if d in retrieved_set)
    return found / len(expected_doc_ids)


def mean_reciprocal_rank(retrieved_doc_ids: list[str], expected_doc_ids: list[str]) -> float:
    expected_set = set(expected_doc_ids)
    for rank, doc_id in enumerate(retrieved_doc_ids, start=1):
        if doc_id in expected_set:
            return 1.0 / rank
    return 0.0
