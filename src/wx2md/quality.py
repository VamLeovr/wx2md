"""Shared extraction quality checks."""

from __future__ import annotations


MIN_LENGTH_BY_TYPE = {
    "wechat_mp": 80,
    "generic_web": 80,
    "x": 20,
    "youtube": 20,
    "hn": 20,
}

SHELL_PATTERNS = (
    "application error",
    "this page could not be found",
    "sign in",
    "log in",
    "subscribe",
    "captcha",
    "just a moment",
    "enable javascript",
    "access denied",
)


def evaluate_markdown_quality(
    title: str,
    markdown: str,
    url_type: str = "generic_web",
) -> tuple[bool, str | None]:
    text = (markdown or "").strip()
    if not text:
        return False, "No extracted content"

    min_length = MIN_LENGTH_BY_TYPE.get(url_type, 80)
    if len(text) < min_length:
        return False, f"Extracted content is too short ({len(text)} chars)"

    haystack = f"{title}\n{text[:600]}".lower()
    if any(pattern in haystack for pattern in SHELL_PATTERNS):
        return False, "Extracted content looks like a shell, challenge page, or login wall"

    return True, None
