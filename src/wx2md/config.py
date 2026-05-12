"""Configuration loading for clip-url / wx2md."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import os
from typing import Any, Mapping

try:  # pragma: no cover - import branch depends on Python version
    import tomllib
except ModuleNotFoundError:  # pragma: no cover
    import tomli as tomllib


DEFAULT_OUTPUT_DIR = "/Users/vamlevord/KnowledgeBase/raw/sources"
DEFAULT_CONFIG_PATH = Path.home() / ".config" / "clip-url" / "config.toml"
DEFAULT_HISTORY_PATH = Path.home() / ".local" / "state" / "clip-url" / "history.jsonl"
DEFAULT_WEB_ACCESS_URL = "http://127.0.0.1:3456"
DEFAULT_BAOYU_FETCH_TIMEOUT_SECS = 45
DEFAULT_INTERACTIVE_TIMEOUT_SECS = 900

VALID_SAVE_VALUES = {"inbox", "path", "none"}
VALID_FORMAT_VALUES = {"json", "markdown"}
VALID_DOWNLOAD_MEDIA_VALUES = {"ask", "always", "never"}


class ConfigError(ValueError):
    """Raised when config content is syntactically valid but semantically invalid."""


@dataclass(frozen=True)
class AppConfig:
    output_dir: str = DEFAULT_OUTPUT_DIR
    history_path: str = str(DEFAULT_HISTORY_PATH)
    default_save: str = "inbox"
    default_format: str = "json"
    download_media: str = "never"
    baoyu_fetch_cmd: str | None = None
    baoyu_fetch_timeout_secs: int = DEFAULT_BAOYU_FETCH_TIMEOUT_SECS
    interactive_timeout_secs: int = DEFAULT_INTERACTIVE_TIMEOUT_SECS
    browser_backend: str = "web_access"
    web_access_url: str = DEFAULT_WEB_ACCESS_URL
    profile_dir: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def compat_env_name(stem: str) -> tuple[str, str]:
    normalized = stem.upper()
    return (f"CLIP_URL_{normalized}", f"WX2MD_{normalized}")


def getenv_compat(stem: str, environ: Mapping[str, str] | None = None) -> str | None:
    env = environ or os.environ
    primary, compat = compat_env_name(stem)
    if primary in env and str(env[primary]).strip():
        return str(env[primary]).strip()
    if compat in env and str(env[compat]).strip():
        return str(env[compat]).strip()
    return None


def env_truthy_compat(stem: str, environ: Mapping[str, str] | None = None) -> bool:
    value = getenv_compat(stem, environ=environ)
    return (value or "").lower() in {"1", "true", "yes", "on"}


def load_raw_config(config_path: Path | None = None) -> dict[str, Any]:
    path = config_path or DEFAULT_CONFIG_PATH
    if not path.exists():
        return {}

    with path.open("rb") as handle:
        data = tomllib.load(handle)

    if not isinstance(data, dict):
        raise ConfigError(f"Config file must decode to a table: {path}")
    return data


def _coerce_int(raw: Any, field_name: str, default: int) -> int:
    if raw in (None, ""):
        return default
    try:
        value = int(raw)
    except (TypeError, ValueError) as exc:
        raise ConfigError(f"{field_name} must be an integer") from exc
    if value <= 0:
        raise ConfigError(f"{field_name} must be > 0")
    return value


def _coerce_choice(raw: Any, field_name: str, allowed: set[str], default: str) -> str:
    if raw in (None, ""):
        return default
    value = str(raw).strip()
    if value not in allowed:
        raise ConfigError(f"{field_name} must be one of: {', '.join(sorted(allowed))}")
    return value


def _coerce_optional_str(raw: Any) -> str | None:
    if raw is None:
        return None
    value = str(raw).strip()
    return value or None


def resolve_config(
    cli_overrides: Mapping[str, Any] | None = None,
    environ: Mapping[str, str] | None = None,
    config_path: Path | None = None,
) -> AppConfig:
    env = environ or os.environ
    file_data = load_raw_config(config_path=config_path)
    overrides = dict(cli_overrides or {})

    merged: dict[str, Any] = {
        "output_dir": DEFAULT_OUTPUT_DIR,
        "history_path": str(DEFAULT_HISTORY_PATH),
        "default_save": "inbox",
        "default_format": "json",
        "download_media": "never",
        "baoyu_fetch_cmd": None,
        "baoyu_fetch_timeout_secs": DEFAULT_BAOYU_FETCH_TIMEOUT_SECS,
        "interactive_timeout_secs": DEFAULT_INTERACTIVE_TIMEOUT_SECS,
        "browser_backend": "web_access",
        "web_access_url": DEFAULT_WEB_ACCESS_URL,
        "profile_dir": None,
    }

    for key in merged:
        if key in file_data:
            merged[key] = file_data[key]

    env_map = {
        "output_dir": getenv_compat("OUTPUT_DIR", env),
        "history_path": getenv_compat("HISTORY_PATH", env),
        "default_save": getenv_compat("DEFAULT_SAVE", env),
        "default_format": getenv_compat("DEFAULT_FORMAT", env),
        "download_media": getenv_compat("DOWNLOAD_MEDIA", env),
        "baoyu_fetch_cmd": getenv_compat("BAOYU_FETCH_CMD", env),
        "baoyu_fetch_timeout_secs": getenv_compat("BAOYU_FETCH_TIMEOUT_SECS", env),
        "interactive_timeout_secs": getenv_compat("INTERACTIVE_TIMEOUT_SECS", env),
        "browser_backend": getenv_compat("BROWSER_BACKEND", env),
        "web_access_url": getenv_compat("WEB_ACCESS_URL", env),
        "profile_dir": getenv_compat("PROFILE_DIR", env),
    }
    for key, value in env_map.items():
        if value is not None:
            merged[key] = value

    for key, value in overrides.items():
        if value is not None:
            merged[key] = value

    return AppConfig(
        output_dir=str(merged["output_dir"]).strip() or DEFAULT_OUTPUT_DIR,
        history_path=str(merged["history_path"]).strip() or str(DEFAULT_HISTORY_PATH),
        default_save=_coerce_choice(merged["default_save"], "default_save", VALID_SAVE_VALUES, "inbox"),
        default_format=_coerce_choice(merged["default_format"], "default_format", VALID_FORMAT_VALUES, "json"),
        download_media=_coerce_choice(
            merged["download_media"],
            "download_media",
            VALID_DOWNLOAD_MEDIA_VALUES,
            "never",
        ),
        baoyu_fetch_cmd=_coerce_optional_str(merged["baoyu_fetch_cmd"]),
        baoyu_fetch_timeout_secs=_coerce_int(
            merged["baoyu_fetch_timeout_secs"],
            "baoyu_fetch_timeout_secs",
            DEFAULT_BAOYU_FETCH_TIMEOUT_SECS,
        ),
        interactive_timeout_secs=_coerce_int(
            merged["interactive_timeout_secs"],
            "interactive_timeout_secs",
            DEFAULT_INTERACTIVE_TIMEOUT_SECS,
        ),
        browser_backend=_coerce_optional_str(merged["browser_backend"]) or "web_access",
        web_access_url=_coerce_optional_str(merged["web_access_url"]) or DEFAULT_WEB_ACCESS_URL,
        profile_dir=_coerce_optional_str(merged["profile_dir"]),
    )


def render_default_config() -> str:
    return "\n".join(
        [
            "# clip-url local private beta config",
            f'output_dir = "{DEFAULT_OUTPUT_DIR}"',
            f'history_path = "{DEFAULT_HISTORY_PATH}"',
            'default_save = "inbox"',
            'default_format = "json"',
            'download_media = "never"',
            'baoyu_fetch_cmd = ""',
            f"baoyu_fetch_timeout_secs = {DEFAULT_BAOYU_FETCH_TIMEOUT_SECS}",
            f"interactive_timeout_secs = {DEFAULT_INTERACTIVE_TIMEOUT_SECS}",
            'browser_backend = "web_access"',
            f'web_access_url = "{DEFAULT_WEB_ACCESS_URL}"',
            'profile_dir = ""',
            "",
        ]
    )


def init_config_file(config_path: Path | None = None) -> tuple[Path, bool]:
    path = config_path or DEFAULT_CONFIG_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return path, False
    path.write_text(render_default_config(), encoding="utf-8")
    return path, True
