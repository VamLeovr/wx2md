"""Routing logic from URL type and mode to extraction providers."""

from __future__ import annotations

from pathlib import Path

from wx2md.classifier import classify_url
from wx2md.errors import E_UNSUPPORTED_URL, E_WECHAT_AUTH_REQUIRED
from wx2md.models import ClipResult, ExtractedContent
from wx2md.providers.generic_trafilatura import extract_generic_from_url
from wx2md.providers.wechat_basic import extract_wechat_basic
from wx2md.providers.wechat_enhanced import extract_wechat_auto_browser, extract_wechat_enhanced


def try_generic(url: str, mode: str):
    result = extract_generic_from_url(url)
    if result.get("ok"):
        return result["content"]
    return ClipResult(
        ok=False,
        source_url=url,
        type="generic_web",
        mode=mode,
        error_code=result.get("error_code"),
        error_message=result.get("error_message"),
    )


def try_wechat_basic(url: str):
    return extract_wechat_basic(url)


def try_wechat_auto_browser(url: str):
    return extract_wechat_auto_browser(url)


def try_wechat_enhanced(url: str, profile_dir: str, bootstrap_session: bool = False):
    return extract_wechat_enhanced(url, profile_dir=profile_dir, bootstrap_session=bootstrap_session)


def route_extract(
    url: str,
    mode: str = "auto",
    profile_dir: str | None = None,
    bootstrap_session: bool = False,
):
    url_type = classify_url(url)

    if url_type == "unsupported":
        return ClipResult(
            ok=False,
            source_url=url,
            type=url_type,
            mode=mode,
            error_code=E_UNSUPPORTED_URL,
            error_message="Unsupported URL format",
        )

    if url_type == "generic_web":
        return try_generic(url, mode=mode)

    if url_type == "wechat_mp" and mode == "auto":
        basic = try_wechat_basic(url)
        if basic.get("ok"):
            return ExtractedContent(
                title=basic["title"],
                markdown=basic["markdown"],
                provider=basic.get("provider", "wechat_basic"),
            )

        browser_auto = try_wechat_auto_browser(url)
        if browser_auto.get("ok"):
            return ExtractedContent(
                title=browser_auto["title"],
                markdown=browser_auto["markdown"],
                provider=browser_auto.get("provider", "wechat_auto_browser"),
            )

        next_action = (
            f"Run: clip-url '{url}' --mode enhanced "
            "(optionally with --bootstrap-session for first-time login)"
        )
        return ClipResult(
            ok=False,
            source_url=url,
            type=url_type,
            mode=mode,
            error_code=basic.get("error_code", E_WECHAT_AUTH_REQUIRED),
            error_message=basic.get("error_message", "WeChat extraction failed in auto mode"),
            next_action=next_action,
        )

    if url_type == "wechat_mp" and mode == "enhanced":
        effective_profile = profile_dir or str(Path.home() / ".wx2md" / "playwright-profile")
        enhanced = try_wechat_enhanced(url, profile_dir=effective_profile, bootstrap_session=bootstrap_session)
        if enhanced.get("ok"):
            return ExtractedContent(
                title=enhanced["title"],
                markdown=enhanced["markdown"],
                provider=enhanced.get("provider", "wechat_enhanced"),
            )
        return ClipResult(
            ok=False,
            source_url=url,
            type=url_type,
            mode=mode,
            error_code=enhanced.get("error_code"),
            error_message=enhanced.get("error_message"),
        )

    return ClipResult(
        ok=False,
        source_url=url,
        type=url_type,
        mode=mode,
        error_code=E_UNSUPPORTED_URL,
        error_message="Unsupported mode/url combination",
    )
