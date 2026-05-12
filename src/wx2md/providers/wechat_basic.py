"""Basic WeChat extraction provider (zero-login path)."""

from __future__ import annotations

import re

from wx2md.errors import E_EXTRACTION_EMPTY, E_WECHAT_AUTH_REQUIRED
from wx2md.providers.generic_trafilatura import (
    extract_generic_from_html,
    extract_title_from_html,
    fetch_url_html,
)


ANTI_BOT_KEYWORDS = (
    "环境异常",
    "访问过于频繁",
    "请在微信客户端打开",
    "verify",
    "captcha",
)

SCRIPT_NOISE_MARKERS = (
    "window.logs",
    "wx_bj_report",
    "document.getelementsbytagname",
    "badjs",
    "console.error",
    "__wxwebenv",
    "style.webkittextsizeadjust",
)


def _first_non_empty_html_match(html: str, patterns: list[str]) -> str | None:
    for pattern in patterns:
        match = re.search(pattern, html, flags=re.I | re.S)
        if not match:
            continue
        value = re.sub(r"<[^>]+>", " ", (match.group(1) or ""))
        value = re.sub(r"\s+", " ", value).strip()
        if value:
            return value
    return None


def extract_wechat_title_from_html(html: str) -> str:
    title = _first_non_empty_html_match(
        html,
        [
            r"<h1[^>]*>(.*?)</h1>",
            r'<[^>]*class=["\'][^"\']*rich_media_title[^"\']*["\'][^>]*>(.*?)</[^>]+>',
            r'<meta[^>]*property=["\']og:title["\'][^>]*content=["\'](.*?)["\'][^>]*>',
            r'<meta[^>]*name=["\']twitter:title["\'][^>]*content=["\'](.*?)["\'][^>]*>',
        ],
    )
    if title:
        return title
    return extract_title_from_html(html) or "Untitled"


def _looks_like_script_noise(text: str) -> bool:
    lowered = text.lower()
    marker_hits = sum(1 for marker in SCRIPT_NOISE_MARKERS if marker in lowered)
    if marker_hits >= 2:
        return True

    js_like_tokens = lowered.count("{") + lowered.count("};") + lowered.count("function(")
    prose_tokens = lowered.count("。") + lowered.count(". ") + lowered.count("\n\n")
    return js_like_tokens >= 8 and prose_tokens <= 1


def analyze_wechat_basic_result(url: str, title: str, markdown: str) -> dict:
    text = (markdown or "").strip()
    if not text:
        return {
            "ok": False,
            "error_code": E_EXTRACTION_EMPTY,
            "error_message": "No content extracted from WeChat page",
        }

    lowered = text.lower()
    if any(k.lower() in lowered for k in ANTI_BOT_KEYWORDS):
        return {
            "ok": False,
            "error_code": E_WECHAT_AUTH_REQUIRED,
            "error_message": "WeChat anti-bot/login wall detected",
        }

    if _looks_like_script_noise(text):
        return {
            "ok": False,
            "error_code": E_WECHAT_AUTH_REQUIRED,
            "error_message": "WeChat page appears to be script noise, not article content",
        }

    # Heuristic: very short content for a long-form article likely indicates blocked extraction.
    if len(text) < 80:
        return {
            "ok": False,
            "error_code": E_WECHAT_AUTH_REQUIRED,
            "error_message": "WeChat content too short; likely requires enhanced mode",
        }

    return {
        "ok": True,
        "title": title or "Untitled",
        "markdown": text,
        "provider": "wechat_basic",
    }



def extract_wechat_basic(url: str) -> dict:
    try:
        html = fetch_url_html(url)
    except Exception as exc:
        return {
            "ok": False,
            "error_code": E_WECHAT_AUTH_REQUIRED,
            "error_message": f"Failed to fetch WeChat page: {exc}",
        }

    title = extract_wechat_title_from_html(html)
    markdown = extract_generic_from_html(html)
    return analyze_wechat_basic_result(url=url, title=title, markdown=markdown)
