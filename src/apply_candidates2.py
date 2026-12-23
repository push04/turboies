import json,psycopg
env={}
for l in open('.env',encoding='utf-8'):
    if '=' in l and not l.startswith('#'): k,v=l.rstrip('\n').split('=',1); env[k.strip()]=v.strip().strip('"')
rows=[json.loads(l) for l in open('question_bank/answer_keys/candidates2.jsonl',encoding='utf-8')]
with psycopg.connect(env['SUPABASE_DB_URL']) as c:
    cur=c.cursor(); n=0
    data=[(r['answer'],r['source'],bool(r['verified']),r['id']) for r in rows]
    for i in range(0,len(data),200):
        cur.executemany("update questions set answer=%s, answer_source=%s, answer_verified=%s where id=%s and answer is null",data[i:i+200]); n+=cur.rowcount; c.commit()
    cur.execute("select count(*),count(answer),count(*) filter (where answer_verified) from questions"); print('updated',n,'of',len(rows),cur.fetchone())
