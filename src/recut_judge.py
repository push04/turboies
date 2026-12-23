"""Decide which re-cut crops pass: the vision model must see the right number, find the question fully, not cut off, no other question visible."""
import json, re, glob, collections, sys
sys.stdout.reconfigure(encoding='utf-8')
O = 'question_bank/_kaggle/recut_out'
st = {}
for f in glob.glob(O + '/recut_stage1_*.jsonl'):
    for l in open(f, encoding='utf-8'): r = json.loads(l); st[r['id']] = r
num = {}
for l in open('question_bank/_kaggle/ese-source/targets.json', encoding='utf-8'): pass
num = {t['id']: t['number'] for t in json.load(open('question_bank/_kaggle/ese-source/targets.json'))}
c = collections.Counter(); good = []; why = collections.defaultdict(list)
vl = {}
for f in glob.glob(O + '/vlm_recut_*.jsonl'):
    for l in open(f, encoding='utf-8'): r = json.loads(l); vl[r['id']] = r['raw']
for i, n in num.items():
    s = st.get(i, {}).get('status', 'no stage1')
    if s != 'cut': c['not cut: ' + s] += 1; continue
    raw = vl.get(i)
    if raw is None: c['not verified'] += 1; continue
    try: j = json.loads(re.sub(r'^```(?:json)?|```$', '', raw.strip(), flags=re.M).strip())
    except Exception: c['unparsable'] += 1; continue
    bad = []
    if j.get('number_seen') != n: bad.append('number')
    if j.get('found') is False: bad.append('not found')
    if j.get('cut_off'): bad.append('cut off')
    if j.get('other_questions_visible'): bad.append('other visible')
    if j.get('legible') is False: bad.append('illegible')
    if bad: c['rejected: ' + ','.join(bad)] += 1
    else: c['PASS'] += 1; good.append(i)
json.dump(good, open('question_bank/audit/recut_pass.json', 'w'))
print(len(num), 'targets'); [print(k, v) for k, v in c.most_common()]
