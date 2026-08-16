from app.rag.ingestion.normalizer import normalize_text


def test_collapses_whitespace_and_blank_lines():
    raw = "Hello    world\n\n\n\nSecond   paragraph"
    assert normalize_text(raw) == "Hello world\n\nSecond paragraph"


def test_handles_empty_input():
    assert normalize_text("") == ""
    assert normalize_text(None) == ""
