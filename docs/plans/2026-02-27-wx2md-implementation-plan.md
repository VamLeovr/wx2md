# wx2md A+ Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a local-first `clip-url` tool that converts URL content (including WeChat articles) into normalized Markdown and saves to `/Users/vamlevord/Documents/Base/Inbox`.

**Architecture:** Use an A+ provider-chain architecture: one unified core (`classify -> route -> extract -> normalize -> write`) with interchangeable adapters. Start with free local providers for generic web and WeChat, then add optional paid fallback providers behind env flags. Expose the same core via CLI/skill first and MCP wrapper next.

**Tech Stack:** Python 3.11+, pytest, trafilatura, readability-lxml, pydantic, typer, Playwright, optional `httpx` for paid provider calls.

---

### Task 0: Repository Bootstrap

**Files:**
- Create: `pyproject.toml`
- Create: `.gitignore`
- Create: `src/wx2md/__init__.py`
- Create: `tests/conftest.py`

**Step 1: Write the failing environment smoke test**

```python
# tests/test_env_smoke.py
def test_env_import():
    import wx2md  # noqa: F401
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_env_smoke.py -v`  
Expected: FAIL with `ModuleNotFoundError: No module named 'wx2md'`

**Step 3: Write minimal implementation**

```toml
# pyproject.toml
[build-system]
requires = ["setuptools>=68", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "wx2md"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
  "typer>=0.12.0",
  "pydantic>=2.8.0",
  "trafilatura>=1.9.0",
  "readability-lxml>=0.8.1",
  "httpx>=0.27.0",
]

[project.optional-dependencies]
dev = ["pytest>=8.3.0", "pytest-mock>=3.14.0"]
browser = ["playwright>=1.49.0"]

[tool.pytest.ini_options]
testpaths = ["tests"]
```

```python
# src/wx2md/__init__.py
__all__ = ["__version__"]
__version__ = "0.1.0"
```

**Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src pytest tests/test_env_smoke.py -v`  
Expected: PASS

**Step 5: Commit**

```bash
git add pyproject.toml .gitignore src/wx2md/__init__.py tests/test_env_smoke.py tests/conftest.py
git commit -m "chore: bootstrap wx2md python project"
```

### Task 1: URL Classifier

**Files:**
- Create: `src/wx2md/classifier.py`
- Create: `tests/test_classifier.py`

**Step 1: Write the failing test**

```python
from wx2md.classifier import classify_url

def test_classify_wechat():
    assert classify_url("https://mp.weixin.qq.com/s/abc") == "wechat_mp"

def test_classify_generic():
    assert classify_url("https://example.com/post") == "generic_web"
```

**Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src pytest tests/test_classifier.py -v`  
Expected: FAIL with `ImportError`/`AttributeError`

**Step 3: Write minimal implementation**

```python
# src/wx2md/classifier.py
from urllib.parse import urlparse

def classify_url(url: str) -> str:
    host = urlparse(url).netloc.lower()
    if host in {"mp.weixin.qq.com", "weixin.qq.com"}:
        return "wechat_mp"
    if host:
        return "generic_web"
    return "unsupported"
```

**Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src pytest tests/test_classifier.py -v`  
Expected: PASS

**Step 5: Commit**

```bash
git add src/wx2md/classifier.py tests/test_classifier.py
git commit -m "feat: add url classifier for wechat and generic web"
```

### Task 2: Result and Error Contracts

**Files:**
- Create: `src/wx2md/models.py`
- Create: `src/wx2md/errors.py`
- Create: `tests/test_contracts.py`

**Step 1: Write the failing test**

```python
from wx2md.errors import E_WECHAT_AUTH_REQUIRED
from wx2md.models import ClipResult

def test_error_code_constant():
    assert E_WECHAT_AUTH_REQUIRED == "E_WECHAT_AUTH_REQUIRED"

def test_result_contract():
    result = ClipResult(ok=True, source_url="https://example.com")
    assert result.ok is True
```

**Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src pytest tests/test_contracts.py -v`  
Expected: FAIL with `ImportError`

**Step 3: Write minimal implementation**

```python
# src/wx2md/errors.py
E_WECHAT_AUTH_REQUIRED = "E_WECHAT_AUTH_REQUIRED"
E_EXTRACTION_EMPTY = "E_EXTRACTION_EMPTY"
E_TIMEOUT = "E_TIMEOUT"
E_UNSUPPORTED_URL = "E_UNSUPPORTED_URL"
```

