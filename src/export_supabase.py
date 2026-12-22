"""Build db/seed/*.jsonl from question_bank (re-runnable; no network, no secrets).
  syllabus_nodes.jsonl, questions.jsonl, image_manifest.txt (local files to upload to the private bucket)."""
import json, glob, os
from pathlib import Path
QB = Path('question_bank'); OUT = Path('db/seed'); OUT.mkdir(parents=True, exist_ok=True)
syl = json.loads((QB / 'syllabus.json').read_text(encoding='utf-8'))
nodes = []
def walk(o, parent, level_names, sort=0):
    kids = None
    for k in ('subjects', 'topics', 'subtopics'):
        if isinstance(o, dict) and k in o: kids = (k, o[k])
    return kids
def add(n, parent, level, paper, sort):
    if isinstance(n, str): n = {'id': f'{parent}-{sort}', 'name': n}
    nodes.append({'id': n['id'], 'level': level, 'parent_id': parent, 'name': n.get('name', ''), 'paper': paper, 'sort': sort})
    return n
for pi, p in enumerate(syl['papers']):
    add(p, None, 'paper', p['id'], pi)
    for si, s in enumerate(p.get('subjects', [])):
        s = add(s, p['id'], 'subject', p['id'], si)
        for ti, t in enumerate(s.get('topics', [])):
            t = add(t, s['id'], 'topic', p['id'], ti)
            for xi, st in enumerate(t.get('subtopics', [])):
                add(st, t['id'], 'subtopic', p['id'], xi)
for sp in syl.get('special', []):
    nodes.append({'id': sp['id'], 'level': 'subtopic', 'parent_id': None, 'name': sp['name'], 'paper': None, 'sort': 999})
ids = {n['id'] for n in nodes}
(OUT / 'syllabus_nodes.jsonl').write_text('\n'.join(json.dumps(n) for n in nodes) + '\n', encoding='utf-8')
rows, imgs, dup = [], [], set()
for f in sorted(glob.glob(str(QB / 'papers' / '*.jsonl'))):
    for l in open(f, encoding='utf-8'):
        if not l.strip(): continue
        r = json.loads(l); key = (r['year'], r['paper'], r['number'])
        if key in dup: continue
        dup.add(key)
        tg = r.get('tags') or {}
        sub = lambda k: tg.get(k) if tg.get(k) in ids else None
        rows.append({
            'id': r['id'], 'year': r['year'], 'paper': r['paper'], 'number': r['number'], 'stem': r.get('stem', ''),
            'options': r.get('options', {}), 'crop_path': r.get('crop_path'), 'figure_paths': r.get('figure_paths') or [],
            'source_page': r.get('source_page'), 'extraction_method': r.get('extraction_method'),
            'extraction_confidence': r.get('extraction_confidence'), 'unclear': bool(r.get('unclear')),
            'options_inferred': bool(r.get('options_inferred')),
            'answer': (r.get('answer') or None), 'answer_source': r.get('answer_source') or None,
            'subject_id': sub('primary_subject_id'), 'topic_id': sub('primary_topic_id'), 'subtopic_id': sub('primary_subtopic_id'), 'tags': r.get('tags')})
        imgs += [p for p in [r.get('crop_path')] + list(r.get('figure_paths') or []) if p]
(OUT / 'questions.jsonl').write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in rows) + '\n', encoding='utf-8')
(OUT / 'image_manifest.txt').write_text('\n'.join(sorted(set(imgs))) + '\n')
missing = [p for p in set(imgs) if not (QB / p).exists()]
print(f'syllabus nodes {len(nodes)} | questions {len(rows)} | images {len(set(imgs))} (missing on disk: {len(missing)}) -> {OUT}')
