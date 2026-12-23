"""Parse answer-key tables from the Colab OCR dumps (question_bank/answer_keys/ocr/*.json) by POSITION:
each question-number token takes the answer-letter token nearest to its right on the same row.
Output: question_bank/answer_keys/parsed/<name>.json = list of tables {page, series, subject, paper, answers{n:letter}, expected, missing, suspicious}.
Usage: python -I src/keys_parse_ocr.py"""
import json, re, statistics
from pathlib import Path
SRC = Path('question_bank/answer_keys/ocr'); DST = Path('question_bank/answer_keys/parsed'); DST.mkdir(exist_ok=True, parents=True)
NUM = re.compile(r'^\.?(\d{1,3})[\.\)]?$'); LET = re.compile(r'^[\.\-/\s]*([ABCDabcd])[\.\-:;,\)\s\d]{0,2}$')
def tables(page):
    ws = page['words']; nums = []; lets = []
    for w in ws:
        x0, y0, x1, y1, t = w[:5]; t = t.strip(); cx = (x0 + x1) / 2; cy = (y0 + y1) / 2
        m = NUM.match(t)
        if m and 1 <= int(m.group(1)) <= 200: nums.append((int(m.group(1)), x0, x1, cy, y1 - y0))
        l = LET.match(t)
        if l: lets.append((l.group(1).upper(), x0, x1, cy, t))
        elif re.fullmatch(r'[ABCD]{2,}', t):  # several letters glued by OCR: leave to row logic
            pass
    return nums, lets
def parse_page(page):
    nums, lets = tables(page)
    if len(nums) < 20: return None
    hs = [n[4] for n in nums]; rowh = statistics.median(hs) * 1.1 if hs else 8
    ans = {}; sus = []
    used = set()
    for q, x0, x1, cy, h in sorted(nums, key=lambda n: (n[3], n[1])):
        cand = [(l[1] - x1, i) for i, l in enumerate(lets) if i not in used and abs(l[3] - cy) <= rowh * 0.75 and 0 <= l[1] - x1 < page['w'] / 9]
        if not cand: continue
        d, i = min(cand); used.add(i); letter = lets[i][0]
        if q in ans and ans[q] != letter: sus.append(q)
        elif q not in ans: ans[q] = letter
        if lets[i][4].strip(' .') != lets[i][0]: sus.append(q)  # OCR junk around the letter: double-check
    return ans, sorted(set(sus))
out_all = {}
for f in sorted(SRC.glob('*.json')):
    d = json.load(open(f, encoding='utf-8')); res = []
    for p in d['pages']:
        text = ' '.join(w[4] for w in p['words'])
        series = re.search(r'Series\s*[-:]?\s*([A-D])\b', text, re.I)
        r = parse_page(p)
        if not r: continue
        ans, sus = r
        mx = max(ans) if ans else 0
        exp = mx if mx in (100, 120, 150, 200) else (150 if mx > 120 else 120 if mx > 100 else 100)
        res.append({'page': p['page'], 'series': series.group(1).upper() if series else None, 'mechanical': bool(re.search(r'mechanical', text, re.I)),
                    'text_head': text[:120], 'answers': {str(k): v for k, v in sorted(ans.items())}, 'expected': exp,
                    'missing': [q for q in range(1, exp + 1) if q not in ans], 'suspicious': sus})
    (DST / f.name).write_text(json.dumps(res, ensure_ascii=False, indent=0), encoding='utf-8')
    print(f.stem, [(t['page'], t['series'], 'ME' if t['mechanical'] else '-', len(t['answers']), 'miss', len(t['missing'])) for t in res][:8])
