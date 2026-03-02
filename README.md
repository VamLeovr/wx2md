# wx2md

Lightweight local-first URL clipper:

- Input: URL (supports generic web + WeChat official account links)
- Output: normalized Markdown
- Save path (default): `/Users/vamlevord/Documents/Base/Inbox`

## Core Features

- Unified command: `wx2md <URL>` (legacy `clip-url <URL>` still supported)
- Shortcut script: `./wxclip <URL>`
- WeChat dual mode:
  - `auto`: zero-login first (`wechat_basic` -> headless browser fallback)
  - `enhanced`: browser-session fallback
- Generic web extraction fast path:
  - first tries Markdown content negotiation (`Accept: text/markdown`)
  - uses negotiated Markdown directly when supported by the target (`generic_markdown_negotiated`)
  - otherwise prefers `defuddle` CLI when available
  - falls back to local `trafilatura/readability` pipeline when unavailable
- Optional paid fallback switches (env-gated):
  - `JINA_API_KEY`
  - `FIRECRAWL_API_KEY`
- Local safety hardening:
  - blocks localhost/private targets for generic fetch path (`E_UNSAFE_URL`)
  - blocks DNS-rebinding/private-resolution targets for generic fetch path

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
pip install pytest pytest-mock
```

Optional (enhanced WeChat mode):

```bash
pip install playwright
playwright install chromium
```

Optional (better generic web extraction):

```bash
npm install -g defuddle-cli
```

## CLI Usage

Simplest (recommended):

```bash
./wxclip "https://example.com"
```

Installed entrypoint (also simple):

```bash
.venv/bin/wx2md "https://example.com"
```

Legacy-compatible invocation:

```bash
PYTHONPATH=src .venv/bin/python -m wx2md "https://example.com"
```

Set output directory:

```bash
./wxclip "https://example.com" --out /tmp/wx2md_out
```

WeChat auto mode:

```bash
./wxclip "https://mp.weixin.qq.com/s/xxxxx" --mode auto
```

WeChat enhanced mode:

```bash
./wxclip "https://mp.weixin.qq.com/s/xxxxx" --mode enhanced --bootstrap-session
```

## Return Payload

`wx2md`/`wxclip` prints JSON:

```json
{
  "ok": true,
  "source_url": "https://example.com",
  "type": "generic_web",
  "mode": "auto",
  "provider_used": "generic_defuddle",
  "output_path": "/Users/vamlevord/Documents/Base/Inbox/2026-02-27-0900-example.md",
  "error_code": null,
  "error_message": null,
  "next_action": null
}
```

## Error Codes

- `E_UNSUPPORTED_URL`: unsupported URL format
- `E_TIMEOUT`: fetch timeout/network failure
- `E_EXTRACTION_EMPTY`: no meaningful content extracted
- `E_WECHAT_AUTH_REQUIRED`: WeChat page blocked in auto mode and needs enhanced mode
- `E_BROWSER_NOT_AVAILABLE`: Playwright missing for enhanced mode
- `E_ENHANCED_MODE_FAILED`: enhanced extraction failed
- `E_UNSAFE_URL`: blocked private/localhost target

## Tests

```bash
PYTHONPATH=src .venv/bin/python -m pytest
```

Current baseline: `29 passed`

## Project Docs

- Design: `docs/plans/2026-02-27-wx2md-design.md`
- Implementation plan: `docs/plans/2026-02-27-wx2md-implementation-plan.md`
- Security scan: `docs/reports/2026-02-27-security-scan.md`
- WeChat enhanced ops: `docs/ops/wechat-enhanced-mode.md`
- Workflow state: `docs/workflow-state.json`
