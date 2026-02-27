# Stage 9 Security Scan Report

Date: 2026-02-27
Project: wx2md

## Scope

- `src/wx2md/**/*.py`
- `tests/**/*.py`
- CLI + provider routing paths
- MCP wrapper schema

## Automated Checks

1. Dangerous API pattern grep
- Pattern set: `eval`, `exec`, `subprocess`, `os.system`, `pickle.loads`, `yaml.load`, `shell=True`, `verify=False`
- Result: no matches in source code

2. Build sanity
- Command: `PYTHONPYCACHEPREFIX=/tmp/wx2md_pycache PYTHONPATH=src .venv/bin/python -m compileall -q src`
- Result: `BUILD_OK`

3. Test suite
- Command: `PYTHONPATH=src .venv/bin/python -m pytest`
- Result: `22 passed`

4. SSRF/private-target guard validation
- Command: `PYTHONPATH=src .venv/bin/python -m wx2md clip-url 'http://127.0.0.1/admin' --mode auto --out /tmp/wx2md_out`
- Result: blocked with `E_UNSAFE_URL`

## Security Findings and Actions

### Fixed

1. Private-network URL access not blocked in generic provider
- Risk: model/tool calls could access localhost/private metadata endpoints in MCP usage
- Action: added `_is_unsafe_target()` guard in `generic_trafilatura.py`
- Outcome: private/loopback/link-local/reserved hosts are rejected with `E_UNSAFE_URL`

2. MCP tool exposed writable output path parameter
- Risk: tool caller could redirect writes outside intended vault path
- Action: removed `out` from MCP input schema and `call_clip_url` path override
- Outcome: MCP path writes now use default service output directory

## Residual Risks

1. URL hostname validation is heuristic (does not resolve DNS to IP before allow/deny)
- Current behavior blocks explicit local/private hosts and obvious metadata endpoints.
- Future hardening could add DNS resolution with anti-rebinding safeguards.

2. `enhanced` mode requires local browser profile/session
- Operational risk, not direct vulnerability; documented in `docs/ops/wechat-enhanced-mode.md`.

## Recommendation

- Security baseline is acceptable for MVP self-use and controlled local deployment.
- For broader MCP deployment, add DNS-resolved IP allow/deny and explicit host allowlist option.
