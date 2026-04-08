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


def test_normalize_strips_nested_frontmatter_and_duplicate_heading():
    md = normalize_markdown(
        title="Hello",
        content=(
            "---\n"
            "title: Hello\n"
            "siteName: Example\n"
            "---\n\n"
            "# Hello\n\n"
            "Body text\n"
        ),
        source_url="https://example.com",
        provider="baoyu_fetch:generic",
        mode="auto",
    )

    assert md.count("---") == 2
    assert md.count("# Hello") == 1
    assert "siteName: Example" not in md
    assert "Body text" in md


def test_normalize_demotes_extra_top_level_headings():
    md = normalize_markdown(
        title="Hello",
        content="Intro\n\n# Section\n\nBody text",
        source_url="https://example.com",
        provider="generic_trafilatura",
        mode="auto",
    )

    assert md.count("\n# ") == 1
    assert "## Section" in md
