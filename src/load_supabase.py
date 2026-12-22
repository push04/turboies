"""Load db/seed/questions.jsonl into Supabase (idempotent upsert) and optionally upload crops. Usage: python -I src/load_supabase.py [--images PREFIX_REGEX]"""
import json, re, sys, urllib.request, psycopg
from psycopg.types.json import Jsonb
from pathlib import Path
env = dict(l.strip().split('=', 1) for l in open('.env', encoding='utf-8') if '=' in l and not l.startswith('#'))
rows = [json.loads(l) for l in open('db/seed/questions.jsonl', encoding='utf-8') if l.strip()]
ids = {r['id'] for r in rows}
with psycopg.connect(env['SUPABASE_DB_URL'], connect_timeout=20) as c:
    cur = c.cursor()
    cur.executemany("""insert into questions (id,year,paper,number,stem,options,crop_path,figure_paths,source_page,extraction_method,extraction_confidence,unclear,options_inferred,answer,answer_source,subject_id,topic_id,subtopic_id,tags)
      values (%(id)s,%(year)s,%(paper)s,%(number)s,%(stem)s,%(options)s,%(crop_path)s,%(figure_paths)s,%(source_page)s,%(extraction_method)s,%(extraction_confidence)s,%(unclear)s,%(options_inferred)s,%(answer)s,%(answer_source)s,%(subject_id)s,%(topic_id)s,%(subtopic_id)s,%(tags)s)
      on conflict (id) do update set stem=excluded.stem, options=excluded.options, crop_path=excluded.crop_path, figure_paths=excluded.figure_paths, extraction_method=excluded.extraction_method,
        extraction_confidence=excluded.extraction_confidence, unclear=excluded.unclear, options_inferred=excluded.options_inferred, subject_id=excluded.subject_id, topic_id=excluded.topic_id, subtopic_id=excluded.subtopic_id, tags=excluded.tags""",
        [{**r, 'options': Jsonb(r['options']), 'tags': Jsonb(r['tags']) if r['tags'] else None} for r in rows])
    cur.execute('select count(*) from questions'); print('questions in database:', cur.fetchone()[0])
if '--images' in sys.argv:
    pat = re.compile(sys.argv[sys.argv.index('--images') + 1]); n = bad = 0
    for r in rows:
        if not r['crop_path'] or not pat.search(r['id']): continue
        f = Path('question_bank') / r['crop_path']
        if not f.exists(): bad += 1; continue
        req = urllib.request.Request(env['SUPABASE_URL'] + '/storage/v1/object/question-images/' + r['crop_path'], data=f.read_bytes(), method='POST',
            headers={'apikey': env['SUPABASE_SECRET_KEY'], 'Authorization': 'Bearer ' + env['SUPABASE_SECRET_KEY'], 'Content-Type': 'image/png', 'x-upsert': 'true'})
        try: urllib.request.urlopen(req, timeout=60); n += 1
        except Exception as e: bad += 1; print('fail', r['id'], str(e)[:60])
    print('images uploaded', n, 'failed', bad)
