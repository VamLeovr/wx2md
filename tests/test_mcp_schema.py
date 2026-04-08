from wx2md.mcp_server import call_clip_url, tool_schema


def test_mcp_schema_contains_clip_url():
    schema = tool_schema()
    assert schema["name"] == "clip_url"
    assert "input_schema" in schema
    assert "out" in schema["input_schema"]["properties"]
    assert "capture" in schema["input_schema"]["properties"]


def test_mcp_call_uses_shared_service_defaults(monkeypatch):
    seen = {}

    def fake_clip_url(url, **kwargs):
        seen["url"] = url
        seen.update(kwargs)
        return {"ok": True, "source_url": url}

    monkeypatch.setattr("wx2md.mcp_server.clip_url", fake_clip_url)
    result = call_clip_url({"url": "https://example.com"})

    assert result["ok"] is True
    assert seen["url"] == "https://example.com"
    assert seen["save"] is None
    assert seen["out_dir"] is None
    assert seen["response_format"] is None
