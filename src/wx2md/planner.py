"""Execution planning for wx2md extraction flows."""

from __future__ import annotations

from wx2md.classifier import classify_url
from wx2md.models import ExtractionPlan


def normalize_capture(mode: str | None = None, capture: str | None = None) -> str:
    if capture in {"auto", "interactive"}:
        return capture
    if mode in {None, "", "auto"}:
        return "auto"
    if mode in {"enhanced", "interactive"}:
        return "interactive"
    return "auto"


def normalize_adapter(url_type: str, adapter: str | None = None) -> str:
    if adapter and adapter != "auto":
        return adapter
    if url_type == "wechat_mp":
        return "wechat"
    if url_type in {"x", "youtube", "hn"}:
        return url_type
    return "generic"


def build_extraction_plan(
    url: str,
    mode: str = "auto",
    capture: str | None = None,
    adapter: str = "auto",
    browser_backend: str = "web_access",
    save: str = "inbox",
) -> ExtractionPlan:
    url_type = classify_url(url)
    normalized_capture = normalize_capture(mode=mode, capture=capture)
    normalized_adapter = normalize_adapter(url_type, adapter=adapter)

    if url_type == "wechat_mp":
        if normalized_capture == "interactive":
            return ExtractionPlan(
                source_url=url,
                url_type=url_type,
                capture=normalized_capture,
                adapter=normalized_adapter,
                primary_engine="web_access",
                fallback_engines=["wechat_enhanced"],
                browser_backend=browser_backend,
                save=save,
            )
        return ExtractionPlan(
            source_url=url,
            url_type=url_type,
            capture=normalized_capture,
            adapter=normalized_adapter,
            primary_engine="wechat_basic",
            fallback_engines=["web_access", "wechat_auto_browser", "wechat_enhanced"],
            browser_backend=browser_backend,
            save=save,
        )

    fallback_engines = ["web_access"]
    if url_type == "generic_web":
        fallback_engines.append("generic_local")

    return ExtractionPlan(
        source_url=url,
        url_type=url_type,
        capture=normalized_capture,
        adapter=normalized_adapter,
        primary_engine="baoyu_fetch",
        fallback_engines=fallback_engines,
        browser_backend=browser_backend,
        save=save,
    )
