# WeChat Title Extraction Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Make WeChat article title extraction consistent across `wechat_basic`, `wechat_enhanced`, and `web_access`, so valid article titles replace `Untitled` whenever WeChat page structure exposes them.

**Architecture:** Introduce a shared WeChat-specific title extraction policy with a fixed fallback order. Reuse that policy from raw HTML parsing and browser/DOM paths, while keeping generic webpage title extraction unchanged.

**Tech Stack:** Python 3.9+, pytest, existing `wx2md` provider layer, lightweight HTML parsing helpers already present in the repo.

---

### Task 1: Lock the bug down with failing WeChat title tests

**Files:**
- Modify: `tests/test_provider_wechat.py`
- Modify: `tests/test_provider_web_access.py`
- Test: `tests/test_provider_wechat.py`
- Test: `tests/test_provider_web_access.py`

**Step 1: Write the failing raw HTML title test**

Add a test in `tests/test_provider_wechat.py` for a WeChat-like HTML document where:

- `<title>` is empty or generic
- `<h1>` contains the real article title

Use a focused test name such as:

```python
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
```

**Step 2: Run the test to verify it fails**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m pytest tests/test_provider_wechat.py -q
```

Expected:

- FAIL because the helper does not exist yet

**Step 3: Write the failing rich_media_title fallback test**

Add a second test in `tests/test_provider_wechat.py`:

```python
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
```

**Step 4: Run only the new WeChat tests**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m pytest tests/test_provider_wechat.py -q
```

Expected:

- FAIL with missing helper or wrong title selection

**Step 5: Write the failing web_access DOM title priority test**

Add a test in `tests/test_provider_web_access.py` asserting that the WeChat DOM extraction script prefers article title nodes over `document.title`.

A practical version here is to assert against the generated expression text:

```python
def test_wechat_web_access_expression_checks_rich_media_title():
    assert ".rich_media_title" in WECHAT_MARKDOWN_EXPRESSION
```

Also assert that the expression still references `h1`.

**Step 6: Run the web_access test to verify failure**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m pytest tests/test_provider_web_access.py -q
```

Expected:

- FAIL because the current expression does not include `.rich_media_title`

**Step 7: Commit only after all new tests fail for the expected reasons**

Do not commit yet. The purpose of this task is the RED phase only.

---

### Task 2: Add shared WeChat title extraction helpers

**Files:**
- Modify: `src/wx2md/providers/wechat_basic.py`
- Test: `tests/test_provider_wechat.py`

**Step 1: Add minimal shared helper(s) in `src/wx2md/providers/wechat_basic.py`**

Implement a small raw HTML helper with this exact priority order:

1. `<h1>`
2. `.rich_media_title`
3. `meta[property="og:title"]`
4. `meta[name="twitter:title"]`
5. `<title>`
6. `Untitled`

Use small regex-based extraction consistent with current code style, for example:

```python
def extract_wechat_title_from_html(html: str) -> str:
    ...
```

Keep it minimal. Do not add a large parser dependency.

**Step 2: Re-run the WeChat provider tests**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m pytest tests/test_provider_wechat.py -q
```

Expected:

- PASS for the new helper tests
- Existing WeChat tests still pass

**Step 3: Refactor only if needed**

If there is duplication between title extraction patterns, extract a tiny helper such as:

```python
def _first_non_empty_match(html: str, patterns: list[str]) -> str | None:
    ...
```

Keep the helper local to the provider module unless reuse clearly requires a separate file.

**Step 4: Commit**

```bash
git add src/wx2md/providers/wechat_basic.py tests/test_provider_wechat.py
git commit -m "feat: add shared WeChat HTML title extraction"
```

---

### Task 3: Wire `wechat_basic` to the WeChat-specific title helper

**Files:**
- Modify: `src/wx2md/providers/wechat_basic.py`
- Test: `tests/test_provider_wechat.py`

**Step 1: Write a failing integration-style test for `extract_wechat_basic` title selection**

Patch `fetch_url_html` and `extract_generic_from_html` inside a test so `extract_wechat_basic()` receives:

- valid article HTML with `h1`
- enough body markdown to pass the quality threshold

Example test shape:

```python
def test_extract_wechat_basic_prefers_wechat_title_nodes(monkeypatch):
    html = "<html>...</html>"
    monkeypatch.setattr("wx2md.providers.wechat_basic.fetch_url_html", lambda url: html)
    monkeypatch.setattr("wx2md.providers.wechat_basic.extract_generic_from_html", lambda html: "正文" * 80)

    result = extract_wechat_basic("https://mp.weixin.qq.com/s/abc")

    assert result["ok"] is True
    assert result["title"] == "真正的文章标题"
```

**Step 2: Run the targeted test to verify failure**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m pytest tests/test_provider_wechat.py -q
```

Expected:

- FAIL because `extract_wechat_basic()` still uses generic `<title>` extraction

**Step 3: Replace generic title extraction call**

In `extract_wechat_basic()`, replace:

```python
title = extract_title_from_html(html)
```

with:

```python
title = extract_wechat_title_from_html(html)
```

Also remove the now-unused `extract_title_from_html` import if it becomes dead.

**Step 4: Re-run the WeChat provider tests**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m pytest tests/test_provider_wechat.py -q
```

