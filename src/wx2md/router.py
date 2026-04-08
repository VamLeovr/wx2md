"""Routing logic from URL type and mode to extraction providers."""

from __future__ import annotations

from pathlib import Path

from wx2md.classifier import classify_url
from wx2md.errors import E_EXTERNAL_TOOL_NOT_AVAILABLE, E_TIMEOUT, E_UNSUPPORTED_URL, E_WECHAT_AUTH_REQUIRED
from wx2md.models import ClipResult, ExtractedContent
from wx2md.planner import build_extraction_plan
from wx2md.providers.baoyu_fetch import extract_with_baoyu_fetch
from wx2md.providers.generic_trafilatura import extract_generic_from_url
from wx2md.providers.web_access import DEFAULT_WEB_ACCESS_URL, extract_with_web_access
from wx2md.providers.wechat_basic import extract_wechat_basic
from wx2md.providers.wechat_enhanced import extract_wechat_auto_browser, extract_wechat_enhanced


def try_generic_local(url: str, mode: str):
    result = extract_generic_from_url(url)
    if result.get("ok"):
        content = result["content"]
        content.engine = content.engine or "generic_local"
        return content
    return ClipResult(
        ok=False,
        source_url=url,
        type="generic_web",
        mode=mode,
        capture="interactive" if mode == "enhanced" else "auto",
        adapter="generic",
        error_code=result.get("error_code"),
        error_message=result.get("error_message"),
        engine_used="generic_local",
    )


def try_wechat_basic(url: str):
    return extract_wechat_basic(url)


def try_wechat_auto_browser(url: str):
    return extract_wechat_auto_browser(url)


def try_wechat_enhanced(url: str, profile_dir: str, bootstrap_session: bool = False):
    return extract_wechat_enhanced(url, profile_dir=profile_dir, bootstrap_session=bootstrap_session)


def try_baoyu_fetch(
    url: str,
    url_type: str,
    capture: str,
    adapter: str,
    profile_dir: str | None = None,
    baoyu_fetch_cmd: str | None = None,
    baoyu_fetch_timeout_secs: int | None = None,
    interactive_timeout_secs: int | None = None,
):
    return extract_with_baoyu_fetch(
        url,
        url_type=url_type,
        capture=capture,
        adapter=adapter,
        chrome_profile_dir=profile_dir,
        command_override=baoyu_fetch_cmd,
        auto_timeout_secs=baoyu_fetch_timeout_secs,
        interactive_timeout_secs=interactive_timeout_secs,
    )


def try_web_access(
    url: str,
    url_type: str,
    browser_backend: str = "web_access",
    proxy_url: str = DEFAULT_WEB_ACCESS_URL,
):
    if browser_backend != "web_access":
        return {
            "ok": False,
            "error_code": "E_BROWSER_NOT_AVAILABLE",
            "error_message": f"Unsupported browser backend: {browser_backend}",
            "browser_backend": browser_backend,
        }
    return extract_with_web_access(url, url_type=url_type, proxy_url=proxy_url)


def _pick_failure(failures: list[dict]) -> dict:
    for failure in reversed(failures):
        if failure.get("interaction_required"):
            return failure
    for failure in reversed(failures):
        if failure.get("error_code"):
            return failure
    return failures[-1] if failures else {}


def _fallback_warning(failure: dict, success_engine: str) -> str | None:
    failure_engine = failure.get("engine_used") or failure.get("browser_backend") or "upstream"
    message = failure.get("error_message") or failure.get("error_code")
    if not message:
        return None
    return f"Fell back from {failure_engine} to {success_engine}: {message}"


def _annotate_fallback(content: ExtractedContent, failures: list[dict], success_engine: str) -> ExtractedContent:
    for failure in failures:
        warning = _fallback_warning(failure, success_engine)
        if warning and warning not in content.warnings:
            content.warnings.append(warning)
    return content


def _should_try_browser_fallback(failure: dict, capture: str, aggressive: bool = False) -> bool:
    if capture == "interactive":
        return True
    if failure.get("interaction_required") or failure.get("quality_failed"):
        return True
    if failure.get("error_code") == E_TIMEOUT:
        return True
    if aggressive and failure.get("error_code") == E_EXTERNAL_TOOL_NOT_AVAILABLE:
        return True
    return False


