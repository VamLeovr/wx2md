# wx2md A+ 方案设计文档

## 1. 背景与目标

目标是开发一个轻量本地工具，在 Claudian 中可调用：

- 输入：任意网页 URL（重点支持微信公众号链接）
- 输出：结构化 Markdown
- 落盘：`/Users/vamlevord/Documents/Base/Inbox`

产品策略采用 A+ 路线：先复用成熟开源提取器快速交付，再通过统一核心壳保证后续可平滑升级到完整可扩展架构。

## 2. 约束与原则

- 优先级：稳定可用 > 功能丰富 > 形式完美
- 成本策略：免费开源优先，付费能力仅作为可选兜底
- 使用模式：先 skill MVP，再 MCP
- 微信公众号策略：双模式
  - `auto`：零登录尝试
  - `enhanced`：失败后引导登录增强模式（会话缓存）

## 3. 总体架构

### 3.1 统一入口

- CLI/skill 统一命令：
  - `clip-url <url> [--mode auto|enhanced] [--out /Users/vamlevord/Documents/Base/Inbox]`
- 后续 MCP 复用同一业务核心，避免重复实现。

### 3.2 核心组件

1. `URLClassifier`
- 识别 `wechat_mp`、`generic_web`、`unsupported`。

2. `ExtractorRouter`
- 根据 URL 类型路由到对应 provider 链。

3. `ProviderAdapters`
- WeChat Basic：现成公众号提取器（A+ 优先接入开源实现）
- WeChat Enhanced：Playwright 会话增强
- Generic：trafilatura/readability 路径
- Optional Paid：Jina/Firecrawl（仅配置 key 时启用）

4. `MarkdownNormalizer`
- 统一 frontmatter、标题、段落和图片链接规则。

5. `VaultWriter`
- 统一命名与目录策略，写入目标 Vault。

6. `RunLogger`
- 统一日志与结构化错误输出，便于定位问题。

## 4. 数据流与回退策略

### 4.1 主流程

1. 接收 URL 和 mode 参数
2. URL 分类
3. 进入提取 provider 链
4. 输出标准 Markdown 文本
5. 统一归一化
6. 写入 Vault
7. 返回结构化结果对象

### 4.2 微信公众号回退链

`auto` 模式：

1. WeChat Basic provider
2. 若失败，按错误码分流：
  - `anti_bot` / `empty_content` / `auth_required` -> 建议切到 `enhanced`
  - `timeout` -> 自动重试（最多 2 次）
3. 若仍失败，返回可执行提示，不写脏文件

`enhanced` 模式：

1. 加载/建立 Playwright 会话
2. 重试 WeChat 提取
3. 成功则继续归一化落盘
4. 失败返回结构化错误

### 4.3 普通网页回退链

1. trafilatura
2. fallback readability provider（可在后续迭代补全）
3. 全失败返回标准错误

### 4.4 付费兜底链（可选）

- 仅当存在 `JINA_API_KEY` 或 `FIRECRAWL_API_KEY` 时追加到链路末端。
- 默认不开启，保证无 key 也可运行。

## 5. 数据契约

### 5.1 结果对象

```json
{
  "ok": true,
  "source_url": "https://example.com",
  "type": "wechat_mp",
  "mode": "auto",
  "provider_used": "wechat_basic",
  "output_path": "/Users/vamlevord/Documents/Base/Inbox/2026-02-27-0900-sample.md",
  "assets_path": "/Users/vamlevord/Documents/Base/Inbox/assets/2026-02-27-0900-sample",
  "warnings": []
}
```

### 5.2 错误对象

```json
{
  "ok": false,
  "source_url": "https://mp.weixin.qq.com/s/xxxx",
  "error_code": "E_WECHAT_AUTH_REQUIRED",
  "error_message": "Detected anti-bot challenge for WeChat article.",
  "next_action": "Run with --mode enhanced to enable browser session fallback."
}
```

### 5.3 Markdown frontmatter

至少包含：

- `source_url`
- `provider`
- `clipped_at`
- `mode`
- `status`

## 6. 文件命名与存储策略

- 输出目录：`/Users/vamlevord/Documents/Base/Inbox`
- 文件名：`YYYY-MM-DD-HHMM-<slug>.md`
- 资源目录：`assets/<same-slug>/`
- 禁止写入空 markdown 文件

## 7. 测试策略

### 7.1 单元测试

- URL 分类
- frontmatter 生成
- 文件命名规则
- 错误码映射

### 7.2 集成测试

- 普通网页至少 2 个公开 URL
- 微信公众号样例：
  - `auto` 模式失败时需返回可恢复提示
  - `enhanced` 模式可完成转写落盘

### 7.3 回归测试

- 同链接重复执行不产生脏文件
- 失败不写空文件

## 8. MVP 验收标准

必须满足：

1. `clip-url <url>` 可执行
2. 成功时落盘到指定 Vault 路径
3. 输出包含统一 frontmatter
4. 公众号失败时提示 `enhanced` 可执行路径
5. 普通网页默认可用
6. 无付费 key 也可运行

## 9. 非目标（MVP 不做）

- 批量队列
- 定时订阅
- GUI
- 多格式导出（pdf/docx）
- 多账号会话管理

## 10. 里程碑

1. Skill MVP（CLI + provider 链 + vault writer）
2. 稳定性强化（错误分类 + enhanced 体验）
3. MCP 封装（复用同一核心服务）
