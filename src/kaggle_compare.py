"""Compare the Kaggle vision reading with the stored text. Writes question_bank/audit/kaggle_vlm_mismatch.csv + summary. Never edits stored data."""
import json, re, csv, glob, difflib, collections, sys
sys.stdout.reconfigure(encoding='utf-8')
stored = {}
for f in glob.glob('question_bank/papers/*.jsonl'):
    for l in open(f, encoding='utf-8'):
        if l.strip(): r = json.loads(l); stored[r['id']] = r
def norm(s): return re.sub(r'[^a-z0-9]+', ' ', re.sub(r'\$[^$]*\$', ' ', (s or '').lower())).strip()
def sim(a, b): a, b = norm(a), norm(b); return difflib.SequenceMatcher(None, a, b).ratio() if a or b else 1.0
rows = []; c = collections.Counter(); bad = 0
for f in ('question_bank/_kaggle/out3/vlm_0.jsonl', 'question_bank/_kaggle/out3/vlm_1.jsonl'):
    for l in open(f, encoding='utf-8'):
        r = json.loads(l); s = stored.get(r['id'])
        if not s: c['no stored'] += 1; continue
        t = re.sub(r'^```(?:json)?|```$', '', r['raw'].strip(), flags=re.M).strip()
        try: j = json.loads(t)
        except Exception: bad += 1; rows.append((r['id'], 'unparsable', 0, '')); continue
        flags = []
        if j.get('number_seen') is not None and j['number_seen'] != s['number']: flags.append(f"number {j['number_seen']} vs {s['number']}")
        if j.get('found') is False: flags.append('question not found in crop')
        if j.get('cut_off'): flags.append('cut off')
        if j.get('other_questions_visible'): flags.append('other questions visible')
        if j.get('legible') is False: flags.append('illegible')
        sm = sim(s.get('stem'), j.get('stem'))
        if sm < 0.6: flags.append(f'stem differs {sm:.2f}')
        so = s.get('options') or {}; vo = j.get('options') or {}
        nopt = sum(1 for k in 'ABCD' if (so.get(k) or '').strip()); vopt = sum(1 for k in 'ABCD' if (vo.get(k) or '').strip())
        if nopt != vopt and not s.get('unclear'): flags.append(f'options {nopt} stored vs {vopt} read')
        if j.get('has_figure') and not (s.get('figure_path') or s.get('figure_paths') or s.get('crop_path')): flags.append('figure missing')
        for fl in flags: c[fl.split(' ')[0] + ' ' + (fl.split(' ')[1] if fl.startswith(('stem', 'options', 'question', 'other')) else '')] += 1
        c['total'] += 1; c['with any flag'] += bool(flags); c['has_figure'] += bool(j.get('has_figure'))
        if flags: rows.append((r['id'], '; '.join(flags), round(sm, 2), (j.get('stem') or '')[:120].replace('\n', ' ')))
with open('question_bank/audit/kaggle_vlm_mismatch.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['id', 'flags', 'stem_similarity', 'vision_stem_start']); w.writerows(sorted(rows))
print('unparsable', bad); [print(k, v) for k, v in c.most_common()]
