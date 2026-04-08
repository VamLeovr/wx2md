"""Core data contracts for extraction and CLI/API responses."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class ExtractedContent:
    title: str
    markdown: str
    provider: str
    warnings: list[str] = field(default_factory=list)
    assets_path: str | None = None
    engine: str | None = None
    browser_backend: str | None = None
    interaction_required: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ExtractionPlan:
    source_url: str
    url_type: str
    capture: str
    adapter: str
    primary_engine: str
    fallback_engines: list[str] = field(default_factory=list)
    browser_backend: str | None = None
    save: str = "inbox"


@dataclass
class ClipResult:
    ok: bool
    source_url: str
    type: str | None = None
    mode: str | None = None
    capture: str | None = None
    adapter: str | None = None
    provider_used: str | None = None
    engine_used: str | None = None
    browser_backend: str | None = None
    interaction_required: bool = False
    output_path: str | None = None
    assets_path: str | None = None
    dedup_hit: bool = False
    warnings: list[str] = field(default_factory=list)
    error_code: str | None = None
    error_message: str | None = None
    next_action: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)
