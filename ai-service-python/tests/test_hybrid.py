from app.rag.retrieval.hybrid import reciprocal_rank_fusion


def test_fusion_favors_items_ranked_highly_in_both_lists():
    bm25 = [("a", 5.0), ("b", 3.0), ("c", 1.0)]
    dense = [("b", 0.9), ("a", 0.8), ("d", 0.5)]
    fused = reciprocal_rank_fusion([bm25, dense])
    ids = [chunk_id for chunk_id, _ in fused]
    assert ids[0] in ("a", "b")
    assert set(ids) == {"a", "b", "c", "d"}
