# -*- coding: utf-8 -*-
"""通用配图流水线（U3/U5/U8 共用）。
用法: python vocab_img.py <unit> <stage>
  fetch-word  读 u<unit>_queries.py 的 QUERIES_ZH -> candidates.json
  thumbs      下载每词前 6 张缩略图 -> thumbs/NN_k.jpg，并出 sheet_*.jpg（14 词/张）
  fetch-fix   读同文件的 FIX_ZH -> candidates_fix.json + fix_NN_k.jpg + fix_sheet.jpg
  scene-fetch 读 u<unit>_data.py 的 SCENE_Q -> draft/img/scene360_<unit>/candidates.json + 拼图
  scene-save  读 u<unit>_scene_pick.py 的 PICK -> final/G1..G7.jpg（16:9）+ picked.json

配图权重（默认网图）：
  web（默认）  只用本脚本走 360 图片搜索，人工看图挑图；
  mixed        网图为主，个别词/场景用 image_gen 生图，放到 draft/img/gen_<unit>/<file>.jpg，
               词卡 PICKS 写 ('gen', '<file>.jpg')，场景 picked.json 里 site 写 'AI 生成'；
  gen          全量生图：跳过本脚本的 fetch/thumbs，直接用 image_gen 出图后按上面路径落盘。
"""
import json, os, io, sys, time, importlib, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DRAFT = os.path.join(ROOT, 'draft')
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36',
      'Accept-Language': 'zh-CN,zh;q=0.9', 'Referer': 'https://image.so.com/'}

unit = sys.argv[1]
stage = sys.argv[2]
U = unit.lower()
W360 = os.path.join(DRAFT, 'img', f'{U}word360')
SCENE = os.path.join(DRAFT, 'img', f'scene360_{U}')
CAND = os.path.join(W360, 'candidates.json')
CAND_FIX = os.path.join(W360, 'candidates_fix.json')
THUMB = os.path.join(W360, 'thumbs')


def so(q, n=16):
    u = 'https://image.so.com/j?' + urllib.parse.urlencode({'q': q, 'sn': 0, 'pn': n})
    raw = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=20).read().decode('utf-8', 'ignore')
    j = json.loads(raw)
    return [{'title': x.get('title'), 'img': x.get('img'), 'thumb': x.get('thumb'), 'thumb_bak': x.get('thumb_bak'),
             'site': x.get('site'), 'link': x.get('link'), 'w': x.get('width'), 'h': x.get('height')} for x in j.get('list', [])]


def font(size=13):
    try:
        return ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', size)
    except Exception:
        return ImageFont.load_default()


