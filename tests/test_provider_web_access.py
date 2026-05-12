from wx2md.providers.web_access import WECHAT_MARKDOWN_EXPRESSION, extract_with_web_access, web_access_health


def test_web_access_health_returns_unavailable_on_proxy_error(monkeypatch):
    def fail(*args, **kwargs):
        raise OSError("connection refused")

    monkeypatch.setattr("wx2md.providers.web_access._request_json", fail)
    result = web_access_health()
    assert result["ok"] is False
    assert "check-deps.sh" in (result.get("next_action") or "")


def test_extract_with_web_access_parses_generic_page(monkeypatch):
    calls = []

    def fake_request(base_url, path, method="GET", query=None, body=None, timeout=10):
        calls.append((path, method))
        if path == "/health":
            return {"status": "ok", "connected": True}
        if path == "/new":
            return {"targetId": "abc"}
        if path == "/scroll":
            return {"ok": True}
        if path == "/eval":
            return {
                "value": {
                    "title": "Example",
                    "html": "<article><h1>Example</h1><p>Body content that is definitely long enough to pass the quality gate with additional details about the page, the author, and the main argument.</p></article>",
                    "text": "fallback",
                }
            }
        if path == "/close":
            return {"ok": True}
        raise AssertionError(path)

    monkeypatch.setattr("wx2md.providers.web_access._request_json", fake_request)
    result = extract_with_web_access("https://example.com")
    assert result["ok"] is True
    assert result["content"].browser_backend == "web_access"
    assert any(path == "/close" for path, _ in calls)


def test_wechat_web_access_expression_checks_rich_media_title():
    assert "querySelector('h1')" in WECHAT_MARKDOWN_EXPRESSION
    assert ".rich_media_title" in WECHAT_MARKDOWN_EXPRESSION
