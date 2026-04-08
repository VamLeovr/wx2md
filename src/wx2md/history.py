"""Local clip history for duplicate reuse and recent records."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, urlunsplit


@dataclass(frozen=True)
class ClipHistoryEntry:
    source_url: str
    normalized_url: str
    output_path: str
    clipped_at: str | None = None
    title: str | None = None
    type: str | None = None
    mode: str | None = None
    capture: str | None = None
    adapter: str | None = None
    provider_used: str | None = None
    engine_used: str | None = None
    browser_backend: str | None = None
    assets_path: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "ClipHistoryEntry":
        return cls(
            source_url=str(payload.get("source_url") or ""),
            normalized_url=str(payload.get("normalized_url") or ""),
            output_path=str(payload.get("output_path") or ""),
            clipped_at=payload.get("clipped_at"),
            title=payload.get("title"),
            type=payload.get("type"),
            mode=payload.get("mode"),
            capture=payload.get("capture"),
            adapter=payload.get("adapter"),
            provider_used=payload.get("provider_used"),
            engine_used=payload.get("engine_used"),
            browser_backend=payload.get("browser_backend"),
            assets_path=payload.get("assets_path"),
        )


def normalize_history_url(url: str) -> str:
    parts = urlsplit(url.strip())
    normalized_path = parts.path or "/"
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), normalized_path, parts.query, ""))


def append_history_entry(history_path: str | Path, entry: ClipHistoryEntry) -> None:
    path = Path(history_path).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry.to_dict(), ensure_ascii=False) + "\n")


def find_latest_history_entry(history_path: str | Path, url: str) -> ClipHistoryEntry | None:
    path = Path(history_path).expanduser()
    if not path.exists():
        return None

    normalized_url = normalize_history_url(url)
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None

    for line in reversed(lines):
        line = line.strip()
        if not line:
            continue
        try:
            payload = json.loads(line)
        except json.JSONDecodeError:
            continue
        if payload.get("normalized_url") != normalized_url:
            continue
        output_path = payload.get("output_path")
        if not output_path or not Path(output_path).expanduser().exists():
            continue
        return ClipHistoryEntry.from_dict(payload)
    return None
