from wx2md.providers.generic_trafilatura import (
    extract_generic_from_html,
    extract_generic_from_url,
    run_defuddle_markdown_from_html,
)


def test_extract_generic_returns_content():
    text = extract_generic_from_html("<html><body><h1>T</h1><p>B</p></body></html>")
    assert "B" in text


def test_extract_generic_blocks_private_targets():
    result = extract_generic_from_url("http://127.0.0.1/admin")
    assert result["ok"] is False
    assert result["error_code"] == "E_UNSAFE_URL"


def test_extract_generic_blocks_dns_rebinding_to_private_ip(monkeypatch):
    monkeypatch.setattr(
        "wx2md.providers.generic_trafilatura.socket.getaddrinfo",
        lambda *args, **kwargs: [(0, 0, 0, "", ("127.0.0.1", 0))],
    )
    result = extract_generic_from_url("https://evil.example.com")
    assert result["ok"] is False
    assert result["error_code"] == "E_UNSAFE_URL"


def test_extract_generic_uses_markdown_negotiation_when_content_type_is_markdown(monkeypatch):
    monkeypatch.setattr(
        "wx2md.providers.generic_trafilatura.fetch_url_response",
        lambda _url, timeout=20: {
            "body": "# Negotiated Title\n\nNegotiated Body",
            "content_type": "text/markdown; charset=utf-8",
        },
    )

    def fail_if_called(_html: str, timeout: int = 20):
        raise AssertionError("defuddle path must not run for negotiated markdown")

    monkeypatch.setattr("wx2md.providers.generic_trafilatura.run_defuddle_markdown_from_html", fail_if_called)

    result = extract_generic_from_url("https://example.com/negotiated")
    assert result["ok"] is True
    assert result["content"].provider == "generic_markdown_negotiated"
    assert result["content"].title == "Negotiated Title"
    assert "Negotiated Body" in result["content"].markdown


def test_extract_generic_prefers_defuddle_when_available(monkeypatch):
    monkeypatch.setattr(
        "wx2md.providers.generic_trafilatura.fetch_url_response",
        lambda _url, timeout=20: {
            "body": "<html><body>raw</body></html>",
            "content_type": "text/html; charset=utf-8",
        },
    )

    def fake_defuddle(html: str, timeout: int = 20):
        assert "<html" in html
        return "# Defuddle Title\n\nDefuddle Body"

    monkeypatch.setattr("wx2md.providers.generic_trafilatura.run_defuddle_markdown_from_html", fake_defuddle)

    result = extract_generic_from_url("https://example.com/article")
    assert result["ok"] is True
    assert result["content"].provider == "generic_defuddle"
    assert result["content"].title == "Defuddle Title"
    assert "Defuddle Body" in result["content"].markdown


def test_extract_generic_falls_back_to_trafilatura_when_defuddle_unavailable(monkeypatch):
    monkeypatch.setattr(
        "wx2md.providers.generic_trafilatura.run_defuddle_markdown_from_html",
        lambda _html, timeout=20: None,
    )
    monkeypatch.setattr(
        "wx2md.providers.generic_trafilatura.fetch_url_response",
        lambda _url, timeout=20: {
            "body": "<html><head><title>Fallback Title</title></head><body>body</body></html>",
            "content_type": "text/html; charset=utf-8",
        },
    )
    monkeypatch.setattr(
        "wx2md.providers.generic_trafilatura.extract_generic_from_html",
        lambda _html: "Fallback Body",
    )

    result = extract_generic_from_url("https://example.com/fallback")
    assert result["ok"] is True
    assert result["content"].provider == "generic_trafilatura"
    assert result["content"].title == "Fallback Title"
    assert result["content"].markdown == "Fallback Body"


def test_run_defuddle_uses_local_temp_html_file(monkeypatch):
    seen = {"path": None}

    def fake_run(cmd, capture_output, text, timeout, check):
        source = cmd[2]
        seen["path"] = source
        with open(source, "r", encoding="utf-8") as f:
            html = f.read()
        assert "<body>Hello</body>" in html

        class _Proc:
            returncode = 0
            stdout = "# Local File Title\n\nBody"

        return _Proc()

    monkeypatch.setattr("wx2md.providers.generic_trafilatura.shutil.which", lambda _bin: "/usr/local/bin/defuddle")
    monkeypatch.setattr("wx2md.providers.generic_trafilatura.subprocess.run", fake_run)

    markdown = run_defuddle_markdown_from_html("<html><body>Hello</body></html>")
    assert markdown == "# Local File Title\n\nBody"
    assert seen["path"] is not None
