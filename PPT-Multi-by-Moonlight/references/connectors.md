# 可选连接器与外部工具

> 结论：本 Skill 的核心流程**不依赖任何连接器**。2026-12 心理班会最终 8 页版是本地 PPTX（`python-pptx` 生成/修改 + Microsoft PowerPoint 实际渲染校对），**没有使用 Canva 连接器**。下列连接器只作为可选的前处理或导出通道；接入后会引入账号授权、联网、付费/额度与平台可用性依赖。

核对日期：2026-12-23。

## 1. 连接器对照

| 连接 | 适合做什么 | 接到流程哪一步 | 成本 / 限制 |
|---|---|---|---|
| **Canva（官方 MCP）** | 生成设计、套品牌模板、改文字/图片、读演讲者备注、导出 PPTX/PDF/PNG/MP4 | 视觉初稿或封面/图表素材；导出 PPTX 后回本地复核 | 远程 MCP 入口为 `https://api.canva.com/connect/v1/mcp`；需 OAuth；品牌模板与部分编辑受套餐/权限限制；导出前用 `get-export-formats` 确认格式与页码；导出后字体、母版与坐标需重测 |
| **WPS 365 AIPPT（金山办公）** | 主题或文档生成大纲 → 逐页 HTML 排版 → 导出 PPTX；含经典版（模板拼接）与专业版 V5（HTML 逐页排版） | 快速出初稿、中文排版、企业模板；拿到 `.pptx` 后必过本 Skill 的审计与渲染 | 需 WPS 365 企业/商业套餐或开放平台 API/SDK 开通；OAuth2 应用授权 `kso.aippt.readwrite`；页数多时耗时长；模板/商用素材受授权约束 |
| **稻壳儿（Docer）** | 金山办公旗下 Office 模板与内容平台；WPS AIPPT 的商用模板来源 | 作为 WPS AIPPT 内的模板/素材选择，而不是独立 Agent 连接器 | 未查到面向个人 Agent 的公开独立 MCP/API；需通过 WPS 产品/开放接口使用；模板授权以稻壳/WPS 条款为准 |
| **金山文档 Skill / kdocs-cli** | 金山文档 AI PPT 工具（主题生成 PPT、文档生成 PPT 两条链路）；文档与云空间读写 | 从主题或已有金山文档生成 PPT 初稿，下载后本地校对 | 需金山文档登录/授权与相应 AI PPT 权益；工具形态从 mcporter 迁到 kdocs-cli，按当前安装版本文档为准 |
| **美图设计室 `designkit-ppt-design`** | 已连接时做 PPT 设计、美化、排版/模板复刻、可编辑 PPTX 导出 | 视觉美化或模板复刻；导出后本地复核 | 需宿主连接器授权；表单驱动，缺必填素材会停；可能消耗额度/产生任务；素材版权与肖像/商标需用户确认 |
| **飞书 Slides（`lark-cli`）** | 在线幻灯片读写、协作与 revision 管理 | 需要在线协作/在线交付时；本地 PPTX 与在线稿分别说明状态 | 需要 `lark-cli` 登录与文档权限；在线版与本地导出后仍需核对字体、换行与备注 |
| **本地 PowerPoint / LibreOffice** | 导出 1280×720 逐页 PNG、校验字体替换/压叠/视频播放 | 默认且必须的最终复核后端 | 本机安装是硬前提之一（另有 Python + `python-pptx`） |

## 2. 如果要用 Canva 连接器

- 适用：想要 Canva 模板/品牌资产，或已有 Canva 设计需要改几页；不适用于完全离线或不想登录 Canva 的场景。
- **工具名会变**：Canva 官方在 2026-09-28 宣布用 `create-design` + `get-create-design-async-job` 替代旧的 `generate-design`，并新增 `generate-image`、`remove-background`、`separate-image-layers` 等工具。部分宿主（包括本机曾暴露的 `doubao-canva-mcp`）仍可能使用旧工具名；**调用前以宿主 `tool_search` 的实时清单为准**。
- 典型链路：`search-designs` / `search-brand-templates` → `create-design`（旧宿主可能仍是 `generate-design`）/ `copy-design` / `resize-design` → `get-design-pages` 看图 → `perform-editing-operations` 改稿 → `get-presenter-notes` 读备注 → `get-export-formats` 检查 → `export-design` 选 `pptx`。
- 出口要求：导出的 PPTX 回到本 Skill 的 Step 6：
  1. `python3 scripts/audit_pptx.py deck.pptx`；
  2. 本机 PowerPoint / LibreOffice 导出 1280×720 逐页 PNG；
  3. 重点查字体替换、文本框压叠、占位符留空、页码 `0X / 0N`、目录范围、视频能否播放、备注是否同步。
