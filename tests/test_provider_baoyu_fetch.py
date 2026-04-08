from pathlib import Path

from wx2md.providers.baoyu_fetch import (
    build_baoyu_fetch_command,
    extract_with_baoyu_fetch,
    probe_baoyu_fetch_runtime,
)


def test_build_baoyu_fetch_command_uses_headless_for_auto(monkeypatch):
    monkeypatch.setattr(
        "wx2md.providers.baoyu_fetch.resolve_baoyu_fetch_command",
        lambda **kwargs: ["bun", "/tmp/baoyu-fetch.ts"],
    )
    command = build_baoyu_fetch_command("https://example.com")
    assert command is not None
    assert "--headless" in command


def test_extract_with_baoyu_fetch_parses_success_payload(monkeypatch):
    class _Proc:
        returncode = 0
        stdout = """
        {
          "adapter": "generic",
          "status": "ok",
          "document": {"title": "Example"},
          "markdown": "# Example\\n\\nBody content that is definitely long enough to pass the quality gate."
        }
        """
        stderr = ""

    monkeypatch.setattr(
        "wx2md.providers.baoyu_fetch.build_baoyu_fetch_command",
        lambda *args, **kwargs: ["bun", "/tmp/baoyu-fetch.ts"],
    )
    monkeypatch.setattr(
        "wx2md.providers.baoyu_fetch.probe_baoyu_fetch_runtime",
        lambda **kwargs: {"ok": True},
    )
    monkeypatch.setattr("wx2md.providers.baoyu_fetch.subprocess.run", lambda *args, **kwargs: _Proc())

    result = extract_with_baoyu_fetch("https://example.com")
    assert result["ok"] is True
    assert result["content"].engine == "baoyu_fetch"


def test_extract_with_baoyu_fetch_surfaces_interaction_required(monkeypatch):
    class _Proc:
        returncode = 0
        stdout = """
        {
          "adapter": "x",
          "status": "needs_interaction",
          "interaction": {"kind": "login", "reason": "Login required"}
        }
        """
        stderr = ""

    monkeypatch.setattr(
        "wx2md.providers.baoyu_fetch.build_baoyu_fetch_command",
        lambda *args, **kwargs: ["bun", "/tmp/baoyu-fetch.ts"],
    )
    monkeypatch.setattr(
        "wx2md.providers.baoyu_fetch.probe_baoyu_fetch_runtime",
        lambda **kwargs: {"ok": True},
    )
    monkeypatch.setattr("wx2md.providers.baoyu_fetch.subprocess.run", lambda *args, **kwargs: _Proc())

    result = extract_with_baoyu_fetch("https://x.com/user/status/1", url_type="x")
    assert result["ok"] is False
    assert result["interaction_required"] is True


def test_probe_baoyu_fetch_runtime_reports_missing_bootstrap(monkeypatch, tmp_path):
    cli = tmp_path / "src" / "cli.ts"
    cli.parent.mkdir(parents=True)
    cli.write_text("console.log('hi')", encoding="utf-8")

    monkeypatch.setattr(
        "wx2md.providers.baoyu_fetch.resolve_baoyu_fetch_command",
        lambda **kwargs: ["npx", "-y", "bun", str(cli)],
    )

    probe_baoyu_fetch_runtime.cache_clear()
    result = probe_baoyu_fetch_runtime()
    probe_baoyu_fetch_runtime.cache_clear()

    assert result["ok"] is False
    assert result["error_code"] == "E_EXTERNAL_TOOL_NOT_AVAILABLE"
    assert "npm install" in (result.get("next_action") or "")


def test_extract_with_baoyu_fetch_short_circuits_when_runtime_probe_fails(monkeypatch):
    monkeypatch.setattr(
        "wx2md.providers.baoyu_fetch.probe_baoyu_fetch_runtime",
        lambda **kwargs: {
            "ok": False,
            "error_code": "E_EXTERNAL_TOOL_NOT_AVAILABLE",
            "error_message": "runtime unavailable",
            "next_action": "install dependencies",
        },
    )

    result = extract_with_baoyu_fetch("https://example.com")
    assert result["ok"] is False
    assert result["next_action"] == "install dependencies"
