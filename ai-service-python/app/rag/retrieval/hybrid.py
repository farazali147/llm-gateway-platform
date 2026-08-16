def reciprocal_rank_fusion(
    result_lists: list[list[tuple[str, float]]],
    k: int = 60,
) -> list[tuple[str, float]]:
    """Combines ranked lists from independent retrievers (BM25, dense) without
    needing their scores to be on the same scale — only rank position matters."""
    fused: dict[str, float] = {}
    for results in result_lists:
        for rank, (chunk_id, _score) in enumerate(results):
            fused[chunk_id] = fused.get(chunk_id, 0.0) + 1.0 / (k + rank + 1)
    return sorted(fused.items(), key=lambda item: item[1], reverse=True)
