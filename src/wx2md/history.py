"""Local clip history for duplicate reuse and recent records."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
from collections import Counter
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


def load_history_entries(history_path: str | Path, limit: int | None = None) -> list[ClipHistoryEntry]:
    path = Path(history_path).expanduser()
    if not path.exists():
        return []

    entries: list[ClipHistoryEntry] = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []

    for line in reversed(lines):
        line = line.strip()
        if not line:
            continue
        try:
            payload = json.loads(line)
        except json.JSONDecodeError:
            continue
        entries.append(ClipHistoryEntry.from_dict(payload))
        if limit is not None and limit > 0 and len(entries) >= limit:
            break
    return entries


def _shorten(text: str | None, width: int) -> str:
    raw = (text or "").strip()
    if len(raw) <= width:
        return raw
    return raw[: max(0, width - 1)].rstrip() + "…"


def _display_time(entry: ClipHistoryEntry) -> str:
    if entry.clipped_at:
        return entry.clipped_at
    output_path = Path(entry.output_path).expanduser()
    if output_path.exists():
        timestamp = datetime.fromtimestamp(output_path.stat().st_mtime, tz=timezone.utc)
        return timestamp.replace(microsecond=0).isoformat()
    return "-"


def render_history_markdown(
    entries: list[ClipHistoryEntry],
    history_path: str | Path,
    limit: int | None = None,
) -> str:
    generated_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    header = [
        "# Clip History Report",
        "",
        f"- Generated at: `{generated_at}`",
        f"- History file: `{Path(history_path).expanduser()}`",
        f"- Entries shown: `{len(entries)}`",
        f"- Limit: `{'all' if not limit or limit <= 0 else limit}`",
    ]

    if not entries:
        return "\n".join(header + ["", "## Recent Clips", "", "_No clip history found yet._", ""])

    engine_counts = Counter(entry.engine_used or "unknown" for entry in entries)
    type_counts = Counter(entry.type or "unknown" for entry in entries)
    header.extend(
        [
            f"- Engines: {', '.join(f'`{name}` x {count}' for name, count in engine_counts.items())}",
            f"- Types: {', '.join(f'`{name}` x {count}' for name, count in type_counts.items())}",
            "",
            "## Recent Clips",
            "",
            "| Time | Title | Type | Engine | URL |",
            "| --- | --- | --- | --- | --- |",
        ]
    )

    rows: list[str] = []
    for entry in entries:
        rows.append(
            "| "
            + " | ".join(
                [
                    _shorten(_display_time(entry), 25),
                    _shorten(entry.title or Path(entry.output_path).stem, 48),
                    _shorten(entry.type or "-", 16),
                    _shorten(entry.engine_used or "-", 16),
                    _shorten(entry.source_url, 72),
                ]
            )
            + " |"
        )

    details = ["", "## Output Files", ""]
    for index, entry in enumerate(entries, start=1):
        details.extend(
            [
                f"{index}. **{entry.title or Path(entry.output_path).stem}**",
                f"   Source: {entry.source_url}",
                f"   Output: `{entry.output_path}`",
            ]
        )

    return "\n".join(header + rows + details + [""])


def render_history_json(entries: list[ClipHistoryEntry], history_path: str | Path, limit: int | None = None) -> dict[str, Any]:
    return {
        "ok": True,
        "history_path": str(Path(history_path).expanduser()),
        "entries_shown": len(entries),
        "limit": None if not limit or limit <= 0 else limit,
        "entries": [entry.to_dict() for entry in entries],
    }
