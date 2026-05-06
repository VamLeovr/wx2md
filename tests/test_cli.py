from wx2md.cli import main
from wx2md.config import AppConfig
from wx2md.doctor import DoctorCheck
from wx2md.history import ClipHistoryEntry


def test_clip_url_legacy_command_exists(monkeypatch, capsys):
    def fake_clip_url(
        url,
        mode,
        capture=None,
        adapter="auto",
        save=None,
        out_dir=None,
        response_format=None,
        download_media=None,
        browser_backend=None,
        profile_dir=None,
        bootstrap_session=False,
        config=None,
    ):
        return {
            "ok": False,
            "source_url": url,
            "error_code": "E_WECHAT_AUTH_REQUIRED",
            "next_action": "Run enhanced mode",
        }

    monkeypatch.setattr("wx2md.cli.clip_url", fake_clip_url)
    rc = main(["clip-url", "https://mp.weixin.qq.com/s/abc"])
    out = capsys.readouterr().out
    assert rc in {0, 1}
    assert "source_url" in out


def test_clip_url_short_command_exists(monkeypatch, capsys):
    def fake_clip_url(
        url,
        mode,
        capture=None,
        adapter="auto",
        save=None,
        out_dir=None,
        response_format=None,
        download_media=None,
        browser_backend=None,
        profile_dir=None,
        bootstrap_session=False,
        config=None,
    ):
        return {
            "ok": False,
            "source_url": url,
            "error_code": "E_WECHAT_AUTH_REQUIRED",
            "next_action": "Run enhanced mode",
        }

    monkeypatch.setattr("wx2md.cli.clip_url", fake_clip_url)
    rc = main(["https://mp.weixin.qq.com/s/abc"])
    out = capsys.readouterr().out
    assert rc in {0, 1}
    assert "source_url" in out


def test_clip_url_can_print_markdown(monkeypatch, capsys):
    def fake_clip_url(
        url,
        mode,
        capture=None,
        adapter="auto",
        save=None,
        out_dir=None,
        response_format=None,
        download_media=None,
        browser_backend=None,
        profile_dir=None,
        bootstrap_session=False,
        config=None,
    ):
        return {
            "ok": True,
            "source_url": url,
            "response_format": "markdown",
            "markdown": "---\n# Title\n\nBody\n",
        }

    monkeypatch.setattr("wx2md.cli.clip_url", fake_clip_url)
    rc = main(["https://example.com", "--format", "markdown"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "# Title" in out


def test_cli_doctor_returns_summary(monkeypatch, capsys):
    monkeypatch.setattr(
        "wx2md.cli.run_doctor",
        lambda: ([DoctorCheck(name="python_cli", status="OK", detail="ok")], 0),
    )

    rc = main(["doctor"])
    out = capsys.readouterr().out

    assert rc == 0
    assert "OK" in out
    assert "Summary: 1 OK, 0 WARN, 0 FAIL" in out


def test_cli_config_show_prints_effective_config(monkeypatch, capsys):
    monkeypatch.setattr(
        "wx2md.cli.resolve_config",
        lambda: AppConfig(output_dir="/tmp/clip-url", default_format="markdown"),
    )

    rc = main(["config", "show"])
    out = capsys.readouterr().out

    assert rc == 0
    assert '"output_dir": "/tmp/clip-url"' in out
    assert '"default_format": "markdown"' in out


def test_cli_config_init_reports_created(monkeypatch, capsys, tmp_path):
    config_path = tmp_path / "config.toml"
    monkeypatch.setattr("wx2md.cli.init_config_file", lambda: (config_path, True))

    rc = main(["config", "init"])
    out = capsys.readouterr().out

    assert rc == 0
    assert '"created": true' in out
    assert str(config_path) in out


def test_cli_main_uses_sys_argv_for_module_entry(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["wx2md", "doctor"])
    monkeypatch.setattr(
        "wx2md.cli.run_doctor",
        lambda: ([DoctorCheck(name="python_cli", status="OK", detail="ok")], 0),
    )

    rc = main()
    out = capsys.readouterr().out

    assert rc == 0
    assert "python_cli" in out


def test_cli_history_prints_markdown_report(monkeypatch, capsys):
    monkeypatch.setattr(
        "wx2md.cli.resolve_config",
        lambda: AppConfig(history_path="/tmp/history.jsonl"),
    )
    monkeypatch.setattr(
        "wx2md.cli.load_history_entries",
        lambda history_path, limit=20: [
            ClipHistoryEntry(
                source_url="https://example.com/article",
                normalized_url="https://example.com/article",
                output_path="/tmp/out.md",
                clipped_at="2026-04-08T17:00:00+00:00",
                title="Example Article",
                type="generic_web",
                engine_used="baoyu_fetch",
            )
        ],
    )

    rc = main(["history"])
    out = capsys.readouterr().out

    assert rc == 0
    assert "# Clip History Report" in out
    assert "Example Article" in out


def test_cli_history_can_print_json(monkeypatch, capsys):
    monkeypatch.setattr(
        "wx2md.cli.resolve_config",
        lambda: AppConfig(history_path="/tmp/history.jsonl"),
    )
    monkeypatch.setattr("wx2md.cli.load_history_entries", lambda history_path, limit=20: [])

    rc = main(["history", "--format", "json"])
    out = capsys.readouterr().out

    assert rc == 0
    assert '"ok": true' in out
    assert '"entries_shown": 0' in out
