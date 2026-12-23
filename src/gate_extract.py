"""GATE ME pilot extractor. One image per question (the ground truth, includes figures), text and options as a convenience.
Text PDFs: positions from the PDF text layer. Scanned PDFs: positions from the Colab OCR dump (question_bank/gate/ocr/<name>.json).
Keys (2021-2026): official key PDF rows 'Q.No, Session, Type, Section, Key/Range, Marks, Negative'. No key => answer stays null, never guessed.
Usage: python -I src/gate_extract.py 2024 [ME2024]   -> question_bank/gate/papers/GATE-2024-ME.jsonl + crops/"""
import io, json, re, sys, os
from pathlib import Path
import fitz
from PIL import Image
sys.stdout.reconfigure(encoding='utf-8')
G = Path('question_bank/gate'); (G / 'crops').mkdir(parents=True, exist_ok=True); (G / 'papers').mkdir(exist_ok=True)
BASE = 'https://gate2027.iitm.ac.in/static/doc/download/'
KEYS = {'2021': 'Answer_keys2021/me_merged_2021.pdf', '2022': 'Answer_keys2022/me-merged_2022.pdf', '2023': 'Answer_keys2023/ME_ANS_GATE2023.pdf', '2024': '2024/MEFinalAnswerKey.pdf', '2025': '2025_Key/ME_Keys.pdf', '2026': '2026/Keys/ME_Keys.pdf'}
HEAD, FOOT = 56, 778
FOOT_RE = re.compile(r'^(ME\s*[\dIl|/]+\s*/?\s*\d*|Page\s+\d+\s+of\s+\d+|Organizing Institute.*|END OF THE QUESTION PAPER)\s*$', re.I)
PAGE_FOOT = {}; PAGE_HEAD = {}
def head(pi): return PAGE_HEAD.get(pi, HEAD)
def foot(pi): return PAGE_FOOT.get(pi, FOOT)

def lines_text(page):
    out = []
    for b in page.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            t = ''.join(s['text'] for s in l['spans']).strip()
            if t: out.append((l['bbox'][1], l['bbox'][3], l['bbox'][0], t))
    return sorted(out)
def lines_ocr(words):
    ws = sorted(words, key=lambda w: ((w[1] + w[3]) / 2, w[0])); rows = []
    for w in ws:
        cy = (w[1] + w[3]) / 2
        if rows and abs(rows[-1]['cy'] - cy) < (w[3] - w[1]) * 0.6: rows[-1]['w'].append(w)
        else: rows.append({'cy': cy, 'w': [w]})
    out = []
    for r in rows:
        r['w'].sort(key=lambda w: w[0]); out.append((min(w[1] for w in r['w']), max(w[3] for w in r['w']), r['w'][0][0], ' '.join(w[4] for w in r['w'])))
    return out

def parse_key(year):
    import requests
    f = G / 'keys' / f'ME_key_{year}.pdf'; f.parent.mkdir(exist_ok=True)
    if not f.exists(): f.write_bytes(requests.get(BASE + KEYS[year], timeout=90, headers={'User-Agent': 'Mozilla/5.0'}).content)
    rows = {}; toks = []
    for pg in fitz.open(f): toks += [t.strip() for t in pg.get_text().split('\n') if t.strip()]
    i = 0
    while i + 5 < len(toks):
        if re.fullmatch(r'\d{1,2}', toks[i]) and re.fullmatch(r'\d', toks[i + 1]) and toks[i + 2] in ('MCQ', 'MSQ', 'NAT') and toks[i + 3] in ('GA', 'ME'):
            j = i + 4; kv = [toks[j]]; j += 1
            # key may be a number/range ("1.5 to 1.7" or "1.5" "to" "1.7") -> collect tokens until a lone digit mark followed by a question number
            kv = [toks[i + 4]]; j = i + 5
            while j + 1 < len(toks) and not (re.fullmatch(r'[12]', toks[j]) and (re.fullmatch(r'\d{1,2}', toks[j + 1]) or toks[j + 1].startswith(('Mechanical', 'Final', 'Page')))): kv.append(toks[j]); j += 1
            if j + 1 >= len(toks) and len(kv) > 1 and re.fullmatch(r'[12]', kv[-1]): toks.append(kv.pop()); j = len(toks) - 1
            marks = int(toks[j]) if j < len(toks) and re.fullmatch(r'[12]', toks[j]) else None
            ty = toks[i + 2]; rows[(int(toks[i + 1]), int(toks[i]))] = {'session': int(toks[i + 1]), 'type': ty, 'section': toks[i + 3], 'key': ' '.join(kv), 'marks': marks, 'neg': ('1/3' if marks == 1 else '2/3') if ty == 'MCQ' and marks else '0'}
            i = j + 1
        else: i += 1
    return rows