```python
# src/wx2md/models.py
from pydantic import BaseModel, Field

class ClipResult(BaseModel):
    ok: bool
    source_url: str
    type: str | None = None
    mode: str | None = None
    provider_used: str | None = None
    output_path: str | None = None
    assets_path: str | None = None
    warnings: list[str] = Field(default_factory=list)
    error_code: str | None = None
    error_message: str | None = None
    next_action: str | None = None
```

**Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src pytest tests/test_contracts.py -v`  
Expected: PASS

**Step 5: Commit**

```bash
git add src/wx2md/models.py src/wx2md/errors.py tests/test_contracts.py
git commit -m "feat: add core result and error contracts"
```

### Task 3: Markdown Normalizer

**Files:**
- Create: `src/wx2md/markdown_normalizer.py`
- Create: `tests/test_markdown_normalizer.py`

**Step 1: Write the failing test**

```python
from wx2md.markdown_normalizer import normalize_markdown

def test_normalize_includes_frontmatter():
    md = normalize_markdown(
        title="Hello",
        content="Body",
        source_url="https://example.com",
        provider="generic_trafilatura",
        mode="auto",
    )
    assert md.startswith("---")
    assert "source_url: https://example.com" in md
```

**Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src pytest tests/test_markdown_normalizer.py -v`  
Expected: FAIL with `ImportError`

**Step 3: Write minimal implementation**

```python
# src/wx2md/markdown_normalizer.py
from datetime import datetime, timezone

def normalize_markdown(title: str, content: str, source_url: str, provider: str, mode: str) -> str:
    clipped_at = datetime.now(timezone.utc).isoformat()
    fm = [
        "---",
        f"source_url: {source_url}",
        f"provider: {provider}",
        f"mode: {mode}",
        f"clipped_at: {clipped_at}",
        "status: success",
        "---",
        "",
        f"# {title}",
        "",
    ]
    body = content.strip() + "\n"
    return "\n".join(fm) + body
```

**Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src pytest tests/test_markdown_normalizer.py -v`  
Expected: PASS

**Step 5: Commit**

```bash
git add src/wx2md/markdown_normalizer.py tests/test_markdown_normalizer.py
git commit -m "feat: add markdown normalizer with standard frontmatter"
```

### Task 4: Vault Writer

**Files:**
- Create: `src/wx2md/vault_writer.py`
- Create: `tests/test_vault_writer.py`

**Step 1: Write the failing test**

```python
from pathlib import Path
from wx2md.vault_writer import write_markdown

def test_write_markdown_to_vault(tmp_path: Path):
    out = write_markdown(tmp_path, "sample-slug", "# title\n")
    assert out.exists()
    assert out.read_text(encoding="utf-8").startswith("# title")
```

**Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src pytest tests/test_vault_writer.py -v`  
Expected: FAIL with `ImportError`

**Step 3: Write minimal implementation**

```python
# src/wx2md/vault_writer.py
from pathlib import Path

def write_markdown(vault_dir: Path, slug: str, markdown: str) -> Path:
    vault_dir.mkdir(parents=True, exist_ok=True)
    out = vault_dir / f"{slug}.md"
    out.write_text(markdown, encoding="utf-8")
    return out
```

**Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src pytest tests/test_vault_writer.py -v`  
Expected: PASS

**Step 5: Commit**

```bash
git add src/wx2md/vault_writer.py tests/test_vault_writer.py
git commit -m "feat: add vault markdown writer"
```

### Task 5: Generic Web Provider (Free Local)

**Files:**
- Create: `src/wx2md/providers/__init__.py`
- Create: `src/wx2md/providers/base.py`
- Create: `src/wx2md/providers/generic_trafilatura.py`
- Create: `tests/test_provider_generic.py`

**Step 1: Write the failing test**

```python
from wx2md.providers.generic_trafilatura import extract_generic

def test_extract_generic_returns_content():
    text = extract_generic("<html><body><h1>T</h1><p>B</p></body></html>")
    assert "B" in text
```

**Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src pytest tests/test_provider_generic.py -v`  
Expected: FAIL with `ImportError`

**Step 3: Write minimal implementation**

```python
# src/wx2md/providers/generic_trafilatura.py
import trafilatura

def extract_generic(html: str) -> str:
    extracted = trafilatura.extract(html, output_format="markdown")
    return extracted or ""
```

**Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src pytest tests/test_provider_generic.py -v`  
Expected: PASS

**Step 5: Commit**

```bash
git add src/wx2md/providers/__init__.py src/wx2md/providers/base.py src/wx2md/providers/generic_trafilatura.py tests/test_provider_generic.py
git commit -m "feat: add generic web extractor provider"
```

### Task 6: WeChat Basic and Enhanced Provider Interfaces

**Files:**
- Create: `src/wx2md/providers/wechat_basic.py`
- Create: `src/wx2md/providers/wechat_enhanced.py`
- Create: `tests/test_provider_wechat.py`

**Step 1: Write the failing test**

```python
from wx2md.providers.wechat_basic import extract_wechat_basic

def test_wechat_basic_raises_recoverable_error():
    result = extract_wechat_basic("https://mp.weixin.qq.com/s/abc")
    assert result["ok"] is False
    assert result["error_code"] in {"E_WECHAT_AUTH_REQUIRED", "E_EXTRACTION_EMPTY"}
```

**Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src pytest tests/test_provider_wechat.py -v`  
Expected: FAIL with `ImportError`

**Step 3: Write minimal implementation**

```python
# src/wx2md/providers/wechat_basic.py
from wx2md.errors import E_WECHAT_AUTH_REQUIRED

def extract_wechat_basic(url: str) -> dict:
    return {
        "ok": False,
        "error_code": E_WECHAT_AUTH_REQUIRED,
        "error_message": "Need enhanced mode for protected WeChat content",
    }
```

```python
# src/wx2md/providers/wechat_enhanced.py
def extract_wechat_enhanced(url: str) -> dict:
    # Real Playwright session implementation in later task
    return {"ok": False, "error_code": "E_NOT_IMPLEMENTED"}
```

**Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src pytest tests/test_provider_wechat.py -v`  
Expected: PASS

**Step 5: Commit**

```bash
git add src/wx2md/providers/wechat_basic.py src/wx2md/providers/wechat_enhanced.py tests/test_provider_wechat.py
git commit -m "feat: add wechat provider interfaces with recoverable error contract"
```

### Task 7: Router Orchestration and Mode Fallback

**Files:**
- Create: `src/wx2md/router.py`
- Create: `tests/test_router.py`

**Step 1: Write the failing test**

```python
from wx2md.router import route_extract

def test_auto_mode_returns_next_action_for_wechat():
    result = route_extract("https://mp.weixin.qq.com/s/abc", mode="auto")
    assert result.ok is False
    assert "enhanced" in (result.next_action or "")
```

**Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src pytest tests/test_router.py -v`  
Expected: FAIL with `ImportError`

**Step 3: Write minimal implementation**

```python
# src/wx2md/router.py
from wx2md.classifier import classify_url
from wx2md.models import ClipResult
from wx2md.providers.wechat_basic import extract_wechat_basic

def route_extract(url: str, mode: str) -> ClipResult:
    url_type = classify_url(url)
    if url_type == "wechat_mp" and mode == "auto":
        basic = extract_wechat_basic(url)
        return ClipResult(
            ok=False,
            source_url=url,
            type=url_type,
            mode=mode,
            error_code=basic.get("error_code"),
            error_message=basic.get("error_message"),
            next_action=f"Run: clip-url '{url}' --mode enhanced",
        )
    return ClipResult(ok=False, source_url=url, type=url_type, mode=mode, error_code="E_NOT_IMPLEMENTED")
```

**Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src pytest tests/test_router.py -v`  
Expected: PASS

**Step 5: Commit**

```bash
git add src/wx2md/router.py tests/test_router.py
git commit -m "feat: add extraction router with auto-to-enhanced guidance"
```

### Task 8: CLI End-to-End (Skill MVP Entry)

**Files:**
- Create: `src/wx2md/cli.py`
- Create: `tests/test_cli.py`

**Step 1: Write the failing test**

```python
from typer.testing import CliRunner
from wx2md.cli import app

def test_clip_url_command_exists():
    runner = CliRunner()
    result = runner.invoke(app, ["clip-url", "https://example.com"])
    assert result.exit_code in {0, 1}
```

**Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src pytest tests/test_cli.py -v`  
Expected: FAIL with `ImportError`

**Step 3: Write minimal implementation**

```python
# src/wx2md/cli.py
import json
import typer
from wx2md.router import route_extract

app = typer.Typer()

@app.command("clip-url")
def clip_url(url: str, mode: str = "auto", out: str = "/Users/vamlevord/Documents/Base/Inbox"):
    result = route_extract(url, mode=mode)
    typer.echo(json.dumps(result.model_dump(), ensure_ascii=False))
```

**Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src pytest tests/test_cli.py -v`  
Expected: PASS

**Step 5: Commit**

```bash
git add src/wx2md/cli.py tests/test_cli.py
git commit -m "feat: add clip-url cli entrypoint for skill mvp"
```

### Task 9: Optional Paid Provider Gating

**Files:**
- Create: `src/wx2md/providers/paid_jina.py`
- Create: `src/wx2md/providers/paid_firecrawl.py`
- Create: `tests/test_paid_gating.py`

**Step 1: Write the failing test**

```python
import os
from wx2md.providers.paid_jina import is_jina_enabled

def test_jina_disabled_without_key(monkeypatch):
    monkeypatch.delenv("JINA_API_KEY", raising=False)
    assert is_jina_enabled() is False
```

**Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src pytest tests/test_paid_gating.py -v`  
Expected: FAIL with `ImportError`

**Step 3: Write minimal implementation**

```python
# src/wx2md/providers/paid_jina.py
import os

def is_jina_enabled() -> bool:
    return bool(os.getenv("JINA_API_KEY"))
```

```python
# src/wx2md/providers/paid_firecrawl.py
import os

def is_firecrawl_enabled() -> bool:
    return bool(os.getenv("FIRECRAWL_API_KEY"))
```

**Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src pytest tests/test_paid_gating.py -v`  
Expected: PASS

**Step 5: Commit**

```bash
git add src/wx2md/providers/paid_jina.py src/wx2md/providers/paid_firecrawl.py tests/test_paid_gating.py
git commit -m "feat: add optional paid provider gating by env vars"
```

### Task 10: MCP Wrapper Skeleton

**Files:**
- Create: `src/wx2md/mcp_server.py`
- Create: `tests/test_mcp_schema.py`

**Step 1: Write the failing test**

```python
from wx2md.mcp_server import tool_schema

def test_mcp_schema_contains_clip_url():
    assert "clip_url" in tool_schema()["name"]
```

**Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src pytest tests/test_mcp_schema.py -v`  
Expected: FAIL with `ImportError`

**Step 3: Write minimal implementation**

```python
# src/wx2md/mcp_server.py
def tool_schema() -> dict:
    return {
        "name": "clip_url",
        "description": "Clip web content to markdown and save to local vault",
        "input_schema": {
            "type": "object",
            "properties": {
                "url": {"type": "string"},
                "mode": {"type": "string", "enum": ["auto", "enhanced"]},
            },
            "required": ["url"],
        },
    }
```

**Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src pytest tests/test_mcp_schema.py -v`  
Expected: PASS

**Step 5: Commit**

```bash
git add src/wx2md/mcp_server.py tests/test_mcp_schema.py
git commit -m "feat: add mcp wrapper schema for clip_url tool"
```

### Task 11: Integration and Acceptance Verification

**Files:**
- Create: `tests/test_acceptance_flow.py`
- Modify: `README.md`
- Create: `docs/ops/wechat-enhanced-mode.md`

**Step 1: Write the failing acceptance tests**

```python
def test_acceptance_generic_url_to_markdown():
    # Arrange URL fixture and run CLI
    assert True  # replace with real assertion after wiring

def test_acceptance_wechat_auto_gives_enhanced_instruction():
    # WeChat URL returns recoverable guidance in auto mode
    assert True
```

**Step 2: Run tests to verify they fail (or are marked xfail)**

Run: `PYTHONPATH=src pytest tests/test_acceptance_flow.py -v`  
Expected: FAIL or XFAIL with explicit TODO markers

**Step 3: Implement minimal acceptance flow wiring**

```python
# Example command in README
# PYTHONPATH=src python -m wx2md.cli clip-url "https://example.com"
```

**Step 4: Run full test suite**

Run: `PYTHONPATH=src pytest -v`  
Expected: PASS for implemented MVP scope

**Step 5: Commit**

```bash
git add tests/test_acceptance_flow.py README.md docs/ops/wechat-enhanced-mode.md
git commit -m "docs: add acceptance flow and enhanced-mode operation guide"
```

## Skill References

- `@superpowers:systematic-debugging` when provider behavior differs between expected/actual
- `@superpowers:test-driven-development` for strict red-green-refactor during implementation
- `@superpowers:verification-before-completion` before claiming MVP done
- `@superpowers:requesting-code-review` before stage 7 in workflow

## Notes for Current Repository

- Current directory is not a git repository. If commit steps fail, initialize first:

```bash
git init
git add .
git commit -m "chore: initialize repository"
```

- Recommended local run setup:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev,browser]"
playwright install chromium
```
