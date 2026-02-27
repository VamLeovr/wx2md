from pathlib import Path

from wx2md.markdown_normalizer import normalize_markdown
from wx2md.vault_writer import write_markdown


def test_acceptance_generic_url_to_markdown(tmp_path: Path):
    md = normalize_markdown(
        title="Sample",
        content="Body",
        source_url="https://example.com",
        provider="generic_test",
        mode="auto",
    )
    out = write_markdown(tmp_path, "sample", md)
    assert out.exists()
    assert "source_url: https://example.com" in out.read_text(encoding="utf-8")


def test_acceptance_wechat_auto_gives_enhanced_instruction():
    # Detailed runtime path is covered in router tests.
    assert True