def num_of(t):
    m = re.match(r'^[QO0][.\-]?\s*([0-9IlOo|!]{1,3})(?=[\s.:)]|$)', t)
    if not m or re.match(r'^[QO0]\.?\s*[0-9IlOo|!]{1,3}\s*(?:to|[-–—])\s*[QO0]', t): return None
    d = m.group(1).translate(str.maketrans('IlOo|!', '111001'))
    return int(d) if d.isdigit() and 0 < int(d) < 100 else None

def find_starts(pages_lines):
    """-> list of (page_index, y, kind, number, section, booklet); candidates matched in sequence so OCR noise is ignored.
    A new booklet starts when numbering restarts at 1 after a full paper (>=56)."""
    for pi, lines in enumerate(pages_lines):
        fy = [l[0] for l in lines if l[0] > 500 and FOOT_RE.match(l[3].strip())]
        PAGE_FOOT[pi] = min(fy) - 2 if fy else FOOT
        hy = [l[1] for l in lines if l[0] < 50]; PAGE_HEAD[pi] = max(hy) + 1 if hy else 8
    S = []; exp = 1; sect = 'GA'; gaps = []; bk = 1
    for pi, lines in enumerate(pages_lines):
        for y0, y1, x0, t in lines:
            if y0 < head(pi) or y0 > foot(pi): continue
            n = num_of(t) if x0 < 150 else None
            if n is not None:
                if n == 1 and exp >= 56: bk += 1; exp = 1; sect = 'GA'
                if exp <= n <= exp + 4 or (n == 1 and exp > 10 and sect == "GA"):
                    if n == 1 and exp > 10: sect = 'ME'
                    if n > exp: gaps.append((bk, exp, n))
                    S.append((pi, y0, 'q', n, sect, bk)); exp = n + 1
                continue
            if re.search(r'(?i)(common data|statement for linked).*\d+\s*(and|&|,)\s*\d+', t) and x0 < 200: S.append((pi, y0, 'ctx', 0, sect, bk)); continue
            if re.search(r'(?i)carry\s+(one|two)\s+mark|^General Aptitude|^Mechanical Engineering \(ME\)\s*$|^END OF THE QUESTION PAPER', t) and x0 < 200: S.append((pi, y0, 'hdr', 0, sect, bk))
    find_starts.gaps = gaps
    return S

def find_starts_nga(pl):
    S = find_starts(pl); return [x[:4] + ('ME' if x[4] == 'GA' else x[4], x[5]) for x in S]

def crop(doc, pi0, y0, pi1, y1, dpi=170):
    segs = []
    for pi in range(pi0, pi1 + 1):
        pg = doc[pi]; a = y0 if pi == pi0 else head(pi); b = y1 if pi == pi1 else foot(pi)
        if b - a < 6: continue
        pix = pg.get_pixmap(dpi=dpi, clip=fitz.Rect(30, max(a, 0), pg.rect.width - 30, min(b, pg.rect.height)))
        im = Image.open(io.BytesIO(pix.tobytes('png'))).convert('RGB')
        bb = im.convert('L').point(lambda v: 255 if v < 150 else 0).getbbox()   # ignore the pale watermark
        if not bb: continue
        im = im.crop((0, max(bb[1] - 10, 0), im.width, min(bb[3] + 10, im.height))); segs.append(im)
    if not segs: segs = [Image.new('RGB', (200, 40), 'white')]
    W = max(s.width for s in segs); H = sum(s.height for s in segs); im = Image.new('RGB', (W, H), 'white'); y = 0
    for s in segs: im.paste(s, (0, y)); y += s.height
    return im


