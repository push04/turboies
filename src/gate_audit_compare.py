import json, re, glob, csv, collections, sys, difflib
sys.stdout.reconfigure(encoding='utf-8')
st = {}
for base, pat in (('question_bank/gate', 'papers/GATE-*.jsonl'), ('question_bank/other', 'papers/ISRO-*.jsonl')):
    for f in glob.glob(f'{base}/{pat}'):
        for l in open(f, encoding='utf-8'): r = json.loads(l); st[r['id']] = r
c = collections.Counter(); rows = []; per = collections.defaultdict(lambda: collections.Counter()); reads = {}
for f in ('question_bank/_kaggle/gate_out/vlm_0.jsonl', 'question_bank/_kaggle/gate_out/vlm_1.jsonl'):
    for l in open(f, encoding='utf-8'):
        r = json.loads(l); s = st.get(r['id'])
        if not s: continue
        paper = '-'.join(r['id'].split('-')[:3]) if r['id'].startswith('GATE') else 'ISRO-' + r['id'].split('-')[1]
        try: j = json.loads(re.sub(r'^```(?:json)?|```$', '', r['raw'].strip(), flags=re.M).strip())
        except Exception: c['unparsable'] += 1; per[paper]['unparsable'] += 1; continue
        reads[r['id']] = j; fl = []
        if j.get('number_seen') is not None and j['number_seen'] != s['q_no'] and not (s.get('section') == 'ME' and j['number_seen'] == s['q_no'] - 10): fl.append('number')
        if j.get('found') is False: fl.append('not found')
        if j.get('cut_off'): fl.append('cut off')
        if j.get('other_questions_visible'): fl.append('other visible')
        if j.get('legible') is False: fl.append('illegible')
        c['total'] += 1; per[paper]['n'] += 1
        for x in fl: c[x] += 1; per[paper][x] += 1
        c['has_figure'] += bool(j.get('has_figure'))
        if fl: c['flagged'] += 1; rows.append((r['id'], '; '.join(fl)))
json.dump(reads, open('question_bank/audit/gate_isro_vlm_text.json', 'w', encoding='utf-8'), ensure_ascii=False)
with open('question_bank/audit/gate_isro_flags.csv', 'w', newline='', encoding='utf-8') as f: w = csv.writer(f); w.writerow(['id', 'flags']); w.writerows(sorted(rows))
[print(k, v) for k, v in c.most_common()]
print('worst papers:', sorted(((sum(v[k] for k in v if k not in ('n', 'has_figure')), p, v['n']) for p, v in per.items()), reverse=True)[:8])