def fetch_word():
    os.makedirs(W360, exist_ok=True)
    mod = importlib.import_module(f'{U}_queries')
    Q = mod.QUERIES_ZH
    res = json.load(open(CAND, encoding='utf-8')) if os.path.exists(CAND) else {}
    todo = [w for w in Q if w not in res or len(res[w].get('items', [])) < 6]
    print('todo', len(todo), flush=True)
    for i, w in enumerate(todo, 1):
        q = Q[w]; r = []
        for _ in range(4):
            try:
                r = so(q)
                if len(r) >= 4:
                    break
            except Exception as e:
                print('  err', w, e, flush=True)
            time.sleep(2.5)
        res[w] = {'q': q, 'items': r[:12]}
        print(i, w, len(r), flush=True)
        json.dump(res, open(CAND, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        time.sleep(2.0)
    print('done', len(res))


def dl_thumb(args):
    path, url = args
    if os.path.exists(path) and os.path.getsize(path) > 500:
        return True
    try:
        b = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=15).read()
        im = Image.open(io.BytesIO(b)).convert('RGB'); im.thumbnail((300, 200)); im.save(path, 'JPEG', quality=80)
        return True
    except Exception:
        return False


def thumbs():
    os.makedirs(THUMB, exist_ok=True)
    cand = json.load(open(CAND, encoding='utf-8'))
    words = list(cand.keys())
    jobs = []
    for i, w in enumerate(words, 1):
        for k, it in enumerate(cand[w]['items'][:6]):
            u = it.get('thumb') or it.get('thumb_bak') or it.get('img')
            if u:
                jobs.append((os.path.join(THUMB, f'{i:02d}_{k}.jpg'), u))
    with ThreadPoolExecutor(max_workers=8) as ex:
        ok = list(ex.map(dl_thumb, jobs))
    print('thumbs', sum(ok), '/', len(jobs))
    f = font(13)
    TW, TH, per = 150, 100, 14
    for p in range(0, len(words), per):
        chunk = words[p:p + per]
        sheet = Image.new('RGB', (110 + 6 * TW + 10, len(chunk) * (TH + 8) + 10), 'white')
        d = ImageDraw.Draw(sheet)
        for r, w in enumerate(chunk):
            i = p + r + 1; y = 6 + r * (TH + 8)
            d.text((4, y + 30), f'{i} {w[:14]}', fill='black', font=f)
            for k in range(6):
                fp = os.path.join(THUMB, f'{i:02d}_{k}.jpg'); x = 110 + k * TW
                if os.path.exists(fp):
                    try:
                        im = Image.open(fp); im.thumbnail((TW - 4, TH - 4)); sheet.paste(im, (x + 2, y + 2))
                    except Exception:
                        pass
                d.rectangle([x, y, x + TW - 1, y + TH - 1], outline='#cccccc')
                d.text((x + 4, y + 4), str(k), fill='red', font=f)
        outp = os.path.join(W360, f'sheet_{p // per + 1}.jpg')
        sheet.save(outp, 'JPEG', quality=82)
        print('sheet', outp, sheet.size)


def fetch_fix():
    mod = importlib.import_module(f'{U}_queries')
    FIX = getattr(mod, 'FIX_ZH', {})
    if not FIX:
        print('no FIX_ZH'); return
    res = {}
    for w, q in FIX.items():
        r = []
        for _ in range(4):
            try:
                r = so(q)
                if len(r) >= 4:
                    break
            except Exception as e:
                print('  err', w, e, flush=True)
            time.sleep(2.5)
        res[w] = {'q': q, 'items': r[:12]}
        print(w, len(r), flush=True)
        time.sleep(2.0)
    json.dump(res, open(CAND_FIX, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    words = list(res.keys())
    for i, w in enumerate(words, 1):
        for k, it in enumerate(res[w]['items'][:6]):
            u = it.get('thumb') or it.get('thumb_bak') or it.get('img')
            fp = os.path.join(THUMB, f'fix_{i:02d}_{k}.jpg')
            if os.path.exists(fp) or not u:
                continue
            dl_thumb((fp, u))
    f = font(13); TW, TH = 150, 100
    sheet = Image.new('RGB', (110 + 6 * TW + 10, len(words) * (TH + 8) + 10), 'white')
    d = ImageDraw.Draw(sheet)
    for r, w in enumerate(words):
        i = r + 1; y = 6 + r * (TH + 8)
        d.text((4, y + 30), f'{i} {w[:14]}', fill='black', font=f)
        for k in range(6):
            fp = os.path.join(THUMB, f'fix_{i:02d}_{k}.jpg'); x = 110 + k * TW
            if os.path.exists(fp):
                im = Image.open(fp); im.thumbnail((TW - 4, TH - 4)); sheet.paste(im, (x + 2, y + 2))
            d.rectangle([x, y, x + TW - 1, y + TH - 1], outline='#cccccc')
            d.text((x + 4, y + 4), str(k), fill='red', font=f)
    outp = os.path.join(W360, 'fix_sheet.jpg'); sheet.save(outp, 'JPEG', quality=82)
    print('fix sheet', outp, sheet.size)


def scene_fetch():
    os.makedirs(SCENE, exist_ok=True)
    mod = importlib.import_module(f'{U}_data')
    Q = mod.SCENE_Q
    allr = {}
    for gid, q in Q.items():
        try:
            r = so(q)
        except Exception as e:
            print(gid, 'err', e); r = []
        keep = []
        for it in r:
            try:
                w, h = int(it.get('w') or 0), int(it.get('h') or 0)
            except Exception:
                w = h = 0
            if w >= 600 and h >= 300 and (w / max(h, 1)) >= 1.2:
                keep.append(it)
        allr[gid] = {'q': q, 'items': keep[:8]}
        print(gid, q, len(r), '->', len(keep), flush=True)
        time.sleep(2)
    json.dump(allr, open(os.path.join(SCENE, 'candidates.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    tb = os.path.join(SCENE, 'thumbs'); os.makedirs(tb, exist_ok=True)
    for gid, dd in allr.items():
        for k, it in enumerate(dd['items']):
            fp = os.path.join(tb, f'{gid}_{k}.jpg')
            if os.path.exists(fp):
                continue
            for u in [it.get('thumb'), it.get('img')]:
                if not u:
                    continue
                try:
                    b = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=15).read()
                    im = Image.open(io.BytesIO(b)).convert('RGB'); im.thumbnail((300, 200)); im.save(fp, 'JPEG', quality=80)
                    break
                except Exception:
                    pass
    f = font(14); TW, TH = 300, 200
    W = 120 + 4 * (TW + 6) + 10; H = len(Q) * (TH + 10) + 10
    sheet = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(sheet)
    for r, gid in enumerate(Q):
        y = 6 + r * (TH + 10)
        d.text((4, y + 80), gid, fill='black', font=f)
        for k in range(4):
            fp = os.path.join(tb, f'{gid}_{k}.jpg'); x = 120 + k * (TW + 6)
            if os.path.exists(fp):
                im = Image.open(fp); im.thumbnail((TW - 4, TH - 4)); sheet.paste(im, (x + 2, y + 2))
            d.rectangle([x, y, x + TW - 1, y + TH - 1], outline='#cccccc')
            d.text((x + 6, y + 4), str(k), fill='red', font=f)
    sp = os.path.join(SCENE, 'sheet_scene.jpg'); sheet.save(sp, 'JPEG', quality=85)
    print('sheet', sp, sheet.size)


def scene_save():
    import re
    mod = importlib.import_module(f'{U}_data')
    picks = dict(getattr(mod, 'SCENE_PICK', {}))  # may be overridden by u<unit>_scene_pick.py
    try:
        pk = importlib.import_module(f'{U}_scene_pick')
        picks.update(pk.PICK)
    except Exception:
        pass
    FINAL = os.path.join(SCENE, 'final'); os.makedirs(FINAL, exist_ok=True)
    C = json.load(open(os.path.join(SCENE, 'candidates.json'), encoding='utf-8'))
    info = {}
    for gid, k in picks.items():
        it = C[gid]['items'][k]
        im = None
        for u in [it.get('img'), it.get('thumb_bak'), it.get('thumb')]:
            if not u:
                continue
            for att in range(3):
                try:
                    b = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=25).read()
                    im = Image.open(io.BytesIO(b)).convert('RGB'); break
                except Exception as e:
                    print('  retry', gid, type(e).__name__)
            if im:
                break
        if im is None:
            print('FAILED', gid); continue
        w, h = im.size
        tw = w; th = int(w * 9 / 16)
        if th > h:
            th = h; tw = int(h * 16 / 9)
        left = (w - tw) // 2; top = (h - th) // 2
        im = im.crop((left, top, left + tw, top + th))
        if im.width > 1280:
            im = im.resize((1280, 720), Image.LANCZOS)
        fp = os.path.join(FINAL, gid + '.jpg'); im.save(fp, 'JPEG', quality=88)
        site = (it.get('site') or '').replace('www.', '')
        info[gid] = {'site': site, 'title': it.get('title'), 'orig': [w, h]}
        print(gid, k, site, it.get('title'), (w, h), '->', im.size)
    json.dump(info, open(os.path.join(SCENE, 'picked.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    {'fetch-word': fetch_word, 'thumbs': thumbs, 'fetch-fix': fetch_fix, 'scene-fetch': scene_fetch, 'scene-save': scene_save}[stage]()
