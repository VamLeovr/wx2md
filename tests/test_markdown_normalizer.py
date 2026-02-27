from wx2md.markdown_normalizer import normalize_markdown


def test_normalize_includes_frontmatter():
    md = normalize_markdown(
        title="Hello",
        content="Body text",
        source_url="https://example.com",
        provider="generic_trafilatura",
        mode="auto",
    )
    assert md.startswith("---")
    assert "source_url: https://example.com" in md
    assert "provider: generic_trafilatura" in md
    assert "# Hello" in md
