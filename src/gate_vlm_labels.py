"""Turn Colab vision output (question labels per page) into question_bank/gate/vlm_labels/<paper>.json = [[page_idx, n, y1_pt, y2_pt], ...]"""
import json, re, sys, fitz
from pathlib import Path
G = Path('question_bank/gate'); (G / 'vlm_labels').mkdir(exist_ok=True)
by = {}
for l in open(sys.argv[1], encoding='utf-8'):
    r = json.loads(l)
    if r['kind'] != 'paper': continue
    doc = by.setdefault(r['name'], fitz.open(G / 'pdf' / 'ME' / f"ME{r['name']}.pdf"))
    k = doc[r['page'] - 1].rect.height / r['h']; out = by.setdefault(r['name'] + '_out', [])
    for ln in r['raw'].splitlines():
        m = re.match(r'^\s*Q\.?\s*\d+\s*\|\s*(\d{1,3})\s*\|\s*(\d+)\s*\|\s*(\d+)', ln)
        if m: out.append([r['page'] - 1, int(m.group(1)), round(int(m.group(2)) * k, 1), round(int(m.group(3)) * k, 1)])
for n in [x for x in by if not x.endswith('_out') and (x + '_out') in by]:
    json.dump(by[n + '_out'], open(G / 'vlm_labels' / f'ME{n}.json', 'w')); print(n, len(by[n + '_out']), 'labels')