- 不索取或保存 Token/Cookie，不在仓库写死 `design_id`。Canva MCP 走 OAuth 即可；若改用 REST API 的 service app，官方 Quickstart 要求 Canva Business / Teams / Nonprofit 团队并购买 API credit pack，本 Skill 不需要这条路线。

## 3. 如果要用 WPS AIPPT / 稻壳

- 适用：从零快速出中文初稿、套企业模板、把已有 Word/金山文档转演示文稿；不适用于要求“红蓝纸张 + 边饰”精确定制且不想二次逐页改的场景（生成结果通常要重排）。
- 官方开放平台专业模式 V5 的最小调用链（企业应用）：
  1. `POST https://openapi.wps.cn/v7/sse/aippt/agent_chat`：主题（`input=[{type:'text', content:...}]`）或文档（`input=[{type:'v7_file_id', content:<link_id>}, {type:'text', content:'基于文档生成PPT'}]`）生成大纲；若返回 `aippt_interrupted`，携带 `session_id` + `resume_info` 续传。
  2. `POST https://openapi.wps.cn/v7/sse/aippt/ai_generate_html_pptx`：传 `pptx_requirement.topic`、`outlines`、`session_id`（可选 `theme_id`、`layout_guard`、`merge_slides:true`），SSE 完成后取 `data.file_url` 下载 PPTX。
  3. 鉴权：OAuth2 `client_credentials`，scope `kso.aippt.readwrite`；开通与计费以 WPS 365 商业版/旗舰版或企业协议为准。
- 稻壳儿（Docer）是 WPS 的模板/素材内容平台，不是独立 MCP；官方页面称 AIPPT 提供 1000+ 商用授权模板并支持企业自定义模板。未查到可直接给个人 Agent 调用的独立 Docer API。
- 金山文档 Skill（kdocs-cli）把主题生成和文档生成分别封装成工具（WPS 社区拆解帖记录 v1.3.3 有 9 个 AI PPT 工具，单页约 20–30 秒、11 页以上可能 4–8 分钟）；若宿主已安装，优先按该 Skill 的现行文档执行，不裸调接口。

## 4. 落地原则

1. **连接器只负责“出初稿 / 套模板 / 导出”，不替代事实底稿、逐页文案与真实渲染。**
2. **平台导出的 PPTX 一律视为草稿**：先审计、再渲染、再改；不要因为来源是 Canva/WPS 就跳过校对。
3. **不把个人凭据写进仓库**：账号、token、`design_id`、`parent-folder-token`、文档 ID 都用占位符。
4. **先确认费用与授权**：WPS AIPPT、美图设计室、Canva 品牌模板/Pro 素材可能涉及付费或额度；未确认前不调用付费生成/导出。
5. **原生可编辑优先**：核对模板里的图表是图片还是原生形状；需要改数时回到原生形状/文本重排。

## 5. 信源（核对日期 2026-12-23）

- Canva Developers — Quickstart（Canva MCP 远程服务器、应用类型与 API credits）: <https://www.canva.dev/docs/apps/quickstart/>
- Canva Developers Community — New Canva MCP tools are here（2026-09-28，`create-design` 替代 `generate-design`）: <https://community.canva.dev/t/new-canva-mcp-tools-are-here/8924>
- Canva Developers Community — About the MCP category: <https://community.canva.dev/t/about-the-mcp-category/9033>
- WPS 开放平台 — 专业模式生成 PPT（AIPPT V5，含 `agent_chat` / `ai_generate_html_pptx` 接口说明）: <https://open.wps.cn/documents/app-integration-dev/wps365/server/aippt/AI_PPT_Professional/AIPPT_HTML>
- WPS 365 — AIPPT 智能演示功能详解（经典版 / 专业版 / 模板与套餐）: <https://365.wps.cn/content/a92a6e18e36a493e8919b150b3bec471.html>
- WPS 论坛 — 金山文档 SKILL 更新引入 AI PPT 功能（2026-04-14）: <https://forum.wps.cn/topic/85648>
- WPS 论坛 — 金山文档 Skill 架构升级：从 mcporter 到 kdocs-cli（2026-04-21）: <https://bbs.wps.cn/topic/86103>
- 稻壳儿 — 关于稻壳: <https://www.docer.com/about.html>
- WPS 365 — AIPPT 在线编辑演示（1000+ 商用模板、企业自定义模板）: <https://365.wps.cn/content/a66a9c3a07a345538a07a5a4cfd2ac9f.html>
- 美图设计室连接器（本机 Skill 说明）: `designkit-ppt-design`（宿主连接器，能力以实际授权为准）
