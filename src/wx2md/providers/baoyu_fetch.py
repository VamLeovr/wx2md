"""Adapter for the baoyu-fetch CLI bundled in baoyu-url-to-markdown."""

from __future__ import annotations

from functools import lru_cache
import json
from pathlib import Path
import shlex
import shutil
import subprocess

from wx2md.config import env_truthy_compat, getenv_compat
from wx2md.errors import (
    E_EXTERNAL_TOOL_NOT_AVAILABLE,
    E_EXTRACTION_EMPTY,
    E_INTERACTION_REQUIRED,
    E_TIMEOUT,
)
from wx2md.models import ExtractedContent
from wx2md.quality import evaluate_markdown_quality


DEFAULT_BAOYU_FETCH_CLI = (
    Path.home()
    / ".codex"
    / "skills"
    / "baoyu-url-to-markdown"
    / "scripts"
    / "vendor"
    / "baoyu-fetch"
    / "src"
    / "cli.ts"
)

ADAPTER_BY_TYPE = {
    "generic_web": "generic",
    "x": "x",
    "youtube": "youtube",
    "hn": "hn",
}

DEFAULT_TIMEOUT_AUTO = 45
DEFAULT_TIMEOUT_INTERACTIVE = 900
RUNTIME_PROBE_TIMEOUT = 15


def _command_script_path(cmd: list[str]) -> Path | None:
    if not cmd:
        return None

    candidate = Path(cmd[-1]).expanduser()
    if candidate.suffix != ".ts" or not candidate.exists():
        return None
    return candidate


def _bootstrap_hint(script_path: Path | None = DEFAULT_BAOYU_FETCH_CLI) -> str:
    if not script_path:
        return "Install the baoyu-url-to-markdown skill and ensure bun or npx is available"

    package_dir = script_path.parent.parent
    return f"Run `cd {shlex.quote(str(package_dir))} && npm install` once to bootstrap baoyu-fetch dependencies"


def _runtime_probe_cwd(cmd: list[str]) -> str | None:
    script_path = _command_script_path(cmd)
    if not script_path:
        return None
    return str(script_path.parent.parent)


def _resolve_timeout(
    capture: str,
    timeout: int | None,
    auto_timeout_secs: int | None = None,
    interactive_timeout_secs: int | None = None,
) -> int:
    if timeout is not None:
        return timeout

    override = getenv_compat("BAOYU_FETCH_TIMEOUT_SECS")
    if override:
        try:
            return max(1, int(override))
        except ValueError:
            pass

    if capture == "interactive":
        interactive_override = getenv_compat("INTERACTIVE_TIMEOUT_SECS")
        if interactive_override:
            try:
                return max(1, int(interactive_override))
            except ValueError:
                pass
        return interactive_timeout_secs or DEFAULT_TIMEOUT_INTERACTIVE
    return auto_timeout_secs or DEFAULT_TIMEOUT_AUTO


def _looks_like_runtime_failure(message: str) -> bool:
    lowered = message.lower()
    return any(
        needle in lowered
        for needle in [
            "cannot find module",
            "module not found",
            "command not found",
            "bun install",
            "npm install",
            "not bootstrapped",
        ]
    )


def resolve_baoyu_fetch_command(command_override: str | None = None) -> list[str] | None:
    override = command_override or getenv_compat("BAOYU_FETCH_CMD")
    if override:
        return shlex.split(override)

    if not DEFAULT_BAOYU_FETCH_CLI.exists():
        return None

    bun = shutil.which("bun")
    if bun:
        return [bun, str(DEFAULT_BAOYU_FETCH_CLI)]

    npx = shutil.which("npx")
    if npx:
        return [npx, "-y", "bun", str(DEFAULT_BAOYU_FETCH_CLI)]

    return None


