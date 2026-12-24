"""CPU job: judge the ESE re-cut results and pack only the crops that pass into ONE zip (single-file download is reliable)."""
import json, re, glob, zipfile, collections
from pathlib import Path
I = Path('/kaggle/input')
st = {}; vl = {}
for f in I.rglob('recut_stage1_*.jsonl'):
    for l in open(f, encoding='utf-8'): r = json.loads(l); st[r['id']] = r
for f in I.rglob('vlm_recut_*.jsonl'):
    for l in open(f, encoding='utf-8'): r = json.loads(l); vl[r['id']] = r['raw']
imgdir = next(I.rglob('recut')) / 'img' if list(I.rglob('recut')) else None
imgs = {p.stem: p for p in I.rglob('*.jpg')}
tg = json.load(open(next(I.rglob('missing.json'))))
c = collections.Counter(); rows = []
with zipfile.ZipFile('/kaggle/working/find_pass.zip', 'w', zipfile.ZIP_STORED) as z:
    for t in tg:
        i, n = t['id'], t['number']; res = {'id': i, 'stage': st.get(i, {}).get('status', 'no stage1'), 'continues': st.get(i, {}).get('continues')}
        raw = vl.get(i); bad = []
        if res['stage'] != 'cut': bad.append('not cut')
        elif raw is None or i not in imgs: bad.append('not verified')
        else:
            try: j = json.loads(re.sub(r'^```(?:json)?|```$', '', raw.strip(), flags=re.M).strip())
            except Exception: j = None; bad.append('unparsable')
            if j:
                if j.get('number_seen') != n: bad.append('number')
                if j.get('found') is False: bad.append('not found')
                if j.get('cut_off'): bad.append('cut off')
                if j.get('other_questions_visible'): bad.append('other visible')
                if j.get('legible') is False: bad.append('illegible')
                o = j.get('options') or {}
                if isinstance(o, list): o = dict(zip('ABCD', o))
                o = {str(k).strip('() ').upper(): str(v).strip() for k, v in o.items()}
                if not all(o.get(k) for k in 'ABCD'): bad.append('options incomplete')
                res['read'] = {k: j.get(k) for k in ('number_seen', 'stem', 'options', 'has_figure', 'figure')}
        res['pass'] = not bad; res['reasons'] = bad; c['PASS' if not bad else 'rejected: ' + ','.join(bad)] += 1
        if not bad: z.write(imgs[i], f'{i}.jpg')
        rows.append(res)
json.dump(rows, open('/kaggle/working/recut_judged.json', 'w'), ensure_ascii=False)
json.dump(c, open('/kaggle/working/recut_summary.json', 'w'))
print(dict(c), 'images found', len(imgs), flush=True)