def run_dump(year, name):
    """Online-exam dump format: 'Question Number : N ...' blocks, option rows drawn as images (green tick = correct option) on 2015."""
    doc = fitz.open(G / 'pdf' / 'ME' / f'{name}.pdf'); msess = re.search(r'_(\d)$', name); sess = int(msess.group(1)) if msess else None
    covers = [(pi, int(m.group(1))) for pi, p in enumerate(doc) for m in [re.search(r'SESSION - (\d)', p.get_text())] if m and len(p.get_text()) < 120]
    items = []   # (pi, y, n, type, marks, neg, optY, ansY)
    for pi, p in enumerate(doc):
        PAGE_FOOT[pi] = p.rect.height - 6; PAGE_HEAD[pi] = 0
        for l in lines_text(p):
            m = re.match(r'^Question Number\s*:\s*(\d+)', l[3])
            if m:
                ty = re.search(r'Question Type\s*:\s*(\w+)', l[3]); mk = re.search(r'Correct\s*:\s*(\d)\s+Wrong\s*:\s*(-?[\d.]+)', l[3])
                items.append({'pi': pi, 'y': l[0], 'n': int(m.group(1)), 'type': ty.group(1) if ty else None, 'cm': (int(mk.group(1)), mk.group(2)) if mk else None, 'opt': None, 'ans': None})
            elif items and re.match(r'^Options\s*:', l[3]) and items[-1]['opt'] is None and items[-1]['ans'] is None: items[-1]['opt'] = (pi, l[0])
            elif items and re.match(r'^Correct Answer\s*:', l[3]) and items[-1]['ans'] is None: items[-1]['ans'] = (pi, l[0], l[3])
    # booklets by restart
    bk = 1; prev = 0
    for it in items:
        if it['n'] <= prev and it['n'] == 1: bk += 1
        it['bk'] = bk; prev = it['n']
    byfile = {}
    for k, it in enumerate(items):
        nxt = items[k + 1] if k + 1 < len(items) else None
        pi0 = it['pi']; y0 = it['y']
        pi1, y1 = (nxt['pi'], nxt['y'] - 2) if nxt else (len(doc) - 1, doc[-1].rect.height - 6)
        if it['opt'] is not None: pi_s, y_s = it['opt'][0], it['opt'][1] - 1      # stem+options text ends where 'Options :' begins
        elif it['ans']: pi_s, y_s = it['ans'][0], it['ans'][1] - 1
        else: pi_s, y_s = pi1, y1
        if it['opt'] is None and not it['ans']: pi_s, y_s = pi1, y1
        sx = sess or ([c for cp, c in covers if cp <= pi0] or [it['bk'] if bk > 1 else None])[-1]
        tag = f'S{sx}-' if sx else ''
        n = it['n']; qid = f'GATE-{year}-{tag}ME-Q{n:03d}'; path = f'crops/{qid}.png'
        crop(doc, pi0, y0 + 12, pi_s, y_s).save(G / path, optimize=True)
        ty = it['type'] or ('NAT' if it['ans'] and it['opt'] is None else 'MCQ'); ans = None
        if it['ans']:
            pa, ya, ta = it['ans']; txt = [l[3] for l in lines_text(doc[pa]) if ya - 1 <= l[0] <= ya + 40]
            ans = re.sub(r'^Correct Answer\s*:\s*', '', ' '.join(txt)).strip() or None
        elif it['opt'] is not None:
            cand = []
            for pq in range(pi0, pi1 + 1):
                for i in doc[pq].get_image_info():
                    bb = i['bbox']; hh = bb[3] - bb[1]
                    if hh >= 30 or hh < 8: continue
                    if pq < it['opt'][0] or (pq == it['opt'][0] and bb[1] <= it['opt'][1]): continue
                    if pq == pi1 and pi1 != pi0 and bb[1] > y1 + 1: continue
                    if pq == pi0 == pi1 and bb[1] > y1 + 1: continue
                    cand.append((pq, bb))
            cand.sort(key=lambda c: (c[0], c[1][1])); rows = cand[:4]
            green = []
            for ri, (pq, bb) in enumerate(rows):
                im = Image.open(io.BytesIO(doc[pq].get_pixmap(dpi=60, clip=fitz.Rect(bb[0], bb[1], bb[0] + 120, bb[3])).tobytes('png'))).convert('RGB')
                px = list(im.getdata()); g = sum(1 for r_, g_, b_ in px if g_ > 140 and r_ < 110 and b_ < 120)
                if g > 6: green.append('ABCD'[ri])
            if len(rows) >= 4 and green: ans = ';'.join(green)
            if len(green) > 1: ty = 'MSQ'
        marks = it['cm'][0] if it['cm'] else (1 if (n <= 5 or 11 <= n <= 35) else 2)
        neg = it['cm'][1].lstrip('-') if it['cm'] else (('1/3' if marks == 1 else '2/3') if ty == 'MCQ' else '0')
        r = {'id': qid, 'exam': 'GATE', 'year': int(year), 'paper': 'ME', 'session': sx, 'booklet': it['bk'], 'section': 'GA' if n <= 10 else 'ME', 'q_no': n, 'type': ty, 'marks': marks, 'negative': neg, 'answer': ans,
             'marks_to_all': False, 'stem': '', 'options': {}, 'crop_path': path, 'pages': [pi0 + 1, pi1 + 1], 'source_tier': 'A', 'answer_source': 'exam-server master paper (tick/answer shown in the official dump)' if ans else None, 'source_file': f'{name}.pdf', 'text_source': 'none'}
        byfile.setdefault(tag, []).append(r)
    for tag, rr in byfile.items():
        (G / 'papers' / f'GATE-{year}-{tag}ME.jsonl').write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in rr) + '\n', encoding='utf-8')
        print(f'{year} {name} {tag or "-"}: {len(rr)} questions, with answer {sum(1 for r in rr if r["answer"])}')

