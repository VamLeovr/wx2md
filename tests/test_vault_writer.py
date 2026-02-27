from pathlib import Path

from wx2md.vault_writer import write_markdown


def test_write_markdown_to_vault(tmp_path: Path):
    out = write_markdown(tmp_path, "sample-slug", "# title\n")
    assert out.exists()
    assert out.read_text(encoding="utf-8").startswith("# title")


def test_write_markdown_generates_new_file_on_collision(tmp_path: Path):
    first = write_markdown(tmp_path, "same-slug", "# first\n")
    second = write_markdown(tmp_path, "same-slug", "# second\n")

    assert first.exists()
    assert second.exists()
    assert first != second
    assert second.name == "same-slug-1.md"
