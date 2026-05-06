import json
from pathlib import Path

from wx2md.config import AppConfig
from wx2md.history import ClipHistoryEntry, append_history_entry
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
        config=AppConfig(output_dir=str(tmp_path / "inbox"), history_path=str(tmp_path / "history.jsonl")),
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
        config=AppConfig(output_dir=str(tmp_path / "inbox"), history_path=str(tmp_path / "history.jsonl")),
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
        config=AppConfig(output_dir=str(inbox), history_path=str(tmp_path / "history.jsonl")),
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
        config=AppConfig(output_dir=str(tmp_path / "ignored"), history_path=str(tmp_path / "history.jsonl")),
    )

    assert result["ok"] is True
    assert result["output_path"] is not None
    assert Path(result["output_path"]).exists()
    assert Path(result["output_path"]).parent == target


def test_clip_url_records_history_for_successful_saved_clip(monkeypatch, tmp_path: Path):
    history_path = tmp_path / "state" / "history.jsonl"
    inbox = tmp_path / "vault"
    monkeypatch.setattr(
        "wx2md.service.route_extract",
        lambda *args, **kwargs: ExtractedContent(title="Example", markdown="Body", provider="generic_test"),
    )

    result = clip_url(
        "https://example.com/path#fragment",
        save="inbox",
        config=AppConfig(output_dir=str(inbox), history_path=str(history_path)),
    )

    assert result["ok"] is True
    assert history_path.exists()
    entries = [json.loads(line) for line in history_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert entries[-1]["source_url"] == "https://example.com/path#fragment"
    assert entries[-1]["normalized_url"] == "https://example.com/path"
    assert entries[-1]["output_path"] == result["output_path"]
    assert entries[-1]["clipped_at"]


def test_clip_url_reuses_existing_history_for_inbox(monkeypatch, tmp_path: Path):
    inbox = tmp_path / "vault"
    output = inbox / "existing.md"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("# Existing\n", encoding="utf-8")
    history_path = tmp_path / "state" / "history.jsonl"
    append_history_entry(
        history_path,
        ClipHistoryEntry(
            source_url="https://example.com/article",
            normalized_url="https://example.com/article",
            output_path=str(output),
            type="generic_web",
            mode="auto",
            capture="auto",
            adapter="auto",
            provider_used="generic_test",
            engine_used="baoyu_fetch",
        ),
    )
    monkeypatch.setattr(
        "wx2md.service.route_extract",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("route_extract should not run on dedup hit")),
    )

    result = clip_url(
        "https://example.com/article",
        save="inbox",
        config=AppConfig(output_dir=str(inbox), history_path=str(history_path)),
    )

    assert result["ok"] is True
    assert result["dedup_hit"] is True
    assert result["output_path"] == str(output)
    assert any("Reused existing clip from history" in warning for warning in result["warnings"])


def test_clip_url_reuses_history_for_markdown_without_writing(monkeypatch, tmp_path: Path):
    output = tmp_path / "vault" / "existing.md"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("---\nsource_url: https://example.com/article\n---\n\n# Existing\n", encoding="utf-8")
    history_path = tmp_path / "state" / "history.jsonl"
    append_history_entry(
        history_path,
        ClipHistoryEntry(
            source_url="https://example.com/article",
            normalized_url="https://example.com/article",
            output_path=str(output),
            type="generic_web",
            mode="auto",
            capture="auto",
            adapter="auto",
            provider_used="generic_test",
            engine_used="baoyu_fetch",
        ),
    )
    monkeypatch.setattr(
        "wx2md.service.route_extract",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("route_extract should not run on dedup hit")),
    )

    result = clip_url(
        "https://example.com/article",
        save="none",
        response_format="markdown",
        config=AppConfig(output_dir=str(tmp_path / "ignored"), history_path=str(history_path)),
    )

    assert result["ok"] is True
    assert result["dedup_hit"] is True
    assert "# Existing" in result["markdown"]


def test_clip_url_does_not_reuse_history_for_explicit_path_save(monkeypatch, tmp_path: Path):
    existing = tmp_path / "vault" / "existing.md"
    existing.parent.mkdir(parents=True, exist_ok=True)
    existing.write_text("# Existing\n", encoding="utf-8")
    history_path = tmp_path / "state" / "history.jsonl"
    append_history_entry(
        history_path,
        ClipHistoryEntry(
            source_url="https://example.com/article",
            normalized_url="https://example.com/article",
            output_path=str(existing),
            type="generic_web",
            mode="auto",
            capture="auto",
            adapter="auto",
            provider_used="generic_test",
            engine_used="baoyu_fetch",
        ),
    )

    calls = {"count": 0}

    def fake_route_extract(*args, **kwargs):
        calls["count"] += 1
        return ExtractedContent(title="Fresh", markdown="Body", provider="generic_test")

    monkeypatch.setattr("wx2md.service.route_extract", fake_route_extract)

    result = clip_url(
        "https://example.com/article",
        save="path",
        out_dir=str(tmp_path / "custom"),
        config=AppConfig(output_dir=str(tmp_path / "ignored"), history_path=str(history_path)),
    )

    assert result["ok"] is True
    assert result["dedup_hit"] is False
    assert calls["count"] == 1
