from wx2md.config import getenv_compat, resolve_config


def test_getenv_compat_prefers_clip_url_prefix():
    env = {
        "WX2MD_OUTPUT_DIR": "/tmp/wx2md",
        "CLIP_URL_OUTPUT_DIR": "/tmp/clip-url",
    }

    assert getenv_compat("OUTPUT_DIR", environ=env) == "/tmp/clip-url"


def test_resolve_config_honors_precedence(tmp_path):
    config_path = tmp_path / "config.toml"
    config_path.write_text(
        "\n".join(
            [
                f'output_dir = "{tmp_path / "from-file"}"',
                'default_save = "none"',
                'default_format = "markdown"',
                'download_media = "always"',
                "",
            ]
        ),
        encoding="utf-8",
    )
    env = {
        "WX2MD_DEFAULT_FORMAT": "json",
        "CLIP_URL_DEFAULT_SAVE": "path",
        "CLIP_URL_BAOYU_FETCH_TIMEOUT_SECS": "60",
    }

    config = resolve_config(
        cli_overrides={"output_dir": str(tmp_path / "from-cli")},
        environ=env,
        config_path=config_path,
    )

    assert config.output_dir == str(tmp_path / "from-cli")
    assert config.default_save == "path"
    assert config.default_format == "json"
    assert config.download_media == "always"
    assert config.baoyu_fetch_timeout_secs == 60


def test_resolve_config_uses_sources_directory_by_default():
    config = resolve_config(environ={}, config_path=None)
    assert config.output_dir == "/Users/vamlevord/KnowledgeBase/raw/sources"