@lru_cache(maxsize=8)
def probe_baoyu_fetch_runtime(command_override: str | None = None) -> dict:
    if env_truthy_compat("DISABLE_BAOYU_FETCH"):
        return {
            "ok": False,
            "error_code": E_EXTERNAL_TOOL_NOT_AVAILABLE,
            "error_message": "baoyu-fetch is disabled by CLIP_URL_DISABLE_BAOYU_FETCH / WX2MD_DISABLE_BAOYU_FETCH",
            "next_action": "Unset the disable flag to re-enable baoyu-fetch",
        }

    cmd = resolve_baoyu_fetch_command(command_override=command_override)
    if not cmd:
        return {
            "ok": False,
            "error_code": E_EXTERNAL_TOOL_NOT_AVAILABLE,
            "error_message": "baoyu-fetch runtime is unavailable (need bun or npx plus the baoyu-url-to-markdown skill)",
            "next_action": _bootstrap_hint(None),
        }

    script_path = _command_script_path(cmd)
    if script_path and not (script_path.parent.parent / "node_modules").exists():
        return {
            "ok": False,
            "error_code": E_EXTERNAL_TOOL_NOT_AVAILABLE,
            "error_message": "baoyu-fetch dependencies are not installed in the vendored skill package",
            "next_action": _bootstrap_hint(script_path),
        }

    try:
        proc = subprocess.run(
            [*cmd, "--help"],
            cwd=_runtime_probe_cwd(cmd),
            capture_output=True,
            text=True,
            timeout=RUNTIME_PROBE_TIMEOUT,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {
            "ok": False,
            "error_code": E_TIMEOUT,
            "error_message": "baoyu-fetch runtime probe timed out",
            "next_action": _bootstrap_hint(script_path),
        }
    except OSError as exc:
        return {
            "ok": False,
            "error_code": E_EXTERNAL_TOOL_NOT_AVAILABLE,
            "error_message": f"Failed to launch baoyu-fetch: {exc}",
            "next_action": _bootstrap_hint(script_path),
        }

    stderr = (proc.stderr or proc.stdout or "").strip()
    if proc.returncode != 0:
        if _looks_like_runtime_failure(stderr):
            return {
                "ok": False,
                "error_code": E_EXTERNAL_TOOL_NOT_AVAILABLE,
                "error_message": f"baoyu-fetch runtime probe failed: {stderr[:240]}",
                "next_action": _bootstrap_hint(script_path),
            }
        return {
            "ok": False,
            "error_code": E_EXTRACTION_EMPTY,
            "error_message": f"baoyu-fetch runtime probe failed: {stderr[:240] or f'exit code {proc.returncode}'}",
        }

    return {"ok": True, "command": cmd}


def build_baoyu_fetch_command(
    url: str,
    url_type: str = "generic_web",
    adapter: str = "auto",
    capture: str = "auto",
    chrome_profile_dir: str | None = None,
    command_override: str | None = None,
) -> list[str] | None:
    base_cmd = resolve_baoyu_fetch_command(command_override=command_override)
    if not base_cmd:
        return None

    effective_adapter = adapter if adapter != "auto" else ADAPTER_BY_TYPE.get(url_type, "generic")
    cmd = [*base_cmd, url, "--format", "json"]
    if effective_adapter:
        cmd.extend(["--adapter", effective_adapter])
    if capture == "interactive":
        cmd.extend(["--wait-for", "interaction"])
    else:
        cmd.append("--headless")
    if chrome_profile_dir:
        cmd.extend(["--chrome-profile-dir", chrome_profile_dir])
    return cmd


def extract_with_baoyu_fetch(
    url: str,
    url_type: str = "generic_web",
    adapter: str = "auto",
    capture: str = "auto",
    chrome_profile_dir: str | None = None,
    timeout: int | None = None,
    command_override: str | None = None,
    auto_timeout_secs: int | None = None,
    interactive_timeout_secs: int | None = None,
) -> dict:
    runtime = probe_baoyu_fetch_runtime(command_override=command_override)
    if not runtime.get("ok"):
        return {
            "ok": False,
            "error_code": runtime.get("error_code") or E_EXTERNAL_TOOL_NOT_AVAILABLE,
            "error_message": runtime.get("error_message"),
            "engine_used": "baoyu_fetch",
            "next_action": runtime.get("next_action"),
        }

    cmd = build_baoyu_fetch_command(
        url,
        url_type=url_type,
        adapter=adapter,
        capture=capture,
        chrome_profile_dir=chrome_profile_dir,
        command_override=command_override,
    )
    if not cmd:
        return {
            "ok": False,
            "error_code": E_EXTERNAL_TOOL_NOT_AVAILABLE,
            "error_message": "baoyu-fetch runtime is unavailable (need bun or npx plus the baoyu-url-to-markdown skill)",
            "engine_used": "baoyu_fetch",
            "next_action": _bootstrap_hint(None),
        }

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=_resolve_timeout(
                capture,
                timeout,
                auto_timeout_secs=auto_timeout_secs,
                interactive_timeout_secs=interactive_timeout_secs,
            ),
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {
            "ok": False,
            "error_code": E_TIMEOUT,
            "error_message": "baoyu-fetch timed out",
            "engine_used": "baoyu_fetch",
        }
    except OSError as exc:
        return {
            "ok": False,
            "error_code": E_EXTERNAL_TOOL_NOT_AVAILABLE,
            "error_message": f"Failed to launch baoyu-fetch: {exc}",
            "engine_used": "baoyu_fetch",
        }

    stdout = (proc.stdout or "").strip()
    stderr = (proc.stderr or "").strip()
    if not stdout:
        if proc.returncode != 0 and _looks_like_runtime_failure(stderr):
            return {
                "ok": False,
                "error_code": E_EXTERNAL_TOOL_NOT_AVAILABLE,
                "error_message": f"baoyu-fetch runtime failed: {stderr[:240]}",
                "engine_used": "baoyu_fetch",
                "next_action": _bootstrap_hint(_command_script_path(cmd)),
            }
        return {
            "ok": False,
            "error_code": E_EXTRACTION_EMPTY,
            "error_message": stderr or "No JSON output from baoyu-fetch",
            "engine_used": "baoyu_fetch",
        }

    try:
        payload = json.loads(stdout)
    except json.JSONDecodeError:
        if proc.returncode != 0 and _looks_like_runtime_failure(stderr or stdout):
            return {
                "ok": False,
                "error_code": E_EXTERNAL_TOOL_NOT_AVAILABLE,
                "error_message": f"baoyu-fetch runtime failed: {(stderr or stdout)[:240]}",
                "engine_used": "baoyu_fetch",
                "next_action": _bootstrap_hint(_command_script_path(cmd)),
            }
        return {
            "ok": False,
            "error_code": E_EXTRACTION_EMPTY,
            "error_message": f"baoyu-fetch returned non-JSON output: {stdout[:200]}",
            "engine_used": "baoyu_fetch",
        }

    if payload.get("status") == "needs_interaction":
        interaction = payload.get("interaction") or {}
        reason = interaction.get("reason") or interaction.get("prompt") or "Manual interaction required"
        return {
            "ok": False,
            "error_code": E_INTERACTION_REQUIRED,
            "error_message": reason,
            "interaction_required": True,
            "engine_used": "baoyu_fetch",
            "details": payload,
        }

    markdown = payload.get("markdown") or ""
    document = payload.get("document") or {}
    title = document.get("title") or "Untitled"
    is_valid, reason = evaluate_markdown_quality(title, markdown, url_type=url_type)
    if not is_valid:
        return {
            "ok": False,
            "error_code": E_EXTRACTION_EMPTY,
            "error_message": f"baoyu-fetch quality gate failed: {reason}",
            "engine_used": "baoyu_fetch",
            "quality_failed": True,
            "details": payload,
        }

    return {
        "ok": True,
        "content": ExtractedContent(
            title=title,
            markdown=markdown,
            provider=f"baoyu_fetch:{payload.get('adapter') or adapter}",
            engine="baoyu_fetch",
            metadata={"baoyu_fetch": payload},
        ),
        "engine_used": "baoyu_fetch",
    }
