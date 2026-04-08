from wx2md.models import ExtractedContent
from wx2md.router import route_extract


def test_auto_mode_returns_next_action_for_wechat(monkeypatch):
    def fake_wechat_basic(url: str):
        return {"ok": False, "error_code": "E_WECHAT_AUTH_REQUIRED", "error_message": "auth needed"}

    monkeypatch.setattr("wx2md.router.try_wechat_basic", fake_wechat_basic)
    monkeypatch.setattr(
        "wx2md.router.try_web_access",
        lambda url, url_type, browser_backend="web_access", proxy_url="http://127.0.0.1:3456": {
            "ok": False,
            "error_code": "E_BROWSER_NOT_AVAILABLE",
            "error_message": "proxy unavailable",
        },
    )
    monkeypatch.setattr(
        "wx2md.router.try_wechat_auto_browser",
        lambda url: {"ok": False, "error_code": "E_WECHAT_AUTH_REQUIRED", "error_message": "still blocked"},
    )

    result = route_extract("https://mp.weixin.qq.com/s/abc", mode="auto")
    assert result.ok is False
    assert "interactive" in (result.next_action or "")


def test_generic_returns_extracted_content(monkeypatch):
    def fake_baoyu_fetch(
        url: str,
        url_type: str,
        capture: str,
        adapter: str,
        profile_dir=None,
        baoyu_fetch_cmd=None,
        baoyu_fetch_timeout_secs=None,
        interactive_timeout_secs=None,
    ):
        return ExtractedContent(title="t", markdown="m", provider="generic_fake")

    monkeypatch.setattr("wx2md.router.try_baoyu_fetch", fake_baoyu_fetch)
    result = route_extract("https://example.com", mode="auto")
    assert isinstance(result, ExtractedContent)


def test_generic_failure_includes_mode(monkeypatch):
    monkeypatch.setattr(
        "wx2md.router.try_baoyu_fetch",
        lambda url, url_type, capture, adapter, profile_dir=None, baoyu_fetch_cmd=None, baoyu_fetch_timeout_secs=None, interactive_timeout_secs=None: {
            "ok": False,
            "error_code": "E_TIMEOUT",
            "error_message": "timeout",
        },
    )
    monkeypatch.setattr(
        "wx2md.router.try_web_access",
        lambda url, url_type, browser_backend="web_access", proxy_url="http://127.0.0.1:3456": {
            "ok": False,
            "error_code": "E_BROWSER_NOT_AVAILABLE",
            "error_message": "browser unavailable",
        },
    )
    monkeypatch.setattr(
        "wx2md.router.try_generic_local",
        lambda url, mode: ExtractedContent(title="fallback", markdown="body", provider="generic_local"),
    )
    result = route_extract("https://example.com", mode="enhanced", capture="interactive")
    assert isinstance(result, ExtractedContent)

    monkeypatch.setattr(
        "wx2md.router.try_generic_local",
        lambda url, mode: route_extract("bad://", mode="auto"),
    )
    result = route_extract("https://x.com/user/status/1", mode="enhanced", capture="interactive")
    assert result.ok is False
    assert result.mode == "enhanced"


def test_auto_mode_uses_browser_fallback_for_wechat(monkeypatch):
    monkeypatch.setattr(
        "wx2md.router.try_wechat_basic",
        lambda _url: {"ok": False, "error_code": "E_WECHAT_AUTH_REQUIRED", "error_message": "blocked"},
    )
    monkeypatch.setattr(
        "wx2md.router.try_web_access",
        lambda _url, url_type, browser_backend="web_access", proxy_url="http://127.0.0.1:3456": {
            "ok": True,
            "content": ExtractedContent(title="t", markdown="m", provider="web_access:wechat_mp", engine="web_access"),
        },
    )

    result = route_extract("https://mp.weixin.qq.com/s/abc", mode="auto")
    assert isinstance(result, ExtractedContent)
    assert result.provider == "web_access:wechat_mp"


def test_generic_fallback_records_warning(monkeypatch):
    monkeypatch.setattr(
        "wx2md.router.try_baoyu_fetch",
        lambda url, url_type, capture, adapter, profile_dir=None, baoyu_fetch_cmd=None, baoyu_fetch_timeout_secs=None, interactive_timeout_secs=None: {
            "ok": False,
            "error_code": "E_EXTERNAL_TOOL_NOT_AVAILABLE",
            "error_message": "baoyu-fetch dependencies are not installed",
            "engine_used": "baoyu_fetch",
            "next_action": "run npm install",
        },
    )
    monkeypatch.setattr(
        "wx2md.router.try_generic_local",
        lambda url, mode: ExtractedContent(title="fallback", markdown="body", provider="generic_local", engine="generic_local"),
    )

    result = route_extract("https://example.com", mode="auto")
    assert isinstance(result, ExtractedContent)
    assert any("Fell back from baoyu_fetch to generic_local" in warning for warning in result.warnings)


def test_specialized_timeout_suggests_interactive_browser_retry(monkeypatch):
    monkeypatch.setattr(
        "wx2md.router.try_baoyu_fetch",
        lambda url, url_type, capture, adapter, profile_dir=None, baoyu_fetch_cmd=None, baoyu_fetch_timeout_secs=None, interactive_timeout_secs=None: {
            "ok": False,
            "error_code": "E_TIMEOUT",
            "error_message": "timed out",
            "engine_used": "baoyu_fetch",
        },
    )
    monkeypatch.setattr(
        "wx2md.router.try_web_access",
        lambda url, url_type, browser_backend="web_access", proxy_url="http://127.0.0.1:3456": {
            "ok": False,
            "error_code": "E_BROWSER_NOT_AVAILABLE",
            "error_message": "proxy unavailable",
            "engine_used": "web_access",
            "browser_backend": "web_access",
        },
    )

    result = route_extract("https://www.youtube.com/watch?v=abc", mode="auto")
    assert result.ok is False
    assert "interactive" in (result.next_action or "")
