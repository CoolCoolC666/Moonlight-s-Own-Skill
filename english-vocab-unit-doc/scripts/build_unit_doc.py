# -*- coding: utf-8 -*-
"""通用词汇学习文档生成器（U3 / U5 / 后续单元共用），版式照 U2 样张 v4 / U8。
用法: python build_unit_doc.py <u3|u5>
读取: u<unit>_data.py（GROUPS/SCENE/JINGJIANG/YICUO/SELFTEST_A/SELFTEST_B/PROPER/ROOTS/REFS/META）
      u<unit>_notes.py（NOTES）、u<unit>_translations.py（TRANS）、u<unit>_entries.json、u<unit>_card_picks.py（PICKS）
产出: draft/<unit>_doc.xml、draft/cards_<unit>/wNN.html
配图模式: 网图（默认，PICKS=('main'|'fix', k)）/ 生图（PICKS=('gen', 'file.jpg')，图放 draft/img/gen_<unit>/）
"""
import json, re, os, sys, html as H, base64, importlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
UNIT = sys.argv[1] if len(sys.argv) > 1 else 'u3'
ROOT = os.path.dirname(HERE)
DRAFT = os.path.join(ROOT, 'draft')
CARDS = os.path.join(DRAFT, f'cards_{UNIT}')
OUT_XML = os.path.join(DRAFT, f'{UNIT}_doc.xml')
W360 = os.path.join(DRAFT, 'img', f'{UNIT}word360')
SCENE_DIR = os.path.join(DRAFT, 'img', f'scene360_{UNIT}')

D = importlib.import_module(f'{UNIT}_data')
GROUPS, SCENE, JINGJIANG, YICUO = D.GROUPS, D.SCENE, D.JINGJIANG, D.YICUO
SELFTEST_A, SELFTEST_B, PROPER, ROOTS, REFS, META = D.SELFTEST_A, D.SELFTEST_B, D.PROPER, D.ROOTS, D.REFS, D.META
NOTES = importlib.import_module(f'{UNIT}_notes').NOTES
TR = importlib.import_module(f'{UNIT}_translations').TRANS

try:
    PICKS = importlib.import_module(f'{UNIT}_card_picks').PICKS
except Exception:
    PICKS = {}

CAND_MAIN = json.load(open(os.path.join(W360, 'candidates.json'), encoding='utf-8')) if os.path.exists(os.path.join(W360, 'candidates.json')) else {}
CAND_FIX = {}
_fx = os.path.join(W360, 'candidates_fix.json')
if os.path.exists(_fx):
    CAND_FIX = json.load(open(_fx, encoding='utf-8'))
SCENE_PICKED = {}
_sp = os.path.join(SCENE_DIR, 'picked.json')
if os.path.exists(_sp):
    SCENE_PICKED = json.load(open(_sp, encoding='utf-8'))

MARK_LABEL = {'★': '★ 重点', '◆': '◆ 次重点', '·': '· 认知'}
CIRC = ['①', '②', '③', '④', '⑤', '⑥', '⑦', '⑧', '⑨']

CARD_CSS = """  html,body{margin:0;padding:0;background:transparent;-webkit-text-size-adjust:100%}
  body{font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif}
  .card{display:flex;gap:14px;align-items:center;border:1px solid #e6e8eb;border-radius:12px;padding:14px;background:#fafbfc;box-sizing:border-box;width:100%;flex-wrap:wrap}
  .thumb{flex:0 0 190px;width:190px}
  .thumb img{width:100%;height:130px;object-fit:cover;border-radius:8px;display:block;background:#eef0f2}
  .meta{flex:1 1 200px;min-width:0}
  .w{font-size:21px;font-weight:700;color:#1f2329;margin:0 0 4px;line-height:1.35;word-break:break-word}
  .ipa{font-size:13px;font-weight:700;color:#1f2329;margin:0 0 8px;line-height:1.5;word-break:break-word}
  .zh{font-size:14px;color:#1f2329;line-height:1.6;margin:0}
  .mk{color:#8f959e;font-weight:400}
  .src{font-size:12px;color:#8f959e;margin:8px 0 0;line-height:1.5;word-break:break-word}
  @media (max-width:560px){
    .card{flex-direction:column;align-items:stretch;gap:10px;padding:12px}
    .thumb{flex:1 1 auto;width:100%}
    .thumb img{width:100%;height:auto;aspect-ratio:16/10}
    .w{font-size:19px;margin:0 0 3px}
    .ipa{font-size:13px;margin:0 0 6px}
    .meta{flex:0 0 auto;width:100%}
    .zh{font-size:15px;line-height:1.65}
    .src{font-size:12px;margin:6px 0 0}
  }
  @media (max-width:380px){ .w{font-size:18px} .ipa{font-size:12px} .zh{font-size:14px} }"""

