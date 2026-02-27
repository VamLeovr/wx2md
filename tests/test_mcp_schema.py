from wx2md.mcp_server import tool_schema


def test_mcp_schema_contains_clip_url():
    schema = tool_schema()
    assert schema["name"] == "clip_url"
    assert "input_schema" in schema
    assert "out" not in schema["input_schema"]["properties"]
