# 数据模块与目录约定（供 build_unit_doc.py / vocab_img.py 读取）

所有模块都是 `_work/` 下的普通 Python 文件，`build_unit_doc.py u<n>` 时 `sys.path` 已指向脚本所在目录（`_work/`）。

## 文件清单

| 文件 | 作用 |
|-|-|
| `u<n>_entries.json` | 构建器读的词条数组（直接产出 02 词块与词卡） |
| `unit<n>_entries.json` | 中间产物/词表 v4 parse 结果；可作为 entries 来源，但构建前确认两份同步 |
| `u<n>_build.py` | 把词表 v4 的 JSON 转成同构 entries；可用 `OV` 覆盖个别词的 ctx/bold |
| `u<n>_queries.py` | `QUERIES_ZH = {word: 检索词}`；`FIX_ZH = {word: 重搜词}`（可省） |
| `u<n>_card_picks.py` | `PICKS = {word: ('main', k)}` / `('fix', k)` / `('gen', 'filename.jpg')` |
| `u<n>_data.py` | 见下方结构 |
| `u<n>_notes.py` | `NOTES = {word: (搭配, 提醒)}` |
| `u<n>_translations.py` | `TRANS = {原文句: 译文}` |
| `u<n>_scene_pick.py` | `PICK = {gid: k}`（可选，优先于 `u<n>_data.SCENE_PICK`） |

## `u<n>_data.py` 结构模板

```python
META = {
    'doc_title': '大学英语Ⅳ · U3 The business of life｜词汇学习文档',
    'unit_label': 'Unit 3 · The business of life',
    'unit_no': '3',
    'mainline': '一句话串起两篇的主线……',
    's01_intro': '01 节导语……', 's01_outro': '01 节收束……',
    's03_intro': '03 节节首（写明统合稿里哪些视听说词被换成读写词及理由）……',
    's03_outro': '03 节收尾……',
    's04_intro': '04 节导语……',
    # 可选：'img_note': '本单元配图全为 AI 生成示意图……'
}

# (gid, h2 标题, short, 位置, 群引子, [词...])
GROUPS = [
    ('G1', '1. 三个日常问题与博弈的起点', 'G1 三个日常问题', 'R1 ¶1–3', '引子……', ['word1', 'word2']),
    # ...
]

# 场景图：gid -> (场景名, 先记锚点词)；群名用于 5.3 打卡标签与 caption
SCENE = { 'G1': ('围棋棋盘上的对峙', 'equilibrium / dilemma / incentive / optimal') }
SCENE_Q = { 'G1': '围棋 棋盘 特写' }
SCENE_PICK = { 'G1': 3 }

JINGJIANG = [ (word, ipa, pos, '核心义', '用法与易混……'), ] * 12
YICUO = [ ('entail vs involve', '说明……'), ] * 12
SELFTEST_A = [ ('equilibrium', '平衡；均衡；均势'), ] * 12
SELFTEST_B = [ ('挖空句（用 ____ 代替目标词，其余照原文）', 'answer', 'R1 ¶4'), ] * 10
PROPER = [ ('John Nash', '/…/', '数学家，纳什均衡提出者', 'R1 ¶2'), ]
ROOTS = [ ('-logy', '学科', 'psychology / sociology'), ]
REFS = [ ('<doc_id>', '语境—词块—复现的循环 → 词卡语境句与 05 折叠自测'), ]
```

## `u<n>_entries.json` 单项字段

| 字段 | 说明 |
|-|-|
| `word` | 词条（短语写原形，如 `take sth. as a given`、`during/in/throughout/over the course of sth.`，pos 标 `phr.`） |
| `ipa` | 英式音标；没有填 `—` |
| `pos` / `cn` | 词性与本单元首义（词卡右侧直接显示） |
| `marker` | `★` 重点 / `◆` 次重点 / `·` 认知；短语可为空 → 卡上显示“短语” |
| `fam` | 词族/词根，写进 02 的「词族」行；`*`、`【补充】` 等符号构建器会清理 |
| `ctx` | `[R1|R2, "段号", "原文整句"]` |
| `bold` | 可选；目标词在句中的实际拼写，正则匹配不到时必填 |

## 生成物

- `draft/u<n>_doc.xml`：整篇飞书 XML（`<title>`、`<callout>`、`<h1>–<h3 folded="true">`、`<html5-block path="@./cards_u<n>/wNN.html"/>`、`<img path="@./img/scene360_u<n>/final/Gx.jpg" caption="…"/>`、`<checkbox done="false">…</checkbox>`、`<cite type="doc" doc-id="…"/>`）。
- `draft/cards_u<n>/wNN.html`：每词一张卡片，图片为 base64 内嵌。
- `draft/img/u<n>word360/`：`candidates.json`、`candidates_fix.json`、`thumbs/`、`sheet_*.jpg`、`fix_sheet.jpg`。
- `draft/img/scene360_u<n>/`：`candidates.json`、`sheet_scene.jpg`、`final/Gx.jpg`、`picked.json`。
- `draft/img/gen_u<n>/`（仅生图模式）：自定义文件名的生图文件。
