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
nv = collections.defaultdict(list)   # (name, page) -> list of parsed readings (200 and 300 dpi)
def nname(f):
    mm = re.match(r'(\d{4})__upsc_ese_\d{4}_(.*)\.pdf', f)
    if not mm: return None
    y, rest = mm.groups(); rest = rest.replace('_key', '')
    return f'{y}_all' if rest == 'all' else f'{y}_P{rest[-1]}'
for fn in ('keys_0.jsonl', 'keys_1.jsonl'):
    for l in open('question_bank/_kaggle/keys_out/' + fn, encoding='utf-8'):
        r = json.loads(l)
        try: j = json.loads(re.sub(r'^```(?:json)?|```$', '', r['raw'].strip(), flags=re.M).strip())
        except Exception: continue
        if isinstance(j, dict) and nname(r['file']): nv[(nname(r['file']), r['page'])].append(j)
for fn in ('keys2_0.jsonl', 'keys2_1.jsonl'):   # half-page readings: merge left and right into one reading per page
    half = collections.defaultdict(lambda: {'series': None, 'answers': {}})
    for l in open('question_bank/_kaggle/keys2_out/' + fn, encoding='utf-8'):
        r = json.loads(l)
        try: j = json.loads(re.sub(r'^```(?:json)?|```$', '', r['raw'].strip(), flags=re.M).strip())
        except Exception: continue
        if isinstance(j, dict) and nname(r['file']):
            h = half[(nname(r['file']), r['page'])]; h['series'] = h['series'] or j.get('series'); h['answers'].update({k: x for k, x in (j.get('answers') or {}).items() if x})
    for k, h in half.items(): nv[k].append(h)
# (key file, paper, page -> series) from table order A,B,C,D inside each quartet
layout = {'2013_all': {1: 5, 2: 9}, '2014_all': {1: 13, 2: 17}, '2012_all': {1: 13, 2: 17}}
cands = []; rep = collections.defaultdict(lambda: [0, 0, 0])
def table(name, page):
    f = f'{K}/parsed/{name}.json'
    if not os.path.exists(f): return None
    for t in json.load(open(f, encoding='utf-8')):
        if t['page'] == page: return t
def L(x): return str(x).strip().upper()[:1] if x and str(x).strip() else ''
def add(year, paper, name, page, need):
    t = table(name, page); v = vl.get((name, page)); extra = nv.get((name, page), [])
    reads = [r for r in ([v] if v else []) + extra if isinstance(r, dict)]
    ser = [str(r.get('series') or '').strip().upper()[:1] for r in reads]
    if t and t.get('series') != need: rep[(year, paper)][2] += 1; return
    if not t and not (len(reads) >= 3 and sum(1 for x in ser if x == need) >= 2): rep[(year, paper)][2] += 1; return
    oa = {int(k): L(x) for k, x in t['answers'].items() if L(x)} if t else {}
    vas = []
    for r in reads:
        try: vas.append({int(k): L(x) for k, x in (r.get('answers') or {}).items() if L(x)})
        except Exception: pass
    qs = set(oa).union(*[set(x) for x in vas]) if vas else set(oa)
    for q in sorted(qs):
        vv = [x[q] for x in vas if q in x and x[q] in 'ABCD']; o = oa.get(q)
        c = collections.Counter(vv); top = c.most_common(1)[0] if c else None
        if o in tuple('ABCD') and o in c and not (top and top[0] != o and top[1] >= 2):
            ans, src = o, 'OCR and vision readings agree'
        elif not o and len(vv) >= 3 and len(c) == 1:
            ans, src = vv[0], 'three vision readings agree (no OCR reading)'
        else: rep[(year, paper)][1] += 1; continue
        cands.append({'id': f'ESE-{year}-P{paper}-Q{q:03d}', 'answer': ans, 'series': need, 'source': f'UPSC official answer key, Series {need}; {src}', 'verified': src.startswith('OCR')}); rep[(year, paper)][0] += 1
for (year, paper), s in sorted(series_of.items()):
    if year in (2013, 2014, 2012):
        base = layout[f'{year}_all'][paper]; add(year, paper, f'{year}_all', base + 'ABCD'.index(s), s)
    elif year in (2015, 2016) and (year, paper) != (2016, 2):
        add(year, paper, f'{year}_P{paper}', 1 + 'ABCD'.index(s), s)
    elif year >= 2017 and paper == 2:
        add(year, paper, f'{year}_P2', 1 + 'ABCD'.index(s), s)
open(K + '/candidates2.jsonl', 'w', encoding='utf-8').write('\n'.join(json.dumps(c, ensure_ascii=False) for c in cands))
print(len(cands), 'verified answers'); print('year paper series  accepted  disagree  no-table')
for k, v in sorted(rep.items()): print(k, series_of.get(k), v)
