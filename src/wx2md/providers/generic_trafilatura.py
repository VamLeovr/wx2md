"""Generic web extraction provider with local-first fallbacks."""

from __future__ import annotations

import os
import ipaddress
import re
import socket
import shutil
import subprocess
import tempfile
from contextlib import suppress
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
_DEFAULT_ACCEPT: Final[str] = (
    "text/markdown, text/html;q=0.9, application/xhtml+xml;q=0.8, */*;q=0.7"
)

_BLOCKED_HOSTS: Final[set[str]] = {
    "localhost",
    "127.0.0.1",
    "::1",
    "169.254.169.254",  # cloud metadata
    "metadata.google.internal",
    "metadata.googleusercontent.com",
}


def _is_unsafe_ip(ip: ipaddress._BaseAddress) -> bool:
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


def _host_resolves_to_unsafe_ip(host: str) -> bool:
    try:
        resolved = socket.getaddrinfo(host, None, socket.AF_UNSPEC, socket.SOCK_STREAM)
    except socket.gaierror:
        return False
    except Exception:
        return False

    for _family, _socktype, _proto, _canonname, sockaddr in resolved:
        try:
            ip = ipaddress.ip_address(sockaddr[0])
        except ValueError:
            continue
        if _is_unsafe_ip(ip):
            return True

    return False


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
        return _host_resolves_to_unsafe_ip(host)

    return _is_unsafe_ip(ip)



def fetch_url_response(url: str, timeout: int = 20) -> dict[str, str]:
    if _is_unsafe_target(url):
        raise ValueError("Blocked unsafe URL target")

    req = Request(
        url,
        headers={
            "User-Agent": _DEFAULT_USER_AGENT,
            "Accept": _DEFAULT_ACCEPT,
        },
    )
    with urlopen(req, timeout=timeout) as resp:  # nosec B310
        content_type = (resp.headers.get("Content-Type") or "").strip()
        preferred_charset = resp.headers.get_content_charset() or "utf-8"
        body_bytes = resp.read()

        try:
            body = body_bytes.decode(preferred_charset, errors="ignore")
        except LookupError:
            body = body_bytes.decode("utf-8", errors="ignore")

    return {
        "body": body,
        "content_type": content_type,
    }


def fetch_url_html(url: str, timeout: int = 20) -> str:
    response = fetch_url_response(url, timeout=timeout)
    return response["body"]



def extract_title_from_html(html: str) -> str:
    m = re.search(r"<title[^>]*>(.*?)</title>", html, flags=re.I | re.S)
    if not m:
        return "Untitled"
    title = re.sub(r"\s+", " ", m.group(1)).strip()
    return title or "Untitled"



def extract_title_from_markdown(markdown: str) -> str:
    lines = markdown.splitlines()
    index = 0

    while index < len(lines) and not lines[index].strip():
        index += 1

    if index < len(lines) and lines[index].strip() == "---":
        index += 1
        while index < len(lines):
            meta_line = lines[index].strip()
            if meta_line == "---":
                index += 1
                break

            title_match = re.match(r"^title\s*:\s*(.+)$", meta_line, flags=re.I)
            if title_match:
                title = title_match.group(1).strip().strip("'\"")
                if title:
                    return title
            index += 1

    for line in lines[index:]:
        text = line.strip()
        if not text:
            continue
        heading = re.match(r"^#{1,6}\s+(.+)$", text)
        if heading:
            return heading.group(1).strip() or "Untitled"
        return text[:120]
    return "Untitled"


def run_defuddle_markdown_from_html(html: str, timeout: int = 20) -> str | None:
    defuddle_bin = shutil.which("defuddle")
    if not defuddle_bin:
        return None

    temp_html_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".html", delete=False) as temp_file:
            temp_file.write(html)
            temp_html_path = temp_file.name

        proc = subprocess.run(
            [defuddle_bin, "parse", temp_html_path, "--md"],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    finally:
        if temp_html_path:
            with suppress(FileNotFoundError):
                os.unlink(temp_html_path)

    if proc.returncode != 0:
        return None

    markdown = (proc.stdout or "").strip()
    return markdown or None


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
    if _is_unsafe_target(url):
        return {
            "ok": False,
            "error_code": E_UNSAFE_URL,
            "error_message": "Blocked unsafe URL target (private/localhost address)",
        }

    try:
        response = fetch_url_response(url)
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

    html = response["body"]
    content_type = response.get("content_type", "").lower()
    if "text/markdown" in content_type and html.strip():
        markdown = html.strip()
        return {
            "ok": True,
            "content": ExtractedContent(
                title=extract_title_from_markdown(markdown),
                markdown=markdown,
                provider="generic_markdown_negotiated",
            ),
        }

    defuddle_markdown = run_defuddle_markdown_from_html(html)
    if defuddle_markdown and defuddle_markdown.strip():
        return {
            "ok": True,
            "content": ExtractedContent(
                title=extract_title_from_markdown(defuddle_markdown),
                markdown=defuddle_markdown,
                provider="generic_defuddle",
            ),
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
