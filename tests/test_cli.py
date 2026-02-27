from wx2md.cli import main


def test_clip_url_legacy_command_exists(monkeypatch, capsys):
    def fake_clip_url(url, mode, out_dir, profile_dir=None, bootstrap_session=False):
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
    def fake_clip_url(url, mode, out_dir, profile_dir=None, bootstrap_session=False):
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
