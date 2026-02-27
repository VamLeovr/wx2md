"""Write markdown into local vault paths."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import re



def slugify(text: str) -> str:
    lowered = text.strip().lower()
    cleaned = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "-", lowered)
    cleaned = re.sub(r"-{2,}", "-", cleaned).strip("-")
    return cleaned or "untitled"



def timestamped_slug(title: str, now: datetime | None = None) -> str:
    now = now or datetime.now()
    return f"{now.strftime('%Y-%m-%d-%H%M')}-{slugify(title)}"



def write_markdown(vault_dir: Path | str, slug: str, markdown: str) -> Path:
    root = Path(vault_dir)
    root.mkdir(parents=True, exist_ok=True)
    output = root / f"{slug}.md"
    if output.exists():
        suffix = 1
        while True:
            candidate = root / f"{slug}-{suffix}.md"
            if not candidate.exists():
                output = candidate
                break
            suffix += 1
    output.write_text(markdown, encoding="utf-8")
    return output
