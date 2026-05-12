"""Adapter for the web-access CDP proxy."""

from __future__ import annotations

import json
from pathlib import Path
import shlex
from typing import Any
from urllib.parse import urlencode, urljoin
from urllib.request import Request, urlopen

from wx2md.config import env_truthy_compat
from wx2md.errors import E_BROWSER_NOT_AVAILABLE, E_ENHANCED_MODE_FAILED
from wx2md.models import ExtractedContent
from wx2md.providers.generic_trafilatura import extract_generic_from_html
from wx2md.quality import evaluate_markdown_quality


DEFAULT_WEB_ACCESS_URL = "http://127.0.0.1:3456"
DEFAULT_WEB_ACCESS_CHECK_DEPS = (
    Path.home() / ".codex" / "skills" / "web-access" / "scripts" / "check-deps.sh"
)

WECHAT_MARKDOWN_EXPRESSION = """
(() => {
  const container = document.querySelector('#js_content') || document.querySelector('.rich_media_content');
  const title = (
    document.querySelector('h1')?.innerText ||
    document.querySelector('.rich_media_title')?.innerText ||
    document.querySelector('meta[property="og:title"]')?.content ||
    document.querySelector('meta[name="twitter:title"]')?.content ||
    document.title ||
    'Untitled'
  ).trim();
  if (!container) {
    return { title, markdown: (document.body?.innerText || '').trim() };
  }

  const parts = [];
  const walk = (node) => {
    if (node.nodeType === Node.TEXT_NODE) {
      const text = (node.textContent || '').trim();
      if (text) parts.push(text);
      return;
    }
    if (node.nodeType !== Node.ELEMENT_NODE) return;
    if (node.tagName === 'IMG') {
      const src = node.getAttribute('data-src') || node.getAttribute('src');
      if (src) parts.push(`![image](${src})`);
      return;
    }
    for (const child of node.childNodes) walk(child);
  };
  walk(container);
  return { title, markdown: parts.join('\\n\\n') };
})()
""".strip()

GENERIC_HTML_EXPRESSION = """
(() => {
  const title = (document.querySelector('title')?.innerText || document.title || 'Untitled').trim();
  const root = document.querySelector('article, main, [role="main"]') || document.body;
  return {
    title,
    html: root ? root.outerHTML : '',
    text: root ? (root.innerText || '').trim() : '',
  };
})()
""".strip()


def web_access_setup_hint() -> str:
    return (
        "Start Google Chrome, open chrome://inspect/#remote-debugging, enable "
        "'Allow remote debugging for this browser instance', then run "
        f"`bash {shlex.quote(str(DEFAULT_WEB_ACCESS_CHECK_DEPS))}`"
    )


def _request_json(
    base_url: str,
    path: str,
    method: str = "GET",
    query: dict[str, str] | None = None,
    body: str | None = None,
    timeout: int = 10,
) -> Any:
    url = urljoin(f"{base_url.rstrip('/')}/", path.lstrip("/"))
    if query:
        url = f"{url}?{urlencode(query)}"
    data = body.encode("utf-8") if body is not None else None
    request = Request(url, data=data, method=method)
    if body is not None:
        request.add_header("Content-Type", "text/plain; charset=utf-8")
    with urlopen(request, timeout=timeout) as response:  # nosec B310
        return json.loads(response.read().decode("utf-8"))


def web_access_health(proxy_url: str = DEFAULT_WEB_ACCESS_URL) -> dict:
    if env_truthy_compat("DISABLE_WEB_ACCESS"):
        return {
            "ok": False,
            "error_code": E_BROWSER_NOT_AVAILABLE,
            "error_message": "web-access is disabled by CLIP_URL_DISABLE_WEB_ACCESS / WX2MD_DISABLE_WEB_ACCESS",
            "browser_backend": "web_access",
            "engine_used": "web_access",
            "next_action": "Unset the disable flag to re-enable web-access",
        }

    try:
        payload = _request_json(proxy_url, "/health")
    except Exception as exc:
        return {
            "ok": False,
            "error_code": E_BROWSER_NOT_AVAILABLE,
            "error_message": f"web-access proxy unavailable at {proxy_url}: {exc}",
            "browser_backend": "web_access",
            "engine_used": "web_access",
            "next_action": web_access_setup_hint(),
        }

    if not payload.get("connected"):
        return {
            "ok": False,
            "error_code": E_BROWSER_NOT_AVAILABLE,
            "error_message": "web-access proxy is running but not connected to a Chrome remote debugging session",
            "browser_backend": "web_access",
            "engine_used": "web_access",
            "next_action": web_access_setup_hint(),
        }

    return {"ok": True, "payload": payload}


def extract_with_web_access(
    url: str,
    url_type: str = "generic_web",
    proxy_url: str = DEFAULT_WEB_ACCESS_URL,
) -> dict:
    health = web_access_health(proxy_url=proxy_url)
    if not health.get("ok"):
        return health

    target_id: str | None = None
    try:
        created = _request_json(proxy_url, "/new", query={"url": url})
        target_id = created.get("targetId")
        if not target_id:
            raise RuntimeError("web-access /new did not return a targetId")

        if url_type == "wechat_mp":
            extracted = _request_json(
                proxy_url,
                "/eval",
                method="POST",
                query={"target": target_id},
                body=WECHAT_MARKDOWN_EXPRESSION,
            ).get("value")
            title = (extracted or {}).get("title") or "Untitled"
            markdown = (extracted or {}).get("markdown") or ""
        else:
            _request_json(proxy_url, "/scroll", query={"target": target_id, "direction": "bottom"})
            extracted = _request_json(
                proxy_url,
                "/eval",
                method="POST",
                query={"target": target_id},
                body=GENERIC_HTML_EXPRESSION,
            ).get("value")
            title = (extracted or {}).get("title") or "Untitled"
            html = (extracted or {}).get("html") or ""
            markdown = extract_generic_from_html(html) if html else (extracted or {}).get("text") or ""

        is_valid, reason = evaluate_markdown_quality(title, markdown, url_type=url_type)
        if not is_valid:
            return {
                "ok": False,
                "error_code": E_ENHANCED_MODE_FAILED,
                "error_message": f"web-access quality gate failed: {reason}",
                "browser_backend": "web_access",
                "engine_used": "web_access",
            }

        return {
            "ok": True,
            "content": ExtractedContent(
                title=title,
                markdown=markdown,
                provider=f"web_access:{url_type}",
                engine="web_access",
                browser_backend="web_access",
                metadata={"proxy_url": proxy_url, "url_type": url_type},
            ),
            "engine_used": "web_access",
            "browser_backend": "web_access",
        }
    except Exception as exc:
        return {
            "ok": False,
            "error_code": E_ENHANCED_MODE_FAILED,
            "error_message": f"web-access extraction failed: {exc}",
            "browser_backend": "web_access",
            "engine_used": "web_access",
        }
    finally:
        if target_id:
            try:
                _request_json(proxy_url, "/close", query={"target": target_id})
            except Exception:
                pass