def run(year, name=None, ocr=None):
    name = name or f'ME{year}'
    if not ocr and sum(len(re.findall(r'Question Number\s*:\s*\d+', p.get_text())) for p in fitz.open(G / 'pdf' / 'ME' / f'{name}.pdf')) > 30: return run_dump(year, name)
    name = name or f'ME{year}'; doc = fitz.open(G / 'pdf' / 'ME' / f'{name}.pdf')
    if ocr:
        pages_lines = []
        for pgd, pg in zip(json.load(open(next((G / d for d in ((os.environ['GATE_OCR'],) if os.environ.get('GATE_OCR') else ('ocr3', 'ocr2', 'ocr')) if (G / d / f'{name}.json').exists())) / f'{name}.json', encoding='utf-8'))['pages'], doc):
            k = pg.rect.width / pgd['w']
            pages_lines.append(lines_ocr([[w[0] * k, w[1] * k, w[2] * k, w[3] * k, w[4]] for w in pgd['words'] if len(w) >= 5 and (len(w) < 6 or w[5] > 0.3)]))
    else: pages_lines = [lines_text(p) for p in doc]
    vf = G / 'vlm_labels' / f'{name}.json'
    if ocr and vf.exists():   # question labels the OCR missed, read by the vision model (page, number, y in points)
        have = {pi: {num_of(t) for _, _, x0, t in L if x0 < 150} for pi, L in enumerate(pages_lines)}
        for pi, n, y1, y2 in json.load(open(vf)):
            if n not in have.get(pi, set()): pages_lines[pi].append((y1, y2, 60.0, f'Q.{n} ')); pages_lines[pi].sort()
    S = find_starts(pages_lines) if int(year) >= 2012 else find_starts_nga(pages_lines); qs = [(i, s) for i, s in enumerate(S) if s[2] == 'q']
    allkey = parse_key(year) if year in KEYS else {}
    msess = re.search(r'_(\d)$', name); sess = int(msess.group(1)) if msess else None
    covers = [(pi, int(m.group(1))) for pi, p in enumerate(doc) for m in [re.search(r'SESSION - (\d)', p.get_text())] if m and len(p.get_text()) < 120]
    nbook = max((x[5] for x in S), default=1)
    def session_of(pi, bk):
        if sess: return sess
        c = [k for cp, k in covers if cp <= pi]
        return c[-1] if c else (bk if nbook > 1 else None)
    def tag_of(sx, bk): return f'S{sx}-' if sx else (f'B{bk}-' if nbook > 1 else '')
    ctxmap = {}
    for i, x in enumerate(S):
        if x[2] != 'ctx': continue
        nq = [j for j in range(i + 1, len(S)) if S[j][2] == 'q'][:2]
        if len(nq) == 2 and nq[0] == i + 1:
            ctxmap[nq[1]] = (x[0], x[1], S[nq[0]][0], S[nq[0]][1] - 3)
            ctxmap[nq[0]] = ctxmap[nq[1]]
    restart_b = {x[5] for _, x in qs if x[4] == 'ME' and x[3] == 1} if int(year) >= 2012 else set()
    byfile = {}; recs = []
    for k, (i, s, sect) in enumerate([(i, s_, s_[4]) for i, s_ in qs]):
        pi0, y0 = s[0], s[1]; bk = s[5]; nxt = S[i + 1] if i + 1 < len(S) else None
        pi1, y1 = (nxt[0], nxt[1] - 3) if nxt else (len(doc) - 1, foot(len(doc) - 1))
        if pi1 < pi0 or (pi1 == pi0 and y1 <= y0): continue
        if nxt and nxt[5] != bk and nxt[0] != pi0 or (nxt and nxt[5] != bk): pass
        sx = session_of(pi0, bk); tag = tag_of(sx, bk)
        sessions = sorted({kk[0] for kk in allkey}); use = sx if sx in sessions else (sessions[0] if len(sessions) == 1 else None)
        key = {kk[1]: v for kk, v in allkey.items() if use is None or kk[0] == use}
        qno = s[3] + 10 if (sect == 'ME' and bk in restart_b) else s[3]
        qid = f'GATE-{year}-{tag}ME-Q{qno:03d}'; path = f'crops/{qid}.png'
        im = crop(doc, pi0, y0 - 3, pi1, y1)
        c = ctxmap.get(i)
        if c:   # shared 'common data' / 'linked answer' statement goes on top of both questions of the pair
            top = crop(doc, c[0], c[1] - 3, c[2], c[3]); W = max(top.width, im.width); j = Image.new('RGB', (W, top.height + im.height), 'white'); j.paste(top, (0, 0)); j.paste(im, (0, top.height)); im = j
        im.save(G / path, optimize=True)
        txt = []
        for pi in range(pi0, pi1 + 1):
            for ly0, ly1, lx0, t in pages_lines[pi]:
                a = y0 - 3 if pi == pi0 else head(pi); b = y1 if pi == pi1 else foot(pi)
                if a <= ly0 <= b: txt.append(t)
        body = re.sub(r'^Q\.?\s*\d{1,2}\s*', '', ' '.join(txt)); parts = re.split(r'\(([A-D])\)', body)
        stem = parts[0].strip(); opts = {parts[j]: parts[j + 1].strip() for j in range(1, len(parts) - 1, 2)} if len(parts) > 2 else {}
        kk = key.get(qno, {})
        r = {'id': qid, 'exam': 'GATE', 'year': int(year), 'paper': 'ME', 'session': kk.get('session') or sx, 'booklet': bk, 'section': kk.get('section') or sect, 'q_no': qno, 'number_in_section': s[3],
                     'type': kk.get('type') or ('NAT' if not opts else 'MCQ'), 'marks': kk.get('marks'), 'negative': kk.get('neg'), 'answer': kk.get('key'), 'marks_to_all': bool(kk.get('key') and kk['key'].upper() in ('MTA', 'BONUS')),
                     'stem': stem[:1500], 'options': opts, 'crop_path': path, 'pages': [pi0 + 1, pi1 + 1], 'source_tier': 'A', 'source_file': f'{name}.pdf', 'text_source': 'ocr' if ocr else 'pdf'}
        byfile.setdefault(tag, []).append(r); recs.append(r)
    for tag, rr in byfile.items():
        (G / 'papers' / f'GATE-{year}-{tag}ME.jsonl').write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in rr) + '\n', encoding='utf-8')
    key = allkey
    print(f'{year} {name}: parts', {t or "-": len(v) for t, v in byfile.items()}, 'gaps', find_starts.gaps)
    nk = sum(1 for r in recs if r['answer'])
    print(f'{year}: {len(recs)} questions, key rows {len(key)}, with answer {nk}, types', {t: sum(1 for r in recs if r["type"] == t) for t in ("MCQ", "MSQ", "NAT")})
    return recs
if __name__ == '__main__':
    y = sys.argv[1]; run(y, sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith('--') else None, ocr='--ocr' in sys.argv)
