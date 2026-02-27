"""Enhanced WeChat extraction via persistent Playwright session."""

from __future__ import annotations

from pathlib import Path

from wx2md.errors import E_BROWSER_NOT_AVAILABLE, E_ENHANCED_MODE_FAILED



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
            browser = p.chromium.launch_persistent_context(str(profile), headless=True)
            page = browser.new_page()
            page.goto(url, wait_until="domcontentloaded", timeout=30000)

            title = "Untitled"
            try:
                title = page.locator("h1").first.inner_text(timeout=3000).strip() or page.title()
            except Exception:
                title = page.title() or "Untitled"

            markdown = ""
            for selector in ["#img-content", "article", ".rich_media_content", "body"]:
                try:
                    text = page.locator(selector).first.inner_text(timeout=4000).strip()
                except Exception:
                    text = ""
                if text and len(text) > 80:
                    markdown = text
                    break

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
