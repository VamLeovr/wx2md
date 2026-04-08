"""Passive environment diagnostics for clip-url."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from importlib import import_module
from pathlib import Path
import os
from typing import Any

from wx2md.config import AppConfig, resolve_config
from wx2md.providers.baoyu_fetch import DEFAULT_BAOYU_FETCH_CLI, probe_baoyu_fetch_runtime
from wx2md.providers.web_access import DEFAULT_WEB_ACCESS_CHECK_DEPS, web_access_health


STATUS_OK = "OK"
STATUS_WARN = "WARN"
STATUS_FAIL = "FAIL"


@dataclass(frozen=True)
class DoctorCheck:
    name: str
    status: str
    detail: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _existing_parent(path: Path) -> Path | None:
    current = path.expanduser()
    while not current.exists():
        if current.parent == current:
            return None
        current = current.parent
    return current


def _check_python_cli() -> DoctorCheck:
    try:
        pkg = import_module("wx2md")
        cli = import_module("wx2md.cli")
    except Exception as exc:
        return DoctorCheck("python_cli", STATUS_FAIL, f"Failed to import wx2md runtime: {exc}")

    if not hasattr(cli, "main"):
        return DoctorCheck("python_cli", STATUS_FAIL, "wx2md.cli.main is missing")

    version = getattr(pkg, "__version__", "unknown")
    return DoctorCheck("python_cli", STATUS_OK, f"wx2md imports successfully (version {version})")


def _check_output_dir(config: AppConfig) -> DoctorCheck:
    path = Path(config.output_dir).expanduser()
    if path.exists():
        if not path.is_dir():
            return DoctorCheck("output_dir", STATUS_FAIL, f"{path} exists but is not a directory")
        writable = os.access(path, os.W_OK | os.X_OK)
        return DoctorCheck(
            "output_dir",
            STATUS_OK if writable else STATUS_FAIL,
            f"{path} {'is writable' if writable else 'is not writable'}",
        )

    parent = _existing_parent(path)
    if not parent:
        return DoctorCheck("output_dir", STATUS_FAIL, f"{path} has no creatable parent directory")

    creatable = parent.is_dir() and os.access(parent, os.W_OK | os.X_OK)
    return DoctorCheck(
        "output_dir",
        STATUS_OK if creatable else STATUS_FAIL,
        f"{path} {'can' if creatable else 'cannot'} be created from parent {parent}",
    )


def _check_generic_local_deps() -> DoctorCheck:
    found: list[str] = []
    missing: list[str] = []
    for module_name in ("trafilatura", "readability"):
        try:
            import_module(module_name)
            found.append(module_name)
        except ModuleNotFoundError:
            missing.append(module_name)
        except Exception as exc:
            return DoctorCheck("generic_local", STATUS_FAIL, f"Failed to import {module_name}: {exc}")

    if not missing:
        return DoctorCheck("generic_local", STATUS_OK, "trafilatura and readability are available")
    return DoctorCheck(
        "generic_local",
        STATUS_WARN,
        f"Missing optional extractor dependencies: {', '.join(missing)}; local fallback quality may be reduced",
    )


def _check_baoyu_fetch_skill(config: AppConfig) -> DoctorCheck:
    exists = DEFAULT_BAOYU_FETCH_CLI.exists()
    if exists:
        return DoctorCheck("baoyu_fetch_skill", STATUS_OK, f"Found vendored baoyu-fetch CLI at {DEFAULT_BAOYU_FETCH_CLI}")

    if config.baoyu_fetch_cmd:
        return DoctorCheck(
            "baoyu_fetch_skill",
            STATUS_WARN,
            f"Vendored baoyu-fetch skill not found, but custom baoyu_fetch_cmd is configured: {config.baoyu_fetch_cmd}",
        )
    return DoctorCheck("baoyu_fetch_skill", STATUS_WARN, f"Vendored baoyu-fetch skill not found at {DEFAULT_BAOYU_FETCH_CLI}")


def _check_baoyu_fetch_node_modules(config: AppConfig) -> DoctorCheck:
    package_dir = DEFAULT_BAOYU_FETCH_CLI.parent.parent
    node_modules = package_dir / "node_modules"
    if node_modules.exists():
        return DoctorCheck("baoyu_fetch_node_modules", STATUS_OK, f"Found baoyu-fetch dependencies at {node_modules}")

    if config.baoyu_fetch_cmd:
        return DoctorCheck(
            "baoyu_fetch_node_modules",
            STATUS_WARN,
            f"Vendored node_modules missing at {node_modules}, but custom baoyu_fetch_cmd is configured",
        )
    return DoctorCheck(
        "baoyu_fetch_node_modules",
        STATUS_WARN,
        f"Vendored node_modules missing at {node_modules}; run npm install in the baoyu-fetch package",
    )


def _check_baoyu_fetch_runtime(config: AppConfig) -> DoctorCheck:
    probe = probe_baoyu_fetch_runtime(command_override=config.baoyu_fetch_cmd)
    if probe.get("ok"):
        cmd = " ".join(probe.get("command", []))
        return DoctorCheck("baoyu_fetch_runtime", STATUS_OK, f"baoyu-fetch runtime probe passed ({cmd})")
    return DoctorCheck(
        "baoyu_fetch_runtime",
        STATUS_WARN,
        probe.get("error_message") or "baoyu-fetch runtime probe failed",
    )


def _check_web_access_script() -> DoctorCheck:
    if DEFAULT_WEB_ACCESS_CHECK_DEPS.exists():
        return DoctorCheck("web_access_script", STATUS_OK, f"Found web-access helper at {DEFAULT_WEB_ACCESS_CHECK_DEPS}")
    return DoctorCheck("web_access_script", STATUS_WARN, f"web-access helper missing at {DEFAULT_WEB_ACCESS_CHECK_DEPS}")


def _check_web_access_health(config: AppConfig) -> DoctorCheck:
    health = web_access_health(proxy_url=config.web_access_url)
    if health.get("ok"):
        return DoctorCheck("web_access_health", STATUS_OK, f"web-access proxy is healthy at {config.web_access_url}")
    return DoctorCheck(
        "web_access_health",
        STATUS_WARN,
        health.get("error_message") or f"web-access proxy is unavailable at {config.web_access_url}",
    )


def run_doctor(config: AppConfig | None = None) -> tuple[list[DoctorCheck], int]:
    try:
        effective_config = config or resolve_config()
    except Exception as exc:
        return [DoctorCheck("config", STATUS_FAIL, f"Invalid clip-url configuration: {exc}")], 2

    checks = [
        _check_python_cli(),
        _check_output_dir(effective_config),
        _check_generic_local_deps(),
        _check_baoyu_fetch_skill(effective_config),
        _check_baoyu_fetch_node_modules(effective_config),
        _check_baoyu_fetch_runtime(effective_config),
        _check_web_access_script(),
        _check_web_access_health(effective_config),
    ]

    if any(check.status == STATUS_FAIL for check in checks):
        return checks, 2
    if any(check.status == STATUS_WARN for check in checks):
        return checks, 1
    return checks, 0
