from typing import Optional

from wx2md.providers.wechat_basic import (
    analyze_wechat_basic_result,
    extract_wechat_basic,
    extract_wechat_title_from_html,
)
from wx2md.providers.wechat_enhanced import _extract_title


def test_wechat_basic_raises_recoverable_error_on_empty_content():
    result = analyze_wechat_basic_result(url="https://mp.weixin.qq.com/s/abc", title="", markdown="")
    assert result["ok"] is False
    assert result["error_code"] in {"E_WECHAT_AUTH_REQUIRED", "E_EXTRACTION_EMPTY"}


def test_wechat_basic_rejects_script_heavy_noise_page():
    noisy_markdown = """
    try{document.getElementsByTagName('html').item(0).style.webkitTextSizeAdjust='100%'}catch(e){}
    window.logs = { pagetime: {} };
    var WX_BJ_REPORT = window.WX_BJ_REPORT || {};
    _.BadJs = { onError: function(e) { console.error(e); } };
    """.strip()

    result = analyze_wechat_basic_result(
        url="https://mp.weixin.qq.com/s/abc123",
        title="Untitled",
        markdown=noisy_markdown,
    )
    assert result["ok"] is False
    assert result["error_code"] == "E_WECHAT_AUTH_REQUIRED"


def test_extract_wechat_title_from_h1_before_document_title():
    html = """
    <html>
      <head><title>Untitled</title></head>
      <body>
        <h1>韩国国民成长基金的一些观察</h1>
      </body>
    </html>
    """

    assert extract_wechat_title_from_html(html) == "韩国国民成长基金的一些观察"


def test_extract_wechat_title_from_rich_media_title():
    html = """
    <html>
      <head><title>Fallback Shell Title</title></head>
      <body>
        <div class="rich_media_title">真正的文章标题</div>
      </body>
    </html>
    """

    assert extract_wechat_title_from_html(html) == "真正的文章标题"


def test_extract_wechat_title_strips_inline_html():
    html = """
    <html>
      <head><title>Untitled</title></head>
      <body>
        <h1><span class="js_title_inner">韩国学习笔记：从国民成长基金到韩国全民炒股</span></h1>
      </body>
    </html>
    """

    assert extract_wechat_title_from_html(html) == "韩国学习笔记：从国民成长基金到韩国全民炒股"


def test_extract_wechat_basic_prefers_wechat_title_nodes(monkeypatch):
    html = """
    <html>
      <head><title>Untitled</title></head>
      <body>
        <h1>真正的文章标题</h1>
      </body>
    </html>
    """
    monkeypatch.setattr("wx2md.providers.wechat_basic.fetch_url_html", lambda url: html)
    monkeypatch.setattr("wx2md.providers.wechat_basic.extract_generic_from_html", lambda html: "正文" * 80)

    result = extract_wechat_basic("https://mp.weixin.qq.com/s/abc")

    assert result["ok"] is True
    assert result["title"] == "真正的文章标题"


class _FakeLocator:
    def __init__(self, text: Optional[str] = None, should_raise: bool = False):
        self._text = text
        self._should_raise = should_raise
        self.first = self

    def inner_text(self, timeout=3000):
        if self._should_raise:
            raise RuntimeError("missing")
        return self._text


class _FakePage:
    def __init__(self):
        self._title = "Shell Title"

    def locator(self, selector: str):
        if selector == "h1":
            return _FakeLocator(should_raise=True)
        if selector == ".rich_media_title":
            return _FakeLocator(text="真正的文章标题")
        raise AssertionError(selector)

    def title(self):
        return self._title


def test_extract_title_prefers_rich_media_title_when_h1_missing():
    page = _FakePage()

    assert _extract_title(page) == "真正的文章标题"
