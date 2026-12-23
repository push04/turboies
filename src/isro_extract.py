"""ISRO Scientist/Engineer SC (Mechanical) extractor. Papers are bilingual two-column (Hindi left, English right): crop the English column, one image per question.
Key PDF rows (by position): A-series number, answer, then numbers in B..E series. Usage: python -I src/isro_extract.py 2025 <paper.pdf> [<key.pdf>]"""
import io, json, re, sys
from pathlib import Path
import fitz
from PIL import Image
sys.stdout.reconfigure(encoding='utf-8')
O = Path('question_bank/other'); (O / 'crops').mkdir(exist_ok=True, parents=True); (O / 'papers').mkdir(exist_ok=True)

def parse_key(path):
    rows = {}; part = 'A'
    for pg in fitz.open(path):
        lines = {}
        for w in pg.get_text('words'): lines.setdefault(round(w[1] / 3), []).append(w)
        for k in sorted(lines):
            ws = sorted(lines[k], key=lambda w: w[0]); t = [w[4].strip() for w in ws]
            if re.search(r'PART\s*B', ' '.join(t)): part = 'B'
            if len(t) >= 3 and re.fullmatch(r'\d{1,3}\.', t[0]) and re.fullmatch(r'\(?\*?[a-dA-D]\)?\*?|\(\*\)|\*|[a-d]', t[1].lower() if len(t[1]) < 5 else 'zz'):
                rows[int(t[0][:-1])] = {'key': t[1].strip('()*').lower() or None, 'excluded': '*' in t[1], 'map': t[2:], 'part': part}
    return rows

def english_lines(pg):
    mid = pg.rect.width / 2; out = []
    for b in pg.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            t = ''.join(s['text'] for s in l['spans']).strip()
            if t: out.append((l['bbox'][1], l['bbox'][3], l['bbox'][0], t))
    return sorted(out), mid

def run(year, paper, key=None):
    doc = fitz.open(paper); keys = [k for k in (key.split(',') if key else [])]   # latest version FIRST
    allk = [parse_key(k) for k in keys]; keyrows = {}
    for n in sorted({n for a in allk for n in a}):
        hist = [(Path(keys[i]).name, a[n]['key']) for i, a in enumerate(allk) if n in a]
        top = dict(hist and next(a[n] for a in allk if n in a)); top['version'] = hist[0][0]; top['history'] = hist; keyrows[n] = top
    pages = []; heads = []; foots = []
    for pg in doc:
        L, mid = english_lines(pg); pages.append((L, mid))
        h = [l[1] for l in L if re.search(r'SCIENTIST/ENGINEER|WRITTEN TEST', l[3]) and l[0] < 220]
        heads.append(max(h) + 8 if h else 150)
        f = [l[0] for l in L if re.search(r'ICRB-|Scientist/Engineer .SC. \(Mechanical\)', l[3]) and l[0] > 600]
        foots.append(min(f) - 4 if f else pg.rect.height - 60)
    S = []; exp = 1
    for pi, (L, mid) in enumerate(pages):
        for y0, y1, x0, t in L:
            if y0 < heads[pi] or y0 > foots[pi] or x0 < mid - 5 or x0 > mid + 70: continue
            m = re.match(r"^(\d{1,3})\.(\s|$)", t)
            if m and int(m.group(1)) in (exp, exp + 1): S.append((pi, y0, int(m.group(1)))); exp = int(m.group(1)) + 1
    recs = []; W = doc[0].rect.width
    for k, (pi, y0, n) in enumerate(S):
        nx = S[k + 1] if k + 1 < len(S) else None
        pi1, y1 = (nx[0], nx[1] - 3) if nx else (len(doc) - 1, foots[-1])
        segs = []; txt = []
        for p in range(pi, pi1 + 1):
            pg = doc[p]; mid = pg.rect.width / 2; a = y0 - 3 if p == pi else heads[p]; b = y1 if p == pi1 else foots[p]
            if b - a < 6: continue
            pix = pg.get_pixmap(dpi=170, clip=fitz.Rect(mid - 6, a, pg.rect.width - 25, b)); im = Image.open(io.BytesIO(pix.tobytes('png'))).convert('RGB')
            bb = im.convert('L').point(lambda v: 255 if v < 150 else 0).getbbox()
            if bb: segs.append(im.crop((0, max(bb[1] - 8, 0), im.width, min(bb[3] + 8, im.height))))
            txt += [l[3] for l in pages[p][0] if a <= l[0] <= b and l[2] >= mid - 5]
        if not segs: continue
        w = max(s.width for s in segs); im = Image.new('RGB', (w, sum(s.height for s in segs)), 'white'); y = 0
        for s in segs: im.paste(s, (0, y)); y += s.height
        qid = f'ISRO-{year}-ME-Q{n:03d}'; im.save(O / 'crops' / f'{qid}.png', optimize=True)
        body = re.sub(r'^\d{1,3}\.\s*', '', ' '.join(txt)); parts = re.split(r'\(([a-d])\)', body)
        kr = keyrows.get(n, {})
        recs.append({'id': qid, 'exam': 'ISRO Scientist/Engineer SC (Mechanical)', 'year': int(year), 'paper': 'ME', 'set': 'A', 'q_no': n, 'type': 'MCQ', 'answer': kr.get('key'),
                     'excluded_from_evaluation': kr.get('excluded', False), 'answer_version': kr.get('version'), 'answer_history': kr.get('history'), 'answer_changed': len({h[1] for h in kr.get('history', [])}) > 1, 'other_set_numbers': kr.get('map'), 'stem': parts[0].strip()[:1500],
                     'options': {parts[j]: parts[j + 1].strip() for j in range(1, len(parts) - 1, 2)} if len(parts) > 2 else {}, 'crop_path': f'crops/{qid}.png', 'source_tier': 'A', 'source_file': Path(paper).name, 'key_file': key})
    (O / 'papers' / f'ISRO-{year}-ME.jsonl').write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in recs) + '\n', encoding='utf-8')
    print(f'{year}: {len(recs)} questions (numbers {S[0][2] if S else None}..{S[-1][2] if S else None}), key rows {len(keyrows)}, with answer {sum(1 for r in recs if r["answer"])}')
if __name__ == '__main__': run(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
