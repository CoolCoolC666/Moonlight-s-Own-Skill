---
name: english-vocab-unit-doc
description: 把《大学英语Ⅳ》某单元的读写词表 v4 与 R1/R2 原文做成一篇飞书词汇学习文档（五节＋附录、7–9 群场景图、每词一张 html5 图文词卡、原文语境句＋中译、折叠自测、6 轮复选框打卡、全文 0 张表），并回读校验、更新总览。配图默认走 360 网图人工挑图，也支持按权重切到 AI 生图或混合。当用户说“把这个单元做成词汇学习文档”“照 U2 样张推广到 U3/U5/U8”“做下一单元词汇文档”时使用。
---

# 英语词汇学习文档 · 单元生成 Skill

## 0. 产物与版式（照 U2 样张 v4，U8/U3/U5 已按此建成）

一篇单元文档固定结构，**全文 0 张表**：

| 区块 | 内容 | 校验指标 |
|-|-|-|
| 头部 | `<title>` + 两枚 callout（📌 单元/来源/版本/主线/说明；💡 怎么读/标记/配图说明/建议搭配） | — |
| 01 单元词景 | 主线导语 + **每群一行群名/位置/条数/先记词 + 一张 16:9 场景网图（带图注与来源站点）** + 收束段 | 场景图数 = 群数（U3 7 张、U5 9 张） |
| 02 场景词群 | 每群 h2 + 引子段；每词：h3 词头 → `html5-block` 图文词卡 → 语境句（标 R1/R2 ¶）+「译：」→ 搭配 → 词族 / 提醒 | 词卡数 = 词条数（去专名）；每条都有「译：」 |
| 03 精讲 12 词 | 12 个 h3 词头（音标·词性）+ 核心义 + 用法与易混；节首写明哪几个位置换了统合稿里的视听说词 | 12 |
| 04 易混与易错 | 统合稿 4 条 + 补充至 12 条，`<ul>` 列表 | 12 |
| 05 自测与复现 | 5.1 看词说义（折叠 h3，答案在子段落带颜色）；5.2 原文语境填空（折叠 h3）；5.3 6 轮 × 群数 的 `<checkbox done="false">` | 折叠数 = A+B（U3/U5 为 12+10=22）；复选框 = 6×群数 |
| 附 | A 专名 `<ul>`；B 字母索引（按首字母成段，词后用圈号标群）；C 构词看板 `<ul>`；D 设计参照（`<cite>` 互链） | — |

词卡是照飞书《英语词汇 · 2026年12月》每日词汇做的 **html5 卡片**：左图右文，单词、音标、★/◆/· 分级、词性·中文释义、卡底来源站点 +「仅作词义示意」。图片以 base64 内嵌进 html（图源多防盗链，外链会裂图）。

## 1. 先决条件

- `lark-cli` 已登录（`--as user`，当前登录账号），目标文件夹 token 已知（替换为你的《大学英语Ⅳ》词汇学习文档文件夹 token：`<parent-folder-token>`）。
- Python 3 + Pillow；Windows PowerShell 下先设 `$env:PYTHONIOENCODING="utf-8"`，lark-cli 输出重定向到文件再 `ConvertFrom-Json`。
- 目录约定（以 `0-词汇理解文档` 为根）：
  - `_work/`：脚本与数据模块；`draft/`：生成的 xml、词卡 html、图片素材。
  - 源文本：`_work/Unit<n>_text.txt`、`_work/Unit<n>_sent.json`；词表 v4：`词汇表\Unit<n>\_build\Unit<n>_entries.json`（字段 word/ipa/pos/cn/marker/fam/ctx 等，先 parse 成同构数据）。
  - 统合稿：`_单元统合_20261124\U2U3U5U8_词汇概要_v1_20261124_工作稿.md`（03 精讲 12 词、04 易错 4 条、规模旧口径）。
  - `_work/vocab_img.py`、`_work/build_unit_doc.py`：本 Skill `scripts/` 下的两份是通用版。
- 飞书引用（按自己的空间替换）：总览 `<overview-doc-id>`；U2 样张 `<u2-sample-doc-id>`；后续单元 `<unit-doc-id>`；每日词汇参考 `<daily-vocab-doc-id>`。

## 2. 配图权重（默认网图，可选生图）

在数据模块 `u<n>_data.py` 的 `META` 里记一句 `img_note` 说明本单元用的哪种图，并在开工前和用户确认权重：

