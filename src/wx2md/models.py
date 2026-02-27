"""Core data contracts for extraction and CLI/API responses."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass
class ExtractedContent:
    title: str
    markdown: str
    provider: str
    warnings: list[str] = field(default_factory=list)
    assets_path: str | None = None


@dataclass
class ClipResult:
    ok: bool
    source_url: str
    type: str | None = None
    mode: str | None = None
    provider_used: str | None = None
    output_path: str | None = None
    assets_path: str | None = None
    warnings: list[str] = field(default_factory=list)
    error_code: str | None = None
    error_message: str | None = None
    next_action: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)
