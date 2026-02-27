"""Command-line interface for wx2md."""

from __future__ import annotations

import argparse
import json
from typing import Sequence

from wx2md.service import clip_url



def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="wx2md")
    parser.add_argument("url", help="Target URL")
    parser.add_argument("--mode", choices=["auto", "enhanced"], default="auto")
    parser.add_argument("--out", default="/Users/vamlevord/Documents/Base/Inbox")
    parser.add_argument("--profile-dir", default=None)
    parser.add_argument(
        "--bootstrap-session",
        action="store_true",
        help="Open browser once to bootstrap persistent session for enhanced mode",
    )
    return parser



def main(argv: Sequence[str] | None = None) -> int:
    normalized_argv = list(argv) if argv is not None else None
    # Backward compatibility: keep supporting `wx2md clip-url <url>`.
    if normalized_argv and normalized_argv[0] == "clip-url":
        normalized_argv = normalized_argv[1:]

    parser = _build_parser()
    args = parser.parse_args(normalized_argv)

    result = clip_url(
        args.url,
        mode=args.mode,
        out_dir=args.out,
        profile_dir=args.profile_dir,
        bootstrap_session=args.bootstrap_session,
    )
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result.get("ok") else 1