- **web（默认，U3/U5/U8 用的就是这种）**：只用 360 图片搜索，**不消耗生图额度**。
  1. 写 `u<n>_queries.py`：`QUERIES_ZH = {word: 中文检索词}`。检索词要具体、可拍（如“围棋 棋盘 特写”“阁楼 窗 光”），不要直接放英文单词；多义词用能定死义项的汉语词组。
  2. `python vocab_img.py u<n> fetch-word`（每词取前 12 条候选，进 `draft/img/u<n>word360/candidates.json`）。
  3. `python vocab_img.py u<n> thumbs`（下载每词前 6 张 300×200 缩略图到 `thumbs/NN_k.jpg`，并拼 `sheet_1..N.jpg`，每张 14 词，行首编号+词、列号 0–5 红字）。
  4. **逐张看图挑图**：按 sheet 行号对应词条顺序，挑最贴词义的 k；词图不合适就写 `FIX_ZH = {word: 新检索词}` 再跑 `python vocab_img.py u<n> fetch-fix` 生成 `fix_sheet.jpg`（行号按 FIX_ZH 顺序，文件 `fix_NN_k.jpg`）。**改词后必须先删对应旧 `thumbs/fix_NN_k.jpg` 再跑，否则 fetch-fix 见文件已存在会跳过下载。** 定稿写进 `u<n>_card_picks.py`：`PICKS = {word: ('main', k)}` 或 `('fix', k)`（`fix` 用 `candidates_fix.json` 的顺序）。
  5. 场景图：`SCENE_Q = {gid: 中文检索词}`（宽幅风景/场景）→ `python vocab_img.py u<n> scene-fetch` → 看 `draft/img/scene360_u<n>/sheet_scene.jpg` → 写 `u<n>_scene_pick.py` 的 `PICK = {gid: k}` → `python vocab_img.py u<n> scene-save`（裁 16:9、≤1280×720，写 `final/Gx.jpg` + `picked.json` 来源站点）。个别直链 403 会自动换 `thumb_bak`/`thumb` 重试 3 次。
- **mixed（网图为底，个别词/场景生图）**：网图流程照上；需要生图的词用 `image_gen`（seedream 系列）出 16:10 或 4:3、主体居中、画面无文字、浅色背景的示意图 → 存 `draft/img/gen_u<n>/<file>.jpg` → `PICKS[word] = ('gen', '<file>.jpg')`。场景生图直接放 `draft/img/scene360_u<n>/final/Gx.jpg`，并在 `picked.json` 写 `{"Gx": {"site": "AI 生成"}}`。
- **gen（全量生图）**：跳过 fetch-word/thumbs/fetch-fix/scene-fetch；全部词与场景用 `image_gen` 出图，按上面路径落盘；`PICKS` 全写 `('gen', ...)`，`META['img_note']` 写明“全部为 AI 生成示意图”。
- 生图预算：额度紧张时默认 web；用户明确“可以用生图/愿意花额度”再切 mixed/gen。生图只作词义示意，卡底必须标“AI 生成图（仅作词义示意）”。

## 3. 工作流（以 u3 / u5 为例，新单元把 `u3` 换成 `u<n>`）

**Step 1 · 读源、定词条** `_work/u<n>_entries.json`（构建器读这份，一份数组）：
```json
{"word": "peril", "ipa": "/ˈperəl/", "pos": "n.", "cn": "危险；凶险", "marker": "★",
 "fam": "perilous a. 危险的；at one's peril",
 "ctx": ["R1", "3", "could be felled by perils both human and climatic"],
 "bold": "perils"}
```
- `ctx` 的句子从原文抽（`Unit<n>_text.txt` / `Unit<n>_sent.json`），保留原文形态（复数、过去式、派生形）；`bold` 可省略，自动用前缀正则匹配（emit→emitted 这类双写辅音匹配不到时手工加 `bold`，如 `"emitting"`）。
- 课文里没有合适句子的少数词用 `u3_ov.py` / `u35_ov.py` 式覆盖：`ctx` 写 `R1` 段号 + 自造句，或在 `u<n>_build.py` 里给 `OV`（如 U5 的 `pass away` 自造句、`trick sb. into sth.` 取 R1¶1 现成句）。
- 专名（人名、地名、书名）不进词卡，单列 `PROPER`。

**Step 2 · 写检索词并配图**：见第 2 节。`u<n>_queries.py` / `u<n>_card_picks.py` / `u<n>_scene_pick.py`。

