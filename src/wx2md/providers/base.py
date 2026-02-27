"""Provider shared helpers."""

from __future__ import annotations

from html import unescape
from html.parser import HTMLParser


class _PlainTextHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._parts: list[str] = []

    def handle_data(self, data: str) -> None:
        text = data.strip()
        if text:
            self._parts.append(text)

    def text(self) -> str:
        return "\n\n".join(self._parts)



def html_to_plain_text(html: str) -> str:
    parser = _PlainTextHTMLParser()
    parser.feed(unescape(html))
    return parser.text()
