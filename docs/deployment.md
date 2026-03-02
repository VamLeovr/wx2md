# wx2md Deployment & Integration Notes

## 1) Local Runtime (self-use)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

Optional for WeChat enhanced mode:

```bash
pip install playwright
playwright install chromium
```

Optional for better generic web extraction quality:

```bash
npm install -g defuddle-cli
```

## 2) Skill-style Integration

Use one-line wrapper command:

```bash
./wxclip "<URL>" --mode auto
```

Recommended policy:

- default `--mode auto`
- for WeChat URLs, `auto` now runs `wechat_basic` then headless browser fallback automatically
- if still `E_WECHAT_AUTH_REQUIRED`, retry with `--mode enhanced`
- for generic web URLs, automatically try Markdown content negotiation first (`Accept: text/markdown`)
- when negotiation returns `text/markdown`, consume it directly with provider `generic_markdown_negotiated`
- otherwise keep current fallback chain: `defuddle` first (if installed), then `trafilatura/readability`

## 3) MCP Integration (skeleton)

Use `src/wx2md/mcp_server.py`:

- Tool name: `clip_url`
- Input: `url`, optional `mode`
- Output: same JSON contract as CLI

Security note:

- MCP schema intentionally does not expose output directory override
- Generic fetch blocks private/local targets

## 4) Operational Guardrails

- Keep default vault path as single source of truth
- Do not run enhanced mode in unattended environments without profile control
- Track failures by `error_code` for retries and UX hints

## 5) Suggested Next Iteration

- Add one-click fallback strategy in service: auto -> enhanced optional prompt hook
- Add real MCP server transport wrapper around `tool_schema/call_clip_url`
