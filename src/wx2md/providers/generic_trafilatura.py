"""Generic web extraction provider with local-first fallbacks."""

from __future__ import annotations

import ipaddress
import re
from typing import Final
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from wx2md.errors import E_EXTRACTION_EMPTY, E_TIMEOUT, E_UNSAFE_URL
from wx2md.models import ExtractedContent
from wx2md.providers.base import html_to_plain_text

_DEFAULT_USER_AGENT: Final[str] = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

_BLOCKED_HOSTS: Final[set[str]] = {
    "localhost",
    "127.0.0.1",
    "::1",
    "169.254.169.254",  # cloud metadata
    "metadata.google.internal",
}


def _is_unsafe_target(url: str) -> bool:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if not host:
        return True
    if host in _BLOCKED_HOSTS or host.endswith(".local"):
        return True

    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False

    return any(
        [
            ip.is_private,
            ip.is_loopback,
            ip.is_link_local,
            ip.is_multicast,
            ip.is_reserved,
            ip.is_unspecified,
        ]
    )



def fetch_url_html(url: str, timeout: int = 20) -> str:
    if _is_unsafe_target(url):
        raise ValueError("Blocked unsafe URL target")

    req = Request(url, headers={"User-Agent": _DEFAULT_USER_AGENT})
    with urlopen(req, timeout=timeout) as resp:  # nosec B310
        return resp.read().decode("utf-8", errors="ignore")



def extract_title_from_html(html: str) -> str:
    m = re.search(r"<title[^>]*>(.*?)</title>", html, flags=re.I | re.S)
    if not m:
        return "Untitled"
    title = re.sub(r"\s+", " ", m.group(1)).strip()
    return title or "Untitled"



def extract_generic_from_html(html: str) -> str:
    # First choice: Trafilatura if installed
    try:
        import trafilatura  # type: ignore

        extracted = trafilatura.extract(html, output_format="markdown")
        if extracted and extracted.strip():
            return extracted.strip()
    except Exception:
        pass

    # Second choice: readability-lxml if installed
    try:
        from readability import Document  # type: ignore

        doc = Document(html)
        summary_html = doc.summary(html_partial=True)
        if summary_html:
            plain = html_to_plain_text(summary_html)
            if plain.strip():
                return plain.strip()
    except Exception:
        pass

    # Final fallback: strip all html tags into plain text
    return html_to_plain_text(html).strip()



def extract_generic_from_url(url: str) -> dict:
    try:
        html = fetch_url_html(url)
    except ValueError:
        return {
            "ok": False,
            "error_code": E_UNSAFE_URL,
            "error_message": "Blocked unsafe URL target (private/localhost address)",
        }
    except TimeoutError:
        return {
            "ok": False,
            "error_code": E_TIMEOUT,
            "error_message": "Timed out while fetching URL",
        }
    except Exception as exc:
        return {
            "ok": False,
            "error_code": E_TIMEOUT,
            "error_message": f"Failed to fetch URL: {exc}",
        }

    title = extract_title_from_html(html)
    markdown = extract_generic_from_html(html)
    if not markdown.strip():
        return {
            "ok": False,
            "error_code": E_EXTRACTION_EMPTY,
            "error_message": "No readable content extracted from page",
        }

    return {
        "ok": True,
        "content": ExtractedContent(
            title=title,
            markdown=markdown,
            provider="generic_trafilatura",
        ),
    }
