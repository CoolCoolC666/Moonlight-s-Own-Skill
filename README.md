# Moonlight's Own Skill

Moonlight 自建、可复用的 Agent Skill 开源合集。每个子目录是一份独立 Skill，入口都是 `SKILL.md`。

## 收录

| Skill | 用途 | 附带脚本 |
|---|---|---|
| [PPT-Multi-by-Moonlight](PPT-Multi-by-Moonlight/SKILL.md) | 多页型演示文稿（PPTX / 飞书 Slides）全流程：问卷 / 文献 / 事实口径底稿 → 逐页文案与桥接 → 红蓝纸张 + 边饰设计系统 → 原生图表 / 图片 / 内嵌视频页 → 本机真实渲染复核 → 演讲备注与最小差异修订。视觉规范按一份最终 8 页、1280×720 本地稿实测校准。 | `scripts/audit_pptx.py`：扫描 `.pptx` 的页数、画布、字号、字体、色板、视频与备注 |
| [english-vocab-unit-doc](english-vocab-unit-doc/SKILL.md) | 把《大学英语Ⅳ》某单元的读写词表与原文做成一篇飞书词汇学习文档：五节 + 附录、7–9 群场景图、每词一张 html5 图文词卡、原文语境句 + 中译、折叠自测、6 轮复选框打卡、全文 0 张表；支持网图 / AI 生图 / 混合配图。 | `scripts/build_unit_doc.py`（生成飞书 XML 与词卡）、`scripts/vocab_img.py`（360 网图抓取、拼图与场景裁切） |

## 怎么用

1. 浏览对应 Skill 的 `SKILL.md`，先看适用场景与前置依赖。
2. 将整个 Skill 目录放进你的 Agent Skills 目录，或直接按 `SKILL.md` 的流程手动执行。
3. 依赖因 Skill 而异：
   - **PPT-Multi-by-Moonlight**：Python 3 + `python-pptx`；最终校对建议安装 Microsoft PowerPoint 或 LibreOffice 做 1280×720 真实渲染。**不依赖任何连接器**，本案例未使用 Canva。
   - **english-vocab-unit-doc**：Python 3 + Pillow；写入飞书需 `lark-cli` 与对应权限。

## 可选连接器（PPT Skill）

`PPT-Multi-by-Moonlight` 的核心流程在没有外部连接器时也能完整跑通；下列工具只在需要模板、美化或在线协作时作为**可选前后处理**接入，导出结果仍必须回到本 Skill 的审计 + 真实渲染：

- **Canva（官方 MCP）**：品牌模板 / 视觉初稿 / 改稿 / 导出 PPTX；需 OAuth，受套餐与模板权限限制。
- **WPS 365 AIPPT / 金山文档 Skill**：主题或文档生成 PPT 初稿，支持企业模板；需企业/开放平台授权或 AI PPT 权益。
- **稻壳儿（Docer）**：WPS 模板/素材平台，不是独立 Agent 连接器。
- **美图设计室 `designkit-ppt-design`**：美化、排版与可编辑 PPTX 导出，需宿主连接器授权，可能消耗额度。
- **飞书 Slides**：在线协作与交付，走 `lark-cli`。

定位、接口链路、限制与信源见 [PPT-Multi-by-Moonlight/references/connectors.md](PPT-Multi-by-Moonlight/references/connectors.md)。

## 脱敏与占位符

- 两份 Skill 中的班级、教室等案例细节做了泛化处理。
- 飞书文件夹 token、文档 ID 等已替换为 `<parent-folder-token>`、`<doc_id>` 等占位符；请替换为你自己空间里的值。
- 不包含任何密钥、Cookie 或账号凭据。

## License

[MIT](LICENSE) © 2026 Moonlight
