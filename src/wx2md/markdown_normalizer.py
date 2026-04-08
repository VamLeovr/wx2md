"""Normalize extracted content into vault-friendly markdown."""

from __future__ import annotations

from datetime import datetime, timezone
import re


def _strip_leading_frontmatter(content: str) -> str:
    if not content.startswith("---\n"):
        return content

    parts = content.split("\n")
    for index in range(1, len(parts)):
        if parts[index].strip() == "---":
            remainder = "\n".join(parts[index + 1 :]).lstrip()
            return remainder
    return content


def _strip_duplicate_heading(content: str, title: str) -> str:
    lines = content.splitlines()
    while lines and not lines[0].strip():
        lines.pop(0)

    if not lines:
        return ""

    heading_match = re.match(r"^#\s+(.+?)\s*$", lines[0].strip())
    if not heading_match:
        return content

    heading = heading_match.group(1).strip()
    if heading != title.strip():
        return content

    return "\n".join(lines[1:]).lstrip()


def _demote_extra_h1s(content: str) -> str:
    lines = content.splitlines()
    normalized: list[str] = []
    for line in lines:
        if re.match(r"^#\s+\S+", line.strip()):
            normalized.append(re.sub(r"^#\s+", "## ", line.strip(), count=1))
            continue
        normalized.append(line)
    return "\n".join(normalized)



def normalize_markdown(
    title: str,
    content: str,
    source_url: str,
    provider: str,
    mode: str,
) -> str:
    clipped_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    title = title.strip() or "Untitled"
    content = _strip_leading_frontmatter(content.strip())
    content = _strip_duplicate_heading(content, title).strip()
    content = _demote_extra_h1s(content).strip()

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
