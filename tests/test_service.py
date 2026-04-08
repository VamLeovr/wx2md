from pathlib import Path

from wx2md.config import AppConfig
from wx2md.models import ExtractedContent
from wx2md.service import clip_url


def test_clip_url_save_path_requires_out(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(
        "wx2md.service.route_extract",
        lambda *args, **kwargs: ExtractedContent(title="Example", markdown="Body", provider="generic_test"),
    )

    result = clip_url(
        "https://example.com",
        save="path",
        config=AppConfig(output_dir=str(tmp_path / "inbox")),
    )

    assert result["ok"] is False
    assert result["error_code"] == "E_OUTPUT_PATH_REQUIRED"
    assert not (tmp_path / "inbox").exists()


def test_clip_url_save_none_does_not_write(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(
        "wx2md.service.route_extract",
        lambda *args, **kwargs: ExtractedContent(title="Example", markdown="Body", provider="generic_test"),
    )

    result = clip_url(
        "https://example.com",
        save="none",
        config=AppConfig(output_dir=str(tmp_path / "inbox")),
    )

    assert result["ok"] is True
    assert result["output_path"] is None
    assert not (tmp_path / "inbox").exists()


def test_clip_url_save_inbox_writes_to_configured_output_dir(monkeypatch, tmp_path: Path):
    inbox = tmp_path / "vault"
    monkeypatch.setattr(
        "wx2md.service.route_extract",
        lambda *args, **kwargs: ExtractedContent(title="Example", markdown="Body", provider="generic_test"),
    )

    result = clip_url(
        "https://example.com",
        save="inbox",
        config=AppConfig(output_dir=str(inbox)),
    )

    assert result["ok"] is True
    assert result["output_path"] is not None
    assert Path(result["output_path"]).exists()
    assert Path(result["output_path"]).parent == inbox


def test_clip_url_save_path_writes_to_explicit_dir(monkeypatch, tmp_path: Path):
    target = tmp_path / "custom"
    monkeypatch.setattr(
        "wx2md.service.route_extract",
        lambda *args, **kwargs: ExtractedContent(title="Example", markdown="Body", provider="generic_test"),
    )

    result = clip_url(
        "https://example.com",
        save="path",
        out_dir=str(target),
        config=AppConfig(output_dir=str(tmp_path / "ignored")),
    )

    assert result["ok"] is True
    assert result["output_path"] is not None
    assert Path(result["output_path"]).exists()
    assert Path(result["output_path"]).parent == target
