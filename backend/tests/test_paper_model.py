from backend.research.models import Paper, clean_text, normalize_arxiv_id, normalize_doi


def test_clean_text_strips_hidden_characters_and_whitespace():
    raw = "Attention​ is‮ all\x00 you\n\n  need"

    assert clean_text(raw, 100) == "Attention is all you need"


def test_clean_text_caps_length():
    assert clean_text("a" * 50, 10) == "a" * 9 + "…"


def test_identifier_normalization():
    assert normalize_doi("https://doi.org/10.1145/ABC.123") == "10.1145/abc.123"
    assert normalize_doi("not-a-doi") is None
    assert normalize_arxiv_id("arXiv:2005.11401v4") == "2005.11401"


def test_key_prefers_doi_then_arxiv_then_title():
    assert Paper.build(title="T", doi="10.1/x", arxiv_id="1").key == "doi:10.1/x"
    assert Paper.build(title="T", arxiv_id="2005.11401v2").key == "arxiv:2005.11401"
    assert Paper.build(title="Deep  Learning!").key == "title:deep learning"


def test_build_rejects_missing_title():
    assert Paper.build(title="  ​ ") is None