def _clip_result_from_failure(
    url: str,
    url_type: str,
    mode: str,
    capture: str,
    adapter: str,
    failure: dict,
    next_action: str | None = None,
):
    return ClipResult(
        ok=False,
        source_url=url,
        type=url_type,
        mode=mode,
        capture=capture,
        adapter=adapter,
        error_code=failure.get("error_code"),
        error_message=failure.get("error_message"),
        engine_used=failure.get("engine_used"),
        browser_backend=failure.get("browser_backend"),
        interaction_required=bool(failure.get("interaction_required")),
        next_action=next_action or failure.get("next_action"),
        warnings=failure.get("warnings", []),
    )


def route_extract(
    url: str,
    mode: str = "auto",
    capture: str | None = None,
    adapter: str = "auto",
    browser_backend: str = "web_access",
    web_access_url: str = DEFAULT_WEB_ACCESS_URL,
    profile_dir: str | None = None,
    baoyu_fetch_cmd: str | None = None,
    baoyu_fetch_timeout_secs: int | None = None,
    interactive_timeout_secs: int | None = None,
    bootstrap_session: bool = False,
    save: str = "inbox",
):
    plan = build_extraction_plan(
        url,
        mode=mode,
        capture=capture,
        adapter=adapter,
        browser_backend=browser_backend,
        save=save,
    )
    url_type = plan.url_type

    if url_type == "unsupported":
        return ClipResult(
            ok=False,
            source_url=url,
            type=url_type,
            mode=mode,
            capture=plan.capture,
            adapter=plan.adapter,
            error_code=E_UNSUPPORTED_URL,
            error_message="Unsupported URL format",
        )

    if url_type == "wechat_mp" and plan.capture == "auto":
        basic = try_wechat_basic(url)
        if basic.get("ok"):
            return ExtractedContent(
                title=basic["title"],
                markdown=basic["markdown"],
                provider=basic.get("provider", "wechat_basic"),
                engine="wechat_basic",
            )

        failures = [basic]
        web_access = try_web_access(
            url,
            url_type=url_type,
            browser_backend=plan.browser_backend or "web_access",
            proxy_url=web_access_url,
        )
        if web_access.get("ok"):
            return _annotate_fallback(web_access["content"], failures, "web_access")
        failures.append(web_access)

        browser_auto = try_wechat_auto_browser(url)
        if browser_auto.get("ok"):
            return _annotate_fallback(
                ExtractedContent(
                    title=browser_auto["title"],
                    markdown=browser_auto["markdown"],
                    provider=browser_auto.get("provider", "wechat_auto_browser"),
                    engine="wechat_auto_browser",
                ),
                failures,
                "wechat_auto_browser",
            )
        failures.append(browser_auto)

        next_action = (
            f"Run: clip-url '{url}' --capture interactive "
            "(optionally with --bootstrap-session for first-time login)"
        )
        return _clip_result_from_failure(
            url,
            url_type,
            mode,
            plan.capture,
            plan.adapter,
            _pick_failure(failures),
            next_action=next_action,
        )

    if url_type == "wechat_mp" and plan.capture == "interactive":
        failures: list[dict] = []

        web_access = try_web_access(
            url,
            url_type=url_type,
            browser_backend=plan.browser_backend or "web_access",
            proxy_url=web_access_url,
        )
        if web_access.get("ok"):
            return web_access["content"]
        failures.append(web_access)

        effective_profile = profile_dir or str(Path.home() / ".wx2md" / "playwright-profile")
        enhanced = try_wechat_enhanced(url, profile_dir=effective_profile, bootstrap_session=bootstrap_session)
        if enhanced.get("ok"):
            return _annotate_fallback(
                ExtractedContent(
                    title=enhanced["title"],
                    markdown=enhanced["markdown"],
                    provider=enhanced.get("provider", "wechat_enhanced"),
                    engine="wechat_enhanced",
                ),
                failures,
                "wechat_enhanced",
            )
        failures.append(enhanced)

        next_action = (
            f"Ensure Chrome remote debugging is enabled and web-access is connected, "
            f"or retry with clip-url '{url}' --mode enhanced --bootstrap-session"
        )
        return _clip_result_from_failure(
            url,
            url_type,
            mode,
            plan.capture,
            plan.adapter,
            _pick_failure(failures),
            next_action=next_action,
        )

    if url_type == "generic_web":
        baoyu_fetch = try_baoyu_fetch(
            url,
            url_type=url_type,
            capture=plan.capture,
            adapter=plan.adapter,
            profile_dir=profile_dir,
            baoyu_fetch_cmd=baoyu_fetch_cmd,
            baoyu_fetch_timeout_secs=baoyu_fetch_timeout_secs,
            interactive_timeout_secs=interactive_timeout_secs,
        )
        if isinstance(baoyu_fetch, ExtractedContent):
            return baoyu_fetch
        if baoyu_fetch.get("ok"):
            return baoyu_fetch["content"]

        failures = [baoyu_fetch]
        if _should_try_browser_fallback(baoyu_fetch, plan.capture):
            web_access = try_web_access(
                url,
                url_type=url_type,
                browser_backend=plan.browser_backend or "web_access",
                proxy_url=web_access_url,
            )
            if web_access.get("ok"):
                return _annotate_fallback(web_access["content"], failures, "web_access")
            failures.append(web_access)

        local = try_generic_local(url, mode=mode)
        if isinstance(local, ExtractedContent):
            return _annotate_fallback(local, failures, local.engine or "generic_local")
        failures.append(local.to_dict())

        next_action = None
        if baoyu_fetch.get("interaction_required"):
            next_action = f"Retry with clip-url '{url}' --capture interactive after completing login or verification in Chrome"
        elif baoyu_fetch.get("error_code") == E_TIMEOUT:
            next_action = (
                f"Retry with clip-url '{url}' --capture interactive after enabling Chrome remote debugging "
                f"and starting the web-access proxy"
            )
        return _clip_result_from_failure(
            url,
            url_type,
            mode,
            plan.capture,
            plan.adapter,
            _pick_failure(failures),
            next_action=next_action,
        )

    if url_type in {"x", "youtube", "hn"}:
        baoyu_fetch = try_baoyu_fetch(
            url,
            url_type=url_type,
            capture=plan.capture,
            adapter=plan.adapter,
            profile_dir=profile_dir,
            baoyu_fetch_cmd=baoyu_fetch_cmd,
            baoyu_fetch_timeout_secs=baoyu_fetch_timeout_secs,
            interactive_timeout_secs=interactive_timeout_secs,
        )
        if isinstance(baoyu_fetch, ExtractedContent):
            return baoyu_fetch
        if baoyu_fetch.get("ok"):
            return baoyu_fetch["content"]

        failures = [baoyu_fetch]
        if _should_try_browser_fallback(baoyu_fetch, plan.capture, aggressive=True):
            web_access = try_web_access(
                url,
                url_type=url_type,
                browser_backend=plan.browser_backend or "web_access",
                proxy_url=web_access_url,
            )
            if web_access.get("ok"):
                return _annotate_fallback(web_access["content"], failures, "web_access")
            failures.append(web_access)

        next_action = None
        if baoyu_fetch.get("interaction_required"):
            next_action = f"Retry with clip-url '{url}' --capture interactive after completing login or verification in Chrome"
        elif baoyu_fetch.get("error_code") == E_EXTERNAL_TOOL_NOT_AVAILABLE:
            next_action = baoyu_fetch.get("next_action")
        elif baoyu_fetch.get("error_code") == E_TIMEOUT:
            next_action = (
                f"Retry with clip-url '{url}' --capture interactive after enabling Chrome remote debugging "
                f"and starting the web-access proxy"
            )
        return _clip_result_from_failure(
            url,
            url_type,
            mode,
            plan.capture,
            plan.adapter,
            _pick_failure(failures),
            next_action=next_action,
        )

    return ClipResult(
        ok=False,
        source_url=url,
        type=url_type,
        mode=mode,
        capture=plan.capture,
        adapter=plan.adapter,
        error_code=E_UNSUPPORTED_URL,
        error_message="Unsupported mode/url combination",
    )
