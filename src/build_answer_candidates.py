"""Answer candidates for ESE: accepted only where (1) the paper's cover series is known, (2) the key table for THAT series and paper is identified by its printed heading,
(3) two independent readings (OCR parser + vision model) agree. Disagreements and missing keys stay empty. Output: question_bank/answer_keys/candidates.jsonl"""
import os, json, re, glob, collections, sys
sys.stdout.reconfigure(encoding='utf-8')
K = 'question_bank/answer_keys'
cover = {}
for l in open('question_bank/_kaggle/covers_out/covers.jsonl', encoding='utf-8'):
    r = json.loads(l)
    try: j = json.loads(re.sub(r'^```(?:json)?|```$', '', r['raw'].strip(), flags=re.M).strip())
    except Exception: continue
    if r['page'] == 1 and isinstance(j.get('series'), str) and j['series'] in ('A', 'B', 'C', 'D'): cover.setdefault(r['file'], collections.Counter())[j['series']] += 1
m = re.compile(r'ESE_(\d{4})_ME_(?:Objective_)?(?:Paper(\d)|Prelims)')
series_of = {}
for f, c in cover.items():
    mm = m.search(f)
    if mm: series_of[(int(mm.group(1)), int(mm.group(2) or 2))] = c.most_common(1)[0][0]   # 2021 prelims file = Mechanical paper 2
vl = {}
for l in open(K + '/keys_vlm.jsonl', encoding='utf-8'):
    r = json.loads(l)
    try: vl[(r['name'], r['page'])] = json.loads(re.sub(r'^```(?:json)?|```$', '', r['raw'].strip(), flags=re.M).strip())
    except Exception: pass
# (key file, paper, page -> series) from table order A,B,C,D inside each quartet
layout = {'2013_all': {1: 5, 2: 9}, '2014_all': {1: 13, 2: 17}, '2012_all': {1: 13, 2: 17}}
cands = []; rep = collections.defaultdict(lambda: [0, 0, 0])
def table(name, page):
    f = f'{K}/parsed/{name}.json'
    if not os.path.exists(f): return None
    for t in json.load(open(f, encoding='utf-8')):
        if t['page'] == page: return t
def add(year, paper, name, page, need):
    t = table(name, page); v = vl.get((name, page))
    if not t or not v or t.get('series') != need: rep[(year, paper)][2] += 1; return
    oa = {int(k): str(x).strip().upper()[:1] for k, x in t['answers'].items() if x}
    va = {int(k): str(x).strip().upper()[:1] for k, x in (v.get('answers') or {}).items() if x and str(x).strip()}
    for q in sorted(set(oa) & set(va)):
        if oa[q] == va[q] and oa[q] in 'ABCD':
            cands.append({'id': f'ESE-{year}-P{paper}-Q{q:03d}', 'answer': oa[q], 'series': need, 'source': f'UPSC official answer key, Series {need}; OCR and vision readings agree'}); rep[(year, paper)][0] += 1
        else: rep[(year, paper)][1] += 1
for (year, paper), s in sorted(series_of.items()):
    if year in (2013, 2014, 2012):
        base = layout[f'{year}_all'][paper]; add(year, paper, f'{year}_all', base + 'ABCD'.index(s), s)
    elif year in (2015, 2016) and (year, paper) != (2016, 2):
        add(year, paper, f'{year}_P{paper}', 1 + 'ABCD'.index(s), s)
    elif year >= 2017 and paper == 2:
        add(year, paper, f'{year}_P2', 1 + 'ABCD'.index(s), s)
open(K + '/candidates.jsonl', 'w', encoding='utf-8').write('\n'.join(json.dumps(c, ensure_ascii=False) for c in cands))
print(len(cands), 'verified answers'); print('year paper series  accepted  disagree  no-table')
for k, v in sorted(rep.items()): print(k, series_of.get(k), v)