**Step 3 · 写数据模块** `u<n>_data.py`（结构见 `references/data-modules.md`）：
- `META`：doc_title / unit_label / unit_no / mainline / s01_intro / s01_outro / s03_intro / s03_outro / s04_intro（可选 img_note）。
- `GROUPS`：每项 `(gid, h2标题, short, "R1 ¶a–b", 群引子, [词...])`；7–9 群按原文叙事线切，词表必须与 entries 完全一致（名字写错会 KeyError）。群内先记 4 个锚点词进 `SCENE[gid] = (场景名, 锚点词)`。
- `SCENE_Q = {gid: 检索词}`；`SCENE_PICK = {gid: k}`（也可放 `u<n>_scene_pick.py`）。
- `JINGJIANG`：12 个 `(word, ipa, pos, 核心义, 用法与易混)`；统合稿里来自视听说板块的词换成读写词表里的词，并在 `s03_intro` 写明替换。
- `YICUO`：12 个 `(对照项, 说明)`；`SELFTEST_A` 12 个 `(英文, 中文)`；`SELFTEST_B` 10 个 `(挖空句, 答案, "R1 ¶n")`（答案必须在原文出现）；`PROPER` 每项 `(name, ipa, note, loc)`；`ROOTS` 每项 `(词根/词缀, 含义, 例词)`；`REFS` 为 `(doc_id, 为什么引用)`。

**Step 4 · 文案两份**：
- `u<n>_notes.py`：`NOTES = {word: (搭配·词块, 一句提醒)}`，每个词卡词全覆盖；提醒只写 1 句（辨析、易错或用法）。
- `u<n>_translations.py`：`TRANS = {原文句: 中文译文}`，按句去重（同群多词常共用一句），译文只译本句、不增删；构建器对缺译的词会打印 `missing translations`。

**Step 5 · 构建并自检**：
```powershell
cd _work
python build_unit_doc.py u<n>     # 输出 draft/u<n>_doc.xml + draft/cards_u<n>/wNN.html
```
必须看到 `no-bold words: []`、`missing translations: []`、`cards: N` 与 entries 数一致。有 `no-bold` 就补 `bold`/改 `ctx` 后重跑；有缺译就补 TRANS。

**Step 6 · 写入飞书**（CWD 切到 `draft`，相对路径前加 `@./` 并用引号）：
```powershell
cd ..\draft
lark-cli docs +create --doc-format xml --content "@./u3_doc.xml" --parent-token <parent-folder-token> --as user *> u3_create.json
lark-cli docs +fetch --doc <document_id> --as user *> u3_fetch.json
```
检查 `data.warnings` 为空；解析 `u3_fetch.json` 的 `data.document.content`，统计 `<h1>` 节数、`html5-block` 数、`<img`（场景图）数、`folded="true"` 数、`<checkbox` 数、`<table` 数（必须为 0）。拿到的 `document_id` 记下来给总览和 README 用。

**Step 7 · 收尾**：
- 总览升版本号（v1.x→v1.x+1），更新头部 callout、01 表对应行（状态→已建（v1）、规模改成“N 生词 + M 短语）+ K 专名”、第一格加 `<cite>`），文末 `append` 新一节：文档链接、与 U2 模板的差异、群划分、配图、精讲替换、回读校验数。
- 项目 `README.md` 补该单元一段。
- 交付时把文档链接、词卡/群/折叠/复选框/0 表校验数字报给用户。

## 4. 校验清单

- [ ] 词卡数 = 生词 + 短语；分级 ★/◆/· 数与词表一致；专名只出现在附 A。
- [ ] `no-bold words: []`，每条语境句粗体 = 目标词原文形态。
- [ ] `missing translations: []`，每个词块都有「译：」。
- [ ] 场景图数 = 群数，caption 带来源站点 +“仅作场景示意”。
- [ ] 折叠标题 = SELFTEST_A + SELFTEST_B；复选框 = 6 × 群数；`<table` 出现 0 次。
- [ ] 创建响应 warnings 为空，回读 revision 与块数对得上；往期总览内容未被改坏。

## 5. 常见坑

- `emit → emitted/emitting`、`occur → occurred` 等双写辅音，前缀正则默认不匹配，手工 `bold`。
- 同形多义或短语可能抽错句（如 catapult 抽到 superhighway 的句子），构建后扫语境句，错配就手工改 `ctx` 并补译文。
- `FIX_ZH` 改检索词后必须删旧 `thumbs/fix_NN_k.jpg`，否则不重新下载。
- GROUPS 里单词拼写必须与 entries 完全一致（误写 populated→populate 会 KeyError）。
- U3 精讲里 `take sth. as a given`、`intervene` 是短语/派生词，词表主词条可能是 `intervention`，注意词块标题要与 `byword` 键一致。
- 每次 lark-cli 写操作后旧 block id 失效，需重新 fetch 再改；str_replace 不适合跨 block 的整段改写，用 block_replace。
- Windows PowerShell 没有 `<<` heredoc，复杂脚本用 Write 写文件再跑；lark-cli 输出重定向文件后再 json.loads（输出含提示行，直接 json.loads 可能失败）。
