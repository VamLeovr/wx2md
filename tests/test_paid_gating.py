from wx2md.providers.paid_firecrawl import is_firecrawl_enabled
from wx2md.providers.paid_jina import is_jina_enabled


def test_jina_disabled_without_key(monkeypatch):
    monkeypatch.delenv("JINA_API_KEY", raising=False)
    assert is_jina_enabled() is False


def test_firecrawl_disabled_without_key(monkeypatch):
    monkeypatch.delenv("FIRECRAWL_API_KEY", raising=False)
    assert is_firecrawl_enabled() is False