Expected:

- PASS

**Step 5: Commit**

```bash
git add src/wx2md/providers/wechat_basic.py tests/test_provider_wechat.py
git commit -m "fix: use WeChat-specific title extraction in wechat_basic"
```

---

### Task 4: Align `wechat_enhanced` browser title extraction with the shared policy

**Files:**
- Modify: `src/wx2md/providers/wechat_enhanced.py`
- Test: `tests/test_provider_wechat.py`

**Step 1: Write a failing test for browser-side title priority**

Add a small unit-style test around a fake page object or extract the policy into a reusable browser helper first if that makes the test cleaner.

Target behavior:

- prefer `h1`
- then `.rich_media_title`
- then page title
- then `Untitled`

If you keep `_extract_title(page)`, test it through a page stub with:

- `locator("h1").first.inner_text(...)` raising
- a `.rich_media_title` lookup succeeding

**Step 2: Run the test to verify failure**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m pytest tests/test_provider_wechat.py -q
```

Expected:

- FAIL because `.rich_media_title` is not yet considered

**Step 3: Implement the minimal browser-side change**

Update `_extract_title(page)` to check:

1. `h1`
2. `.rich_media_title`
3. `page.title()`
4. `Untitled`

Keep exception handling tight and local.

**Step 4: Re-run the WeChat tests**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m pytest tests/test_provider_wechat.py -q
```

Expected:

- PASS

**Step 5: Commit**

```bash
git add src/wx2md/providers/wechat_enhanced.py tests/test_provider_wechat.py
git commit -m "fix: align enhanced WeChat title extraction"
```

---

### Task 5: Align `web_access` WeChat DOM extraction with the shared title order

**Files:**
- Modify: `src/wx2md/providers/web_access.py`
- Modify: `tests/test_provider_web_access.py`

**Step 1: Keep the failing expression test from Task 1**

Use the already-written test to drive the change.

**Step 2: Update `WECHAT_MARKDOWN_EXPRESSION`**

Change the JS title extraction from:

```javascript
document.querySelector('h1')?.innerText || document.title || 'Untitled'
```

to a WeChat-specific order that includes `.rich_media_title` before `document.title`.

Recommended minimal shape:

```javascript
const title =
  (
    document.querySelector('h1')?.innerText ||
    document.querySelector('.rich_media_title')?.innerText ||
    document.querySelector('meta[property="og:title"]')?.content ||
    document.querySelector('meta[name="twitter:title"]')?.content ||
    document.title ||
    'Untitled'
  ).trim();
```

**Step 3: Run the targeted web_access tests**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m pytest tests/test_provider_web_access.py -q
```

Expected:

- PASS

**Step 4: Commit**

```bash
git add src/wx2md/providers/web_access.py tests/test_provider_web_access.py
git commit -m "fix: align web_access WeChat title extraction"
```

---

### Task 6: Add end-to-end regression coverage for the original `Untitled` bug

**Files:**
- Modify: `tests/test_service.py`
- Modify: `tests/test_provider_wechat.py`

**Step 1: Write a regression test matching the reported bug shape**

Add a test that simulates:

- WeChat article URL
- body extracts successfully
- title shell path would have produced `Untitled`
- WeChat-specific title nodes produce a real title

Assert the provider result title is the article title, not `Untitled`.

**Step 2: Run targeted tests and verify failure if the regression is not already covered**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m pytest tests/test_provider_wechat.py tests/test_service.py -q
```

If the test already passes because earlier tasks solved it, keep it as the regression proof and continue.

**Step 3: Re-run all WeChat and web_access related tests**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m pytest tests/test_provider_wechat.py tests/test_provider_web_access.py tests/test_router.py tests/test_service.py -q
```

Expected:

- PASS

**Step 4: Commit**

```bash
git add tests/test_provider_wechat.py tests/test_provider_web_access.py tests/test_service.py
git commit -m "test: add WeChat title regression coverage"
```

---

### Task 7: Run full verification and update docs only if behavior examples changed

**Files:**
- Modify if needed: `README.md`

**Step 1: Run the full test suite**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m pytest
```

Expected:

- All tests pass

**Step 2: Run a real smoke clip against a WeChat article**

Run:

```bash
PYTHONPATH=src .venv/bin/python -m wx2md "https://mp.weixin.qq.com/s/pJHVQGmWsbyqqi29OZWiFQ"
```

Expected:

- `ok: true`
- `provider_used: wechat_basic` or another valid WeChat path
- title no longer lands as `Untitled`

**Step 3: Update docs only if needed**

If README examples or wording need to mention that WeChat title extraction was improved, make the smallest possible doc change.

**Step 4: Final commit**

```bash
git add README.md
git commit -m "docs: refresh WeChat title extraction notes"
```

Skip this commit if no docs changed in this task.