THUMB_DIR = os.path.join(W360, 'thumbs')
MAIN_ORDER = list(CAND_MAIN.keys())
FIX_ORDER = list(CAND_FIX.keys())


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def prefix_regex(word):
    w = word.lower().strip()
    w = re.sub(r'\(.*?\)', '', w).strip()
    toks = [t for t in re.split(r'\s+', w) if t]
    pats = []
    for t in toks:
        if t in ('sth', 'sth.', 'something', 'sb', 'sb.', 'somebody'):
            continue
        t = t.replace('sth.', '').replace('sb.', '').replace('/', '')
        t = re.sub(r"[^a-z'-]", '', t)
        if not t:
            continue
        if t.endswith('y') and len(t) > 3:
            pats.append(t[:-1] + r'(?:y|ies|ied|ying)')
        elif t.endswith('e') and len(t) > 3:
            pats.append(t[:-1] + r'(?:e|es|ed|ing|d)')
        else:
            pats.append(t + r'(?:s|es|ed|d|ing)?')
    return re.compile(r'\b' + r'[\s\-]+'.join(pats) + r'\b', re.I)


def bold_word(sentence, word, forced=None):
    rx = re.compile(re.escape(forced), re.I) if forced else prefix_regex(word)
    m = rx.search(sentence)
    if not m:
        return esc(sentence), False
    a, b = m.span()
    return esc(sentence[:a]) + '<b>' + esc(sentence[a:b]) + '</b>' + esc(sentence[b:]), True


def clean_family(s):
    s = (s or '').strip()
    s = s.replace('*', '').replace('【补充】', '')
    s = s.replace('（固定搭配，词典单列）', '（固定搭配）')
    s = s.replace('（复合词，词典单列）', '（复合词）')
    s = s.replace('（词典单列）', '')
    s = re.sub(r'\s+', ' ', s).strip(' ·')
    return s


def local_thumb(w, src, idx):
    if src == 'main':
        if w not in MAIN_ORDER:
            return None
        name = f'{MAIN_ORDER.index(w) + 1:02d}_{idx}.jpg'
    else:
        if w not in FIX_ORDER:
            return None
        name = f'fix_{FIX_ORDER.index(w) + 1}_{idx}.jpg'
    p = os.path.join(THUMB_DIR, name)
    return p if (os.path.exists(p) and os.path.getsize(p) > 500) else None


def pick_img(w):
    src, idx = PICKS.get(w, ('main', 0))
    if src == 'gen':  # 生图模式：draft/img/gen_<unit>/<filename>，PICKS 写 ('gen', 'w01.jpg')
        gp = os.path.join(DRAFT, 'img', f'gen_{UNIT}', idx)
        if os.path.exists(gp):
            with open(gp, 'rb') as f:
                url = 'data:image/jpeg;base64,' + base64.b64encode(f.read()).decode('ascii')
            return url, 'gen', ''
        src, idx = 'main', 0
    cand = CAND_MAIN if src == 'main' else CAND_FIX
    if w not in cand or idx >= len(cand[w]['items']):
        src, idx = 'main', 0
        cand = CAND_MAIN
    it = cand[w]['items'][idx]
    url = it.get('thumb') or it.get('thumb_bak') or it.get('img')
    lp = local_thumb(w, src, idx)
    if lp:
        with open(lp, 'rb') as f:
            url = 'data:image/jpeg;base64,' + base64.b64encode(f.read()).decode('ascii')
    site = it.get('site') or ''
    if site.startswith('www.'):
        site = site[4:]
    return url, site, it.get('title') or ''


def write_card(idx, w, ipa, pos, cn, mark_label, img_url, site):
    os.makedirs(CARDS, exist_ok=True)
    w_html = H.escape(w)
    ipa_txt = H.escape(ipa) if (ipa and ipa != '—') else ''
    meta_bits = []
    if ipa_txt:
        meta_bits.append(ipa_txt)
    meta_bits.append(f'<span class="mk">{H.escape(mark_label)}</span>')
    ipa_line = '　·　'.join(meta_bits)
    zh = H.escape(f'{pos} {cn}'.strip())
    if site == 'gen':
        src = H.escape('配图：AI 生成图（仅作词义示意）')
    else:
        src = H.escape(f'配图：网图 · 来源：{site}（仅作词义示意）')
    doc = f'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="use-iframe" content="true">
