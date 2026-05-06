# Project Conventions For `wx2md` / `clip-url`

## Product Identity

- Product name: `clip-url`
- Repo and package name: `wx2md`
- Primary CLI: `clip-url "<url>"`
- Compatible CLI: `wx2md "<url>"`
- Repo path: `/Users/vamlevord/Developer/wx2md`

## Current Product Shape

- Treat this repo as a **local private beta URL clipping tool**.
- The center of gravity is:
  - public webpage reading
  - URL to markdown conversion
  - local vault/inbox writing
  - structured JSON result contract
  - local history and dedup reuse
- The core orchestration entrypoint is `src/wx2md/service.py`.
- The CLI entrypoint is `src/wx2md/cli.py`.
- Routing logic lives in `src/wx2md/router.py` and `src/wx2md/planner.py`.

## Stable Capability Boundary

- Stable enough to treat as first-class:
  - public generic web pages
  - public X posts
  - markdown normalization
  - local vault/inbox write flow
  - doctor/config/history commands
  - local clip history and dedup reuse
- Present in code and useful in some cases:
  - `baoyu-fetch` adapter
  - `web-access` adapter
  - WeChat provider paths
- Product promise should stay conservative:
  - do not describe WeChat extraction as a fully stable beta guarantee
  - do not describe `web-access` as a fully productized browser subsystem
  - do not describe media localization as complete

## WeChat Path Status

- WeChat paths exist in `src/wx2md/router.py`, `src/wx2md/providers/wechat_basic.py`, and `src/wx2md/providers/wechat_enhanced.py`.
- Current routing for `wechat_mp`:
  - `auto`: `wechat_basic` -> `web_access` -> `wechat_auto_browser`
  - `interactive`: `web_access` -> `wechat_enhanced`
- This means the repo has a real WeChat extraction path.
- This also means failures against anti-bot walls are still expected in practice.
- When an agent is handling a WeChat task, it should treat `clip-url` as the first local tool to inspect and try, while keeping expectations conservative and reading the current README before claiming support level.

## External Engine Positioning

- `baoyu-fetch` is the main external extraction engine for generic/X/YouTube/HN flows.
- `generic_local` is the local fallback path.
- `web-access` is an optional browser backend integration.
- When working in this repo, prefer extending the orchestration contract around these integrations over inventing a fresh scraping path.

## Commands To Use

- Run tests:
  - `PYTHONPATH=src .venv/bin/python -m pytest`
- Quick quiet test run:
  - `PYTHONPATH=src .venv/bin/python -m pytest -q`
- Doctor:
  - `PYTHONPATH=src .venv/bin/python -m wx2md doctor`
- Show config:
  - `PYTHONPATH=src .venv/bin/python -m wx2md config show`
- History report:
  - `PYTHONPATH=src .venv/bin/python -m wx2md history`
- Local bootstrap:
  - `./bootstrap-local-beta.sh`

## Editing Guidance

- Keep `clip-url` CLI-first.
- Keep MCP thin and shared with the same core service.
- Prefer small product-facing improvements over broad new integration layers.
- Preserve the current contract style:
  - structured `ok/error_code/error_message/next_action`
  - stable markdown normalization
  - failure paths that avoid dirty files
- If adding tests that touch clip history, isolate `CLIP_URL_HISTORY_PATH` so repo tests do not pollute the real user history.

## Before Claiming Support

- Read `README.md`.
- Verify behavior with tests or a small smoke command.
- Use concrete wording about support level:
  - stable beta path for public pages
  - code path exists for WeChat
  - browser-assisted paths are available with environment-dependent reliability
