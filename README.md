# clip-url Beta

`clip-url` 是当前 `wx2md` 仓库收口出来的本地私有 Beta：一个 CLI-first、单人工作流优先的 URL 裁剪工具。

- 对外产品名：`clip-url`
- 仓库名与包名：`wx2md`
- 兼容命令：`wx2md <url>`
- 默认落盘目录：`/Users/vamlevord/KnowledgeBase/raw/sources`

本阶段只承诺这些 Beta 能力：

- 公开通用网页抓取
- 公开 X 帖子抓取
- Markdown 归一化输出
- 本地 Vault 写入
- 结构化错误与 `next_action`

以下能力保留但不作为本阶段 Beta 承诺：

- WeChat 路径
- `web-access` 浏览器交互增强
- 媒体本地化下载

## 安装

推荐本地安装流程：

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
pip install pytest pytest-mock
```

如果想直接做一键初始化，可以运行：

```bash
./bootstrap-local-beta.sh
```

如果你直接在仓库里临时跑模块而还没重新 `pip install -e .`，可以用：

```bash
PYTHONPATH=src .venv/bin/python -m wx2md <url>
```

## 外部依赖

### `baoyu-fetch`

`clip-url` 会优先尝试调用 vendored `baoyu-fetch`：

```bash
cd ~/.codex/skills/baoyu-url-to-markdown/scripts/vendor/baoyu-fetch
npm install
```

如果本机有 `bun`，会直接用 `bun`；否则会退回 `npx -y bun ...`。

### `web-access`

`web-access` 本轮不是 Beta 验收能力，但仍保留为可选集成。当前默认地址：

```text
http://127.0.0.1:3456
```

健康检查不会主动启动浏览器，也不会主动触发授权；只会被动探测当前代理是否在线。

## CLI 用法

主入口保持不变：

```bash
clip-url "https://example.com"
wx2md "https://example.com"
```

新增的 Beta 产品命令：

```bash
clip-url doctor
clip-url config init
clip-url config show
clip-url history
```

常见抓取命令：

```bash
clip-url "https://example.com"
clip-url "https://x.com/realhoimusk/status/2039885622643704139"
clip-url "https://example.com" --format markdown --save none
clip-url "https://example.com" --save path --out /tmp/clip-url-out
clip-url "https://example.com/app" --capture interactive
clip-url "https://www.youtube.com/watch?v=abc" --adapter youtube
```

兼容参数仍然保留：

- `--mode auto|enhanced`
- `--capture auto|interactive`
- `--adapter auto|wechat|x|youtube|hn|generic`
- `--save inbox|path|none`
- `--format json|markdown`
- `--download-media ask|always|never`

保存语义现在固定为：

- `save=none`：绝不落盘
- `save=inbox`：写入配置中的 `output_dir`
- `save=path`：必须显式提供 `--out`

`download_media` 当前只保留产品接口，不会做真实媒体本地化；当值不是 `never` 时，结果里会追加 warning。

## 配置

配置文件路径固定为：

```text
~/.config/clip-url/config.toml
```

初始化默认配置：

```bash
clip-url config init
```

查看当前生效配置：

```bash
clip-url config show
```

支持字段：

```toml
output_dir = "/Users/vamlevord/KnowledgeBase/raw/sources"
history_path = "/Users/vamlevord/.local/state/clip-url/history.jsonl"
default_save = "inbox"
default_format = "json"
download_media = "never"
baoyu_fetch_cmd = ""
baoyu_fetch_timeout_secs = 45
interactive_timeout_secs = 900
browser_backend = "web_access"
web_access_url = "http://127.0.0.1:3456"
profile_dir = ""
```

优先级固定为：

```text
CLI > CLIP_URL_* env > WX2MD_* env > config.toml > built-in defaults
```

文档推荐统一使用 `CLIP_URL_*`，但现有 `WX2MD_*` 仍兼容。如果两者同时存在，`CLIP_URL_*` 优先。

## 本地去重

`clip-url` 现在会把成功落盘的结果追加到本地 history 文件：

```text
~/.local/state/clip-url/history.jsonl
```

默认行为很克制：

- 只记录成功且已经落盘的抓取
- 只在非交互模式下尝试复用历史结果
- `save=path` 不会自动复用，仍按你的显式输出目录重跑
- 如果命中已有结果，会直接复用原 markdown 文件并返回 `dedup_hit: true`

历史记录的“可视化”当前通过 Markdown 报告视图实现，不需要 GUI：

```bash
clip-url history
clip-url history --limit 50
clip-url history --format json
```

`clip-url history` 默认直接输出 Markdown 报告，适合：

- 在终端直接浏览
- 重定向成文件：`clip-url history > history-report.md`
- 落进 Obsidian / Vault 做归档

## doctor

`clip-url doctor` 是被动检查，不会：

- 自动启动浏览器
- 自动触发 Chrome 授权
- 自动写入配置文件

当前检查项：

- Python 包和 CLI 入口
- `output_dir` 可写性
- `generic_local` 依赖可用性
- `baoyu-fetch` skill 是否存在
- vendored `node_modules` 是否存在
- `baoyu-fetch --help` runtime probe
- `web-access` 脚本是否存在
- `web_access_url` 健康状态

状态与退出码：

- `OK`
- `WARN`
- `FAIL`

```text
0 = 全部 OK
1 = 有 WARN，但没有 FAIL
2 = 有 FAIL
```

## 输出契约

默认 CLI 输出是 JSON，包含统一结果 envelope。成功结果示例：

```json
{
  "ok": true,
  "source_url": "https://example.com",
  "type": "generic_web",
  "mode": "auto",
  "capture": "auto",
  "adapter": "auto",
  "provider_used": "baoyu_fetch:generic",
  "engine_used": "baoyu_fetch",
  "browser_backend": null,
  "interaction_required": false,
  "output_path": "/Users/vamlevord/KnowledgeBase/raw/sources/2026-04-08-0900-example-domain.md",
  "assets_path": null,
  "warnings": [],
  "error_code": null,
  "error_message": null,
  "next_action": null,
  "download_media": "never",
  "response_format": "json"
}
```

失败时固定保证：

- 不写空 markdown
- 不写脏 frontmatter
- 不创建空 assets 目录
- 返回结构化 `error_code / error_message / next_action`

当前常见错误码：

- `E_OUTPUT_PATH_REQUIRED`
- `E_OUTPUT_WRITE_FAILED`
- `E_CONFIG_INVALID`
- `E_EXTERNAL_TOOL_NOT_AVAILABLE`
- `E_INTERACTION_REQUIRED`
- `E_TIMEOUT`
- `E_EXTRACTION_EMPTY`
- `E_BROWSER_NOT_AVAILABLE`
- `E_UNSUPPORTED_URL`

## 当前限制

- `web-access` 还没有被正式产品化；它当前只作为可选集成保留，下一阶段再处理稳定性、实例选择、IPv4/IPv6、授权弹窗和重连竞态。
- WeChat 路径代码仍在，但不纳入本阶段 Beta 承诺。
- `download_media` 仍是占位接口，不做真实媒体落盘。
- CLI / MCP 共享同一核心 service，但本阶段 MCP schema 没有继续扩容。

## 测试

在当前仓库里，已验证：

```bash
PYTHONPATH=src .venv/bin/python -m pytest
```

当前基线：

```text
66 passed
```

还做过两条实际 smoke check：

- `PYTHONPATH=src .venv/bin/python -m wx2md doctor`
- `PYTHONPATH=src .venv/bin/python -m wx2md 'https://example.com' --save none --format markdown`

## 下一阶段

下一阶段围绕 `web-access` 收口，不在本轮 Beta 里继续扩：

- 把当前本机 patch 收回到可版本化、可维护的位置
- 增加 `clip-url browser check`
- 增加 `clip-url browser reset`
- 固化 Chrome 实例选择与 profile 策略
- 固化 IPv4/IPv6 loopback 处理
- 固化授权弹窗与重连竞态处理
- 增加浏览器交互 smoke tests
