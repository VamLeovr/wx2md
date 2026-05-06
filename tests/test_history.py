import json
from pathlib import Path

from wx2md.history import ClipHistoryEntry, append_history_entry, load_history_entries, render_history_json, render_history_markdown


def test_load_history_entries_returns_most_recent_first(tmp_path: Path):
    history_path = tmp_path / "history.jsonl"
    append_history_entry(
        history_path,
        ClipHistoryEntry(
            source_url="https://example.com/one",
            normalized_url="https://example.com/one",
            output_path=str(tmp_path / "one.md"),
            title="One",
        ),
    )
    append_history_entry(
        history_path,
        ClipHistoryEntry(
            source_url="https://example.com/two",
            normalized_url="https://example.com/two",
            output_path=str(tmp_path / "two.md"),
            title="Two",
        ),
    )

    entries = load_history_entries(history_path, limit=1)

    assert len(entries) == 1
    assert entries[0].title == "Two"


def test_render_history_markdown_contains_summary_and_table(tmp_path: Path):
    history_path = tmp_path / "history.jsonl"
    output_path = tmp_path / "out.md"
    output_path.write_text("# Example\n", encoding="utf-8")
    entries = [
        ClipHistoryEntry(
            source_url="https://example.com/article",
            normalized_url="https://example.com/article",
            output_path=str(output_path),
            clipped_at="2026-04-08T17:00:00+00:00",
            title="Example Article",
            type="generic_web",
            engine_used="baoyu_fetch",
        )
    ]

    markdown = render_history_markdown(entries, history_path, limit=20)

    assert "# Clip History Report" in markdown
    assert "## Recent Clips" in markdown
    assert "| Time | Title | Type | Engine | URL |" in markdown
    assert "Example Article" in markdown
    assert "## Output Files" in markdown


def test_render_history_json_contains_entries(tmp_path: Path):
    history_path = tmp_path / "history.jsonl"
    entries = [
        ClipHistoryEntry(
            source_url="https://example.com/article",
            normalized_url="https://example.com/article",
            output_path=str(tmp_path / "out.md"),
            title="Example Article",
        )
    ]

    payload = render_history_json(entries, history_path, limit=10)

    assert payload["ok"] is True
    assert payload["entries_shown"] == 1
    assert payload["entries"][0]["title"] == "Example Article"
