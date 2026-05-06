"""Command-line interface for wx2md / clip-url."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Sequence

from wx2md.config import DEFAULT_CONFIG_PATH, init_config_file, resolve_config
from wx2md.doctor import STATUS_FAIL, run_doctor
from wx2md.history import load_history_entries, render_history_json, render_history_markdown
from wx2md.service import clip_url


def _build_clip_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="clip-url")
    parser.add_argument("url", help="Target URL")
    parser.add_argument("--mode", choices=["auto", "enhanced"], default="auto")
    parser.add_argument("--capture", choices=["auto", "interactive"], default=None)
    parser.add_argument("--adapter", choices=["auto", "wechat", "x", "youtube", "hn", "generic"], default="auto")
    parser.add_argument("--save", choices=["inbox", "path", "none"], default=None)
    parser.add_argument("--out", default=None)
    parser.add_argument("--format", choices=["json", "markdown"], default=None)
    parser.add_argument("--download-media", choices=["ask", "always", "never"], default=None)
    parser.add_argument("--browser-backend", choices=["web_access"], default=None)
    parser.add_argument("--profile-dir", default=None)
    parser.add_argument(
        "--bootstrap-session",
        action="store_true",
        help="Open browser once to bootstrap persistent session for enhanced mode",
    )
    return parser


def _build_doctor_parser() -> argparse.ArgumentParser:
    return argparse.ArgumentParser(prog="clip-url doctor")


def _build_config_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="clip-url config")
    subparsers = parser.add_subparsers(dest="config_command", required=True)
    subparsers.add_parser("init", prog="clip-url config init")
    subparsers.add_parser("show", prog="clip-url config show")
    return parser


def _build_history_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="clip-url history")
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    return parser


def _normalize_argv(argv: Sequence[str] | None) -> list[str]:
    normalized = list(argv) if argv is not None else sys.argv[1:]
    if normalized and normalized[0] == "clip-url":
        normalized = normalized[1:]
    return normalized


def _print_json(payload: dict) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def _run_clip(argv: list[str]) -> int:
    parser = _build_clip_parser()
    args = parser.parse_args(argv)

    result = clip_url(
        args.url,
        mode=args.mode,
        capture=args.capture,
        adapter=args.adapter,
        save=args.save,
        out_dir=args.out,
        response_format=args.format,
        download_media=args.download_media,
        browser_backend=args.browser_backend,
        profile_dir=args.profile_dir,
        bootstrap_session=args.bootstrap_session,
    )
    if result.get("response_format") == "markdown" and result.get("ok") and result.get("markdown"):
        print(result["markdown"])
    else:
        _print_json(result)
    return 0 if result.get("ok") else 1


def _run_doctor(argv: list[str]) -> int:
    parser = _build_doctor_parser()
    parser.parse_args(argv)

    checks, exit_code = run_doctor()
    for check in checks:
        print(f"{check.status:<4} {check.name}: {check.detail}")

    ok_count = sum(1 for check in checks if check.status == "OK")
    warn_count = sum(1 for check in checks if check.status == "WARN")
    fail_count = sum(1 for check in checks if check.status == STATUS_FAIL)
    print(f"Summary: {ok_count} OK, {warn_count} WARN, {fail_count} FAIL")
    return exit_code


def _run_config(argv: list[str]) -> int:
    parser = _build_config_parser()
    args = parser.parse_args(argv)

    if args.config_command == "init":
        path, created = init_config_file()
        _print_json(
            {
                "ok": True,
                "config_path": str(path),
                "created": created,
                "message": "Created config file" if created else "Config file already exists",
            }
        )
        return 0

    if args.config_command == "show":
        try:
            effective = resolve_config()
        except Exception as exc:
            _print_json(
                {
                    "ok": False,
                    "config_path": str(DEFAULT_CONFIG_PATH),
                    "config_exists": DEFAULT_CONFIG_PATH.exists(),
                    "error": str(exc),
                }
            )
            return 1
        _print_json(
            {
                "ok": True,
                "config_path": str(DEFAULT_CONFIG_PATH),
                "config_exists": DEFAULT_CONFIG_PATH.exists(),
                "effective_config": effective.to_dict(),
            }
        )
        return 0

    parser.error(f"Unsupported config command: {args.config_command}")
    return 2


def _run_history(argv: list[str]) -> int:
    parser = _build_history_parser()
    args = parser.parse_args(argv)

    try:
        effective = resolve_config()
    except Exception as exc:
        _print_json(
            {
                "ok": False,
                "config_path": str(DEFAULT_CONFIG_PATH),
                "config_exists": DEFAULT_CONFIG_PATH.exists(),
                "error": str(exc),
            }
        )
        return 1

    entries = load_history_entries(effective.history_path, limit=args.limit)
    if args.format == "json":
        _print_json(render_history_json(entries, effective.history_path, limit=args.limit))
        return 0

    print(render_history_markdown(entries, effective.history_path, limit=args.limit))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    normalized_argv = _normalize_argv(argv)
    if not normalized_argv:
        _build_clip_parser().print_help()
        return 2

    if normalized_argv[0] == "doctor":
        return _run_doctor(normalized_argv[1:])
    if normalized_argv[0] == "config":
        return _run_config(normalized_argv[1:])
    if normalized_argv[0] == "history":
        return _run_history(normalized_argv[1:])
    return _run_clip(normalized_argv)
