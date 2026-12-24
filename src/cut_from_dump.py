"""Cut missing-question crops from page-OCR dumps (Kaggle ese-ocr) + local PDFs. Light CPU work only."""
import json, re, glob, os, sys, io
import fitz
from PIL import Image
DPI = 200; K = DPI / 72
SRC = 'question_bank/_kaggle/ese-source/pdf/'; OUT = 'question_bank/_kaggle/find3/'; os.makedirs(OUT + 'img', exist_ok=True)
miss = json.load(open('question_bank/_kaggle/ese-missing/missing.json')); got = set(json.load(open('question_bank/audit/found_ids.json')))
miss = [m for m in miss if m['id'] not in got]
dumps = {os.path.basename(f)[:-5]: json.load(open(f, encoding='utf-8')) for f in glob.glob('question_bank/_kaggle/eo/eseocr/*.json')}
docs = {}; cache = {}
def page(fn, p):
    key = (fn, p)
    if key in cache: return cache[key]
    d = dumps[fn[:-4]]; pg = next((x for x in d['pages'] if x['page'] == p), None)
    if not pg: return None
    doc = docs.setdefault(fn, fitz.open(SRC + fn)); im = Image.open(io.BytesIO(doc[p - 1].get_pixmap(dpi=DPI).tobytes('png'))).convert('RGB')
    lines = [(w[0] * K, w[1] * K, w[2] * K, w[3] * K, w[4]) for w in pg['words']]
    cache[key] = {'im': im, 'W': im.width, 'H': im.height, 'lines': lines}
    if len(cache) > 60: cache.pop(next(iter(cache)))
    return cache[key]
def labels(pg, E):
    W = pg['W']; c = []
    for x0, y0, x1, y1, t in pg['lines']:
        m = re.match(r'^\s*(?:Q\s*[.:\-]?\s*)?(\d{1,3})\s*[.):\-]?\s*(\S.*)?$', t)
        if m and int(m.group(1)) in E and (len(t.strip()) < 8 or re.match(r'^\s*(?:Q\s*[.:\-]?\s*)?\d{1,3}\s*[.):\-]', t)):
            c.append({'n': int(m.group(1)), 'col': 0 if x0 < 0.5 * W else 1, 'x0': x0, 'y0': y0, 'y1': y1})
    keep = []
    for col in (0, 1):
        cc = [l for l in c if l['col'] == col]
        if not cc: continue
        xs = sorted(l['x0'] for l in cc); med = xs[len(xs) // 2] if len(xs) > 2 else xs[0]
        keep += [l for l in cc if abs(l['x0'] - med) < 0.035 * W]
    best = {}
    for l in sorted(keep, key=lambda l: (l['col'], l['y0'])): best.setdefault(l['n'], l)
    return sorted(best.values(), key=lambda l: (l['col'], l['y0']))
def colbox(pg, col):
    W = pg['W']; L = [l for l in pg['lines'] if len(l[4].strip()) > 3 and 0.04 * pg['H'] < l[1] < 0.95 * pg['H']]
    c0 = [l for l in L if (l[0] + l[2]) / 2 < 0.5 * W]; c1 = [l for l in L if (l[0] + l[2]) / 2 >= 0.5 * W]
    if len(c0) < 3 or len(c1) < 3: return (int(0.02 * W), int(0.505 * W)) if col == 0 else (int(0.495 * W), int(0.98 * W))
    r0 = sorted(l[2] for l in c0)[int(0.9 * (len(c0) - 1))]; l1 = sorted(l[0] for l in c1)[int(0.1 * (len(c1) - 1))]; g = (r0 + l1) / 2
    if col == 0: return (max(0, int(min(l[0] for l in c0) - 14)), int(min(max(l[2] for l in c0) + 14, g)))
    return (int(max(min(l[0] for l in c1) - 14, g)), min(W, int(max(l[2] for l in c1) + 14)))
def body_bottom(pg, col):
    W, H = pg['W'], pg['H']; ys = [l[3] for l in pg['lines'] if (l[0] < 0.5 * W) == (col == 0) and l[3] < 0.955 * H]
    return int(max(ys) + 8) if ys else int(0.95 * H)
def seg(pg, col, ya, yb):
    a, b = colbox(pg, col); return pg['im'].crop((a, max(int(ya), 0), b, min(int(yb), pg['H'])))
def top_cont(pg, col, labs):
    H = pg['H']; first = [l for l in labs if l['col'] == col]; yb = first[0]['y0'] - 6 if first else body_bottom(pg, col); top = 0.055 * H
    return seg(pg, col, top, yb) if yb - top > 0.035 * H else None
ok = 0; status = []
for t in miss:
    fn = t['file']; n = t['number']
    if fn[:-4] not in dumps: status.append({'id': t['id'], 'status': 'no dump'}); continue
    npg = len(dumps[fn[:-4]]['pages']); guess = max(1, min(npg, round(1 + n / t['total'] * (npg - 1)))); res = {'id': t['id'], 'status': 'label_not_found'}
    for p in sorted(range(1, npg + 1), key=lambda p: abs(p - guess)):
        pg = page(fn, p)
        if not pg: continue
        labs = labels(pg, set(range(1, 200))); me = [l for l in labs if l['n'] == n]
        if not me: continue
        me = me[0]; same = [l for l in labs if l['col'] == me['col'] and l['y0'] > me['y0'] + 5]
        yb = same[0]['y0'] - 6 if same else body_bottom(pg, me['col'])
        segs = [seg(pg, me['col'], me['y0'] - 8, yb)]; cont = 'none'
        if not same:
            if me['col'] == 0:
                c = top_cont(pg, 1, labs)
                if c is not None: segs.append(c); cont = 'right column'
            else:
                nx = page(fn, p + 1)
                if nx:
                    c = top_cont(nx, 0, labels(nx, set(range(1, 200))))
                    if c is not None: segs.append(c); cont = 'next page'
        w = max(s.width for s in segs); im = Image.new('RGB', (w, sum(s.height for s in segs) + 8 * (len(segs) - 1)), 'white'); y = 0
        for s in segs: im.paste(s, (0, y)); y += s.height + 8
        if im.width > 1500: im = im.resize((1500, int(im.height * 1500 / im.width)))
        im.save(OUT + 'img/' + t['id'] + '.jpg', quality=88); res = {'id': t['id'], 'status': 'cut', 'page': p, 'col': me['col'], 'continues': cont, 'h': im.height}; ok += 1; break
    status.append(res)
json.dump(status, open(OUT + 'status.json', 'w')); print('cut', ok, 'of', len(miss))
