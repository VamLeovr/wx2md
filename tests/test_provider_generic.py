from wx2md.providers.generic_trafilatura import extract_generic_from_html, extract_generic_from_url


def test_extract_generic_returns_content():
    text = extract_generic_from_html("<html><body><h1>T</h1><p>B</p></body></html>")
    assert "B" in text


def test_extract_generic_blocks_private_targets():
    result = extract_generic_from_url("http://127.0.0.1/admin")
    assert result["ok"] is False
    assert result["error_code"] == "E_UNSAFE_URL"
