"""Normalize extracted content into vault-friendly markdown."""

from __future__ import annotations

from datetime import datetime, timezone



def normalize_markdown(
    title: str,
    content: str,
    source_url: str,
    provider: str,
    mode: str,
) -> str:
    clipped_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    title = title.strip() or "Untitled"
    content = content.strip()

    frontmatter = [
        "---",
        f"source_url: {source_url}",
        f"provider: {provider}",
        f"mode: {mode}",
        f"clipped_at: {clipped_at}",
        "status: success",
        "---",
        "",
    ]

    body = [f"# {title}", "", content if content else "(empty content)", ""]
    return "\n".join(frontmatter + body)
