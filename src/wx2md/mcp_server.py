"""MCP wrapper skeleton for exposing wx2md core as a tool."""

from __future__ import annotations

from wx2md.service import clip_url



def tool_schema() -> dict:
    return {
        "name": "clip_url",
        "description": "Clip web content to markdown and save to local vault",
        "input_schema": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "Target webpage URL"},
                "mode": {"type": "string", "enum": ["auto", "enhanced"], "default": "auto"},
                "capture": {"type": "string", "enum": ["auto", "interactive"]},
                "adapter": {"type": "string", "enum": ["auto", "wechat", "x", "youtube", "hn", "generic"], "default": "auto"},
                "save": {"type": "string", "enum": ["inbox", "path", "none"], "default": "inbox"},
                "out": {"type": "string", "description": "Custom output directory"},
                "download_media": {"type": "string", "enum": ["ask", "always", "never"], "default": "never"},
                "format": {"type": "string", "enum": ["json", "markdown"], "default": "json"},
            },
            "required": ["url"],
        },
    }



def call_clip_url(payload: dict) -> dict:
    return clip_url(
        payload["url"],
        mode=payload.get("mode", "auto"),
        capture=payload.get("capture"),
        adapter=payload.get("adapter", "auto"),
        save=payload.get("save"),
        out_dir=payload.get("out"),
        response_format=payload.get("format"),
        download_media=payload.get("download_media"),
    )
