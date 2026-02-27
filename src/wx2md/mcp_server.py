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
            },
            "required": ["url"],
        },
    }



def call_clip_url(payload: dict) -> dict:
    return clip_url(
        payload["url"],
        mode=payload.get("mode", "auto"),
    )
