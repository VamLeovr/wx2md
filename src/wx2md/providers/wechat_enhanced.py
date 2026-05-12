"""Enhanced and browser-based WeChat extraction providers."""

from __future__ import annotations

from pathlib import Path

from wx2md.errors import E_BROWSER_NOT_AVAILABLE, E_ENHANCED_MODE_FAILED


_DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)


def _extract_markdown_from_wechat_page(page) -> str:
    try:
        content = page.evaluate(
            """() => {
                const container = document.querySelector('#js_content') || document.querySelector('.rich_media_content');
                if (container) {
                    const elements = [];
                    const walk = (node) => {
                        if (node.tagName === 'IMG') {
                            const src = node.getAttribute('data-src') || node.getAttribute('src');
                            if (src) elements.push(`![image](${src})`);
                            return;
                        }
                        if (node.nodeType === 3) {
                            const text = (node.textContent || '').trim();
                            if (text) elements.push(text);
                            return;
                        }
                        if (node.nodeType === 1) {
                            for (const child of node.childNodes) walk(child);
                        }
                    };
                    walk(container);
                    return elements.join('\\n\\n');
                }

                const fallback = document.querySelector('#img-content')
                    || document.querySelector('article')
                    || document.querySelector('main')
                    || document.querySelector('body');
                return fallback ? (fallback.innerText || '').trim() : '';
            }"""
        )
    except Exception:
        content = ""

    return (content or "").strip()


def _extract_title(page) -> str:
    try:
        title = page.locator("h1").first.inner_text(timeout=3000).strip()
        if title:
            return title
    except Exception:
        pass

    try:
        title = page.locator(".rich_media_title").first.inner_text(timeout=3000).strip()
        if title:
            return title
    except Exception:
        pass

    return page.title() or "Untitled"


def bootstrap_wechat_session(profile_dir: str) -> dict:
    try:
        from playwright.sync_api import sync_playwright  # type: ignore
    except Exception:
        return {
            "ok": False,
            "error_code": E_BROWSER_NOT_AVAILABLE,
            "error_message": "Playwright not installed. Install with: pip install playwright && playwright install chromium",
        }

    profile = Path(profile_dir)
    profile.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch_persistent_context(str(profile), headless=False)
        page = browser.new_page()
        page.goto("https://mp.weixin.qq.com/", wait_until="domcontentloaded")
        print("Complete login in opened browser, then press Enter here to continue...")
        input()
        browser.close()

    return {"ok": True}


def extract_wechat_auto_browser(url: str) -> dict:
    """Auto-mode browser fallback without persistent session/login bootstrap."""
    try:
        from playwright.sync_api import TimeoutError as PlaywrightTimeoutError  # type: ignore
        from playwright.sync_api import sync_playwright  # type: ignore
    except Exception:
        return {
            "ok": False,
            "error_code": E_BROWSER_NOT_AVAILABLE,
            "error_message": "Playwright not installed. Install with: pip install playwright && playwright install chromium",
        }

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(user_agent=_DEFAULT_USER_AGENT)
            page = context.new_page()
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(2000)

            title = _extract_title(page)
            markdown = _extract_markdown_from_wechat_page(page)

            context.close()
            browser.close()
    except PlaywrightTimeoutError:
        return {
            "ok": False,
            "error_code": E_ENHANCED_MODE_FAILED,
            "error_message": "Timed out in auto browser fallback mode",
        }
    except Exception as exc:
        return {
            "ok": False,
            "error_code": E_ENHANCED_MODE_FAILED,
            "error_message": f"Auto browser fallback failed: {exc}",
        }

    if len(markdown) < 80:
        return {
            "ok": False,
            "error_code": E_ENHANCED_MODE_FAILED,
            "error_message": "Auto browser fallback could not extract readable WeChat content",
        }

    return {
        "ok": True,
        "title": title,
        "markdown": markdown,
        "provider": "wechat_auto_browser",
    }


def extract_wechat_enhanced(url: str, profile_dir: str, bootstrap_session: bool = False) -> dict:
    try:
        from playwright.sync_api import TimeoutError as PlaywrightTimeoutError  # type: ignore
        from playwright.sync_api import sync_playwright  # type: ignore
    except Exception:
        return {
            "ok": False,
            "error_code": E_BROWSER_NOT_AVAILABLE,
            "error_message": "Playwright not installed. Install with: pip install playwright && playwright install chromium",
        }

    if bootstrap_session:
        boot = bootstrap_wechat_session(profile_dir)
        if not boot.get("ok"):
            return boot

    profile = Path(profile_dir)
    profile.mkdir(parents=True, exist_ok=True)

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch_persistent_context(
                str(profile),
                headless=True,
                user_agent=_DEFAULT_USER_AGENT,
            )
            page = browser.new_page()
            page.goto(url, wait_until="domcontentloaded", timeout=30000)

            title = _extract_title(page)
            markdown = _extract_markdown_from_wechat_page(page)

            browser.close()
    except PlaywrightTimeoutError:
        return {
            "ok": False,
            "error_code": E_ENHANCED_MODE_FAILED,
            "error_message": "Timed out in enhanced browser mode",
        }
    except Exception as exc:
        return {
            "ok": False,
            "error_code": E_ENHANCED_MODE_FAILED,
            "error_message": f"Enhanced mode failed: {exc}",
        }

    if not markdown:
        return {
            "ok": False,
            "error_code": E_ENHANCED_MODE_FAILED,
            "error_message": "Enhanced mode could not extract readable WeChat content",
        }

    return {
        "ok": True,
        "title": title,
        "markdown": markdown,
        "provider": "wechat_enhanced",
    }
