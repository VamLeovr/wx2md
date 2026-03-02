from wx2md.models import ExtractedContent
from wx2md.router import route_extract


def test_auto_mode_returns_next_action_for_wechat(monkeypatch):
    def fake_wechat_basic(url: str):
        return {"ok": False, "error_code": "E_WECHAT_AUTH_REQUIRED", "error_message": "auth needed"}

    monkeypatch.setattr("wx2md.router.try_wechat_basic", fake_wechat_basic)
    monkeypatch.setattr(
        "wx2md.router.try_wechat_auto_browser",
        lambda url: {"ok": False, "error_code": "E_WECHAT_AUTH_REQUIRED", "error_message": "still blocked"},
    )

    result = route_extract("https://mp.weixin.qq.com/s/abc", mode="auto")
    assert result.ok is False
    assert "enhanced" in (result.next_action or "")


def test_generic_returns_extracted_content(monkeypatch):
    def fake_generic(url: str, mode: str):
        return ExtractedContent(title="t", markdown="m", provider="generic_fake")

    monkeypatch.setattr("wx2md.router.try_generic", fake_generic)
    result = route_extract("https://example.com", mode="auto")
    assert isinstance(result, ExtractedContent)


def test_generic_failure_includes_mode(monkeypatch):
    def fake_extract(url: str):
        return {"ok": False, "error_code": "E_TIMEOUT", "error_message": "timeout"}

    monkeypatch.setattr("wx2md.router.extract_generic_from_url", fake_extract)
    result = route_extract("https://example.com", mode="enhanced")
    assert result.ok is False
    assert result.mode == "enhanced"


def test_auto_mode_uses_browser_fallback_for_wechat(monkeypatch):
    monkeypatch.setattr(
        "wx2md.router.try_wechat_basic",
        lambda _url: {"ok": False, "error_code": "E_WECHAT_AUTH_REQUIRED", "error_message": "blocked"},
    )
    monkeypatch.setattr(
        "wx2md.router.try_wechat_auto_browser",
        lambda _url: {
            "ok": True,
            "title": "t",
            "markdown": "m",
            "provider": "wechat_auto_browser",
        },
    )

    result = route_extract("https://mp.weixin.qq.com/s/abc", mode="auto")
    assert isinstance(result, ExtractedContent)
    assert result.provider == "wechat_auto_browser"
