"""Classify every question (subject/topic/subtopic/type) WITHOUT touching question_bank/papers.
Copies the paper jsonl files to a scratch folder, runs classify.py on the copies, then writes only the
subject_id/topic_id/subtopic_id/tags columns of `questions` and db/seed/classification.jsonl.
Usage: python -I src/classify_to_db.py [--dry]"""
import json, shutil, subprocess, sys, tempfile, collections
from pathlib import Path
import psycopg
from psycopg.types.json import Jsonb
env = dict(l.strip().split('=', 1) for l in open('.env', encoding='utf-8') if '=' in l and not l.startswith('#'))
tmp = Path(tempfile.mkdtemp(prefix='cls_'))
files = []
for f in sorted(Path('question_bank/papers').glob('*_P*.jsonl')):
    d = tmp / f.name; shutil.copy(f, d); files.append(str(d))
r = subprocess.run([sys.executable, '-I', 'src/classify.py', *files], capture_output=True, text=True)
print(r.stdout[-600:], r.stderr[-400:])
rows = {}
for f in files:
    for l in open(f, encoding='utf-8'):
        if l.strip():
            q = json.loads(l); rows[q['id']] = q
print('classified', len(rows))
out = []
for qid, q in rows.items():
    t = q.get('tags') or {}
    out.append({'id': qid, 'subject_id': t.get('primary_subject_id'), 'topic_id': t.get('primary_topic_id'), 'subtopic_id': t.get('primary_subtopic_id'), 'tags': t})
Path('db/seed/classification.jsonl').write_text('\n'.join(json.dumps(o, ensure_ascii=False) for o in out) + '\n', encoding='utf-8')
print(collections.Counter(o['subject_id'] for o in out).most_common(20))
print('needs_review', sum(1 for o in out if o['tags'].get('needs_review')))
if '--dry' in sys.argv: sys.exit()
with psycopg.connect(env['SUPABASE_DB_URL'], connect_timeout=20) as c:
    cur = c.cursor()
    cur.execute('select id from syllabus_nodes'); known = {x[0] for x in cur.fetchall()}
    bad = [o for o in out if o['subject_id'] not in known or o['topic_id'] not in known or o['subtopic_id'] not in known]
    print('ids not in syllabus_nodes:', len(bad), bad[:2] and {k: bad[0][k] for k in ('subject_id', 'topic_id', 'subtopic_id')})
    for o in bad:  # keep what exists, drop what does not
        for k in ('subject_id', 'topic_id', 'subtopic_id'):
            if o[k] not in known: o[k] = None
    cur.executemany('update questions set subject_id=%(subject_id)s, topic_id=%(topic_id)s, subtopic_id=%(subtopic_id)s, tags=%(tags)s where id=%(id)s',
                    [{**o, 'tags': Jsonb(o['tags'])} for o in out])
    cur.execute('select count(*) from questions where subject_id is not null'); print('questions with a subject:', cur.fetchone()[0])