<meta name="html-box-height-mode" content="auto">
<meta name="description" content="英语单词 {w_html} 图文词卡：配图、音标与中文释义">
<title>{w_html} 图文卡片</title>
<style>
{CARD_CSS}
</style>
</head>
<body>
  <div class="card">
    <div class="thumb"><img src="{H.escape(img_url)}" alt="{w_html} 词义配图" loading="lazy"></div>
    <div class="meta">
      <p class="w">{w_html}</p>
      <p class="ipa">{ipa_line}</p>
      <p class="zh">{zh}</p>
      <p class="src">{src}</p>
    </div>
  </div>
</body>
</html>'''
    p = os.path.join(CARDS, f'w{idx:02d}.html')
    with open(p, 'w', encoding='utf-8') as f:
        f.write(doc)
    return p


def main():
    os.makedirs(DRAFT, exist_ok=True)
    E = json.load(open(os.path.join(HERE, f'{UNIT}_entries.json'), encoding='utf-8'))
    byword = {e['word']: e for e in E}
    n_star = sum(1 for e in E if e['marker'] == '★')
    n_dia = sum(1 for e in E if e['marker'] == '◆')
    n_dot = sum(1 for e in E if e['marker'] == '·')
    n_cards = len(E)
    n_words = sum(1 for e in E if e['pos'] != 'phr.')
    n_phr = n_cards - n_words
    ng = len(GROUPS)

    out = []
    A = out.append
    A(f'<title>{esc(META["doc_title"])}</title>')

    # ---------- header ----------
    A('<callout emoji="📌" background-color="light-blue" border-color="blue">')
    A(f'<p><b>单元：</b>{esc(META["unit_label"])}　｜　<b>词条：</b>{n_words} 生词 + {n_phr} 短语 = {n_cards} 条，另附 {len(PROPER)} 个专名</p>')
    A(f'<p><b>来源：</b>Unit{META["unit_no"]}-词表-v4（词性词族版）＋ R1 / R2 原文　｜　<b>版本：</b>v1 · 2026-12-22</p>')
    A(f'<p><b>主线：</b>{esc(META["mainline"])}</p>')
    A(f'<p><b>v1 说明：</b>照 U2 样张 v4 模板建：{ng} 组场景图放在 01 单元词景，02 场景词群给 {n_cards} 张「每日词汇」式图文词卡，语境句取 R1 / R2 原文并附中译，全文 0 张表。</p>')
    A('</callout>')
    A('<callout emoji="💡" background-color="light-yellow" border-color="yellow">')
    A(f'<p><b>怎么读：</b>先看第 1 节「单元词景」的 {ng} 张场景图认清场景，再按群往下读。每条词：词头 → 图文词卡（图片＋音标＋词性·释义）→ 语境句＋译文 → 搭配 / 词族 / 提醒。</p>')
    A(f'<p><b>标记：</b>词卡里的灰色标记照录词表：★ 重点 {n_star} · ◆ 次重点 {n_dia} · · 认知 {n_dot}；{n_phr} 个短语标「短语」。</p>')
    img_note = META.get('img_note', f'01 的 {ng} 张场景图和词卡里的图都来自 360 图片搜索的网图，各自标了来源；只作词义 / 场景示意，不是教材插图。')
    A(f'<p><b>配图说明：</b>{esc(img_note)}</p>')
    A('<p><b>建议搭配：</b>先读群引子入戏，再遮住译文和下方几行自测，最后用第 5 节的折叠块与打卡清单复现。</p>')
    A('</callout>')

    # ---------- 01 ----------
    A('<h1>01｜单元词景</h1>')
    A(f'<p>{esc(META["s01_intro"])}</p>')
    scene_cnt = {}
    for gid, h2, short, loc, intro, ws in GROUPS:
        mk = [byword[w]['marker'] for w in ws]
        nphr = sum(1 for w in ws if byword[w]['pos'] == 'phr.')
        cnt = f'{len(ws)}｜{mk.count("★")}★ {mk.count("◆")}◆ {mk.count("·")}·' + (f' {nphr} 短语' if nphr else '')
        scene_cnt[gid] = cnt
        scene, anchor = SCENE[gid]
        site = (SCENE_PICKED.get(gid) or {}).get('site', '360图片')
        img_path = f'@./img/scene360_{UNIT}/final/{gid}.jpg'
        if site in ('AI 生成', 'gen', 'AI生成'):
            cap = f'群 {gid[1]} 场景配图：{scene}（AI 生成示意插画，仅作场景示意）'
        else:
            cap = f'群 {gid[1]} 场景配图：{scene}（网图，来源：{site}，仅作场景示意）'
        A(f'<p><b>{esc(short.replace("G", "群 "))}</b>　{esc(loc)}　｜　{esc(cnt.replace("｜", " · "))}<br/>先记：{esc(anchor)}</p>')
        A(f'<img path="{img_path}" align="center" caption="{esc(cap)}"/>')
    A(f'<p>{esc(META["s01_outro"])}</p>')

    # ---------- 02 ----------
    A('<h1>02｜场景词群</h1>')
    A('<p>每群先给 3–4 句引子，再按词一条一条读下去。每条词先是一张图文词卡（照飞书「每日词汇」的卡片：左图右文，单词、音标、词性·释义都在卡里），下面依次是语境句＋译文、搭配、词族与提醒。语境句一律取课文本句（标明段号），粗体是目标词在原文中的实际形态（可能是复数、过去式或派生形）。</p>')
    nocolor, missing_tr = [], []
    card_idx = 0
    for gi, (gid, h2, short, loc, intro, ws) in enumerate(GROUPS, 1):
        A(f'<h2>{esc(h2)}</h2>')
        A(f'<p>{esc(intro)}</p>')
        for wi, w in enumerate(ws, 1):
            card_idx += 1
            e = byword[w]
            ipa = (e.get('ipa') or '').strip()
            pos = (e.get('pos') or '').strip()
            cn = (e.get('cn') or '').strip()
            colloc, tip = NOTES[w]
            bk, pno, sent = e['ctx']
            sent_html, ok = bold_word(sent, w, e.get('bold'))
            if not ok:
                nocolor.append(w)
            tr = TR.get(sent.strip())
            if not tr:
                missing_tr.append(w); tr = '（待补译文）'
            mark = e.get('marker') or ''
            mark_label = MARK_LABEL.get(mark, '短语')
            img_url, site, _t = pick_img(w)
            write_card(card_idx, w, ipa, pos, cn, mark_label, img_url, site)
            A(f'<h3>{wi}. <b>{esc(w)}</b></h3>')
            A(f'<html5-block path="@./cards_{UNIT}/w{card_idx:02d}.html"/>')
            A(f'<p><b>语境</b>（{bk} ¶{pno}）：{sent_html}<br/><b>译</b>：{esc(tr)}</p>')
            A(f'<p><b>搭配</b>：{esc(colloc)}</p>')
            fam = clean_family(e.get('fam', ''))
            tail = f'<b>词族</b>：{esc(fam)}<br/>' if fam else ''
            A(f'<p>{tail}<b>提醒</b>：{esc(tip)}</p>')

    # ---------- 03 ----------
    A(f'<h1>03｜精讲 {len(JINGJIANG)} 词</h1>')
    A(f'<p>{esc(META["s03_intro"])}</p>')
    for i, (w, ipa, pos, core, usage) in enumerate(JINGJIANG, 1):
        A(f'<h3>{i}. <b>{esc(w)}</b> <span text-color="gray">{esc(ipa)} · {esc(pos)}</span></h3>')
        A(f'<p><b>核心义</b>：{esc(core)}</p>')
        A(f'<p><b>用法与易混</b>：{esc(usage)}</p>')
    A(f'<p>{esc(META["s03_outro"])}</p>')

    # ---------- 04 ----------
    A('<h1>04｜易混与易错</h1>')
    A(f'<p>{esc(META["s04_intro"])}</p>')
    A('<ul>')
    for a, b in YICUO:
        A(f'<li><b>{esc(a)}</b>　{esc(b)}</li>')
    A('</ul>')

    # ---------- 05 ----------
    A('<h1>05｜自测与复现</h1>')
    A('<p>自测分两组：5.1 看英文说中文，5.2 原文语境填空。每条的答案都折在标题下面，先自己答，再点开对。5.3 是 6 轮复现打卡清单，可以在飞书里直接点复选框。</p>')
    A(f'<h2>5.1 看词说义（{len(SELFTEST_A)} 条，遮住答案）</h2>')
    for i, (q, a) in enumerate(SELFTEST_A, 1):
        A(f'<h3 folded="true">{i}. {esc(q)}<p><span text-color="green">{esc(a)}</span></p></h3>')
    A(f'<h2>5.2 语境填空（{len(SELFTEST_B)} 条，取自 R1 / R2 原文）</h2>')
    for i, (q, ans, src) in enumerate(SELFTEST_B, 1):
        A(f'<h3 folded="true">{i}. {esc(q)}<p><span text-color="green">答案：{esc(ans)}　｜　{esc(src)}</span></p></h3>')
    A(f'<h2>5.3 复现打卡（6 轮 × {ng} 群）</h2>')
    A('<p>按间隔重复的节奏走：当天 → 第 2 天 → 第 4 天 → 第 7 天 → 第 15 天 → 第 30 天。每完成一群，就在对应一栏的复选框上点一下；没做完的留在原处，不必改日期。</p>')
    rounds = ['第 1 轮 · 当天', '第 2 轮 · 第 2 天', '第 3 轮 · 第 4 天', '第 4 轮 · 第 7 天', '第 5 轮 · 第 15 天', '第 6 轮 · 第 30 天']
    for r in rounds:
        A(f'<h3>{esc(r)}</h3>')
        for gid, h2, short, loc, intro, ws in GROUPS:
            scene_name = SCENE[gid][0]
            A(f'<checkbox done="false">群 {gid[1]}｜{esc(scene_name)}（{len(ws)} 条）</checkbox>')
    A(f'<p>全表 {6 * ng} 个复选框，对应 {ng} 群 × 6 轮。第 1 轮建议在读完本页当天完成；到第 30 天仍能一眼认出的词，可以移出复习清单。</p>')

    # ---------- appendix ----------
    A('<h1>附｜专名、字母索引与设计参照</h1>')
    A(f'<h2>附 A · {len(PROPER)} 个专有名词</h2>')
    A('<ul>')
    for name, ipa, note, loc in PROPER:
        ipa_txt = f' <span text-color="gray">{esc(ipa)}</span>' if ipa and ipa != '—' else ''
        A(f'<li><b>{esc(name)}</b>{ipa_txt}　{esc(note)}（{esc(loc)}）</li>')
    A('</ul>')

    g_of = {}
    for gid, h2, short, loc, intro, ws in GROUPS:
        for w in ws:
            g_of[w] = CIRC[int(gid[1]) - 1]
    by_letter = {}
    for w in g_of:
        k = re.sub(r'[^a-z]', '', w.lower())[0]
        by_letter.setdefault(k, []).append(w)
    A('<h2>附 B · 字母索引（词 → 词群号）</h2>')
    A(f'<p>词后的圈号为所在词群（① 群 1 …… {CIRC[ng - 1]} 群 {ng}），可回到第 2 节对应词块。</p>')
    for k in sorted(by_letter):
        items = sorted(by_letter[k], key=lambda x: re.sub(r'[^a-z]', '', x.lower()))
        A(f'<p><b>{k.upper()}</b>　' + '　'.join(f'{esc(w)} <span text-color="gray">{g_of[w]}</span>' for w in items) + '</p>')

    A('<h2>附 C · 构词看板（几组最省事的词根词缀）</h2>')
    A('<ul>')
    for a, b, c in ROOTS:
        A(f'<li><b>{esc(a)}</b>　{esc(b)}　—　{esc(c)}</li>')
    A('</ul>')

    A('<h2>附 D · 设计参照（飞书云文档互链）</h2>')
    A('<p>这份文档的结构沿用 U2 样张 v4，每条设计都对应一份既有笔记里的做法：</p>')
    A('<ul>')
    for did, why in REFS:
        A(f'<li><cite type="doc" doc-id="{did}"/>　{esc(why)}</li>')
    A('</ul>')

    xml = '\n'.join(out)
    with open(OUT_XML, 'w', encoding='utf-8') as f:
        f.write(xml)
    print('written', OUT_XML, len(xml), 'chars')
    print('no-bold words:', nocolor)
    print('missing translations:', missing_tr)
    print('cards:', card_idx)
    print('group cnts:', scene_cnt)


if __name__ == '__main__':
    main()
