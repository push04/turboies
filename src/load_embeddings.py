import numpy as np,json,psycopg
env={}
for l in open('.env',encoding='utf-8'):
    if '=' in l and not l.startswith('#'): k,v=l.rstrip('\n').split('=',1); env[k.strip()]=v.strip().strip('"')
d='question_bank/_kaggle/embed_out/'
E=np.vstack([np.load(d+f'emb_{i}.npy') for i in (0,1)]).astype('float32')
ids=sum([json.load(open(d+f'ids_{i}.json')) for i in (0,1)],[])
E/=np.linalg.norm(E,axis=1,keepdims=True)+1e-9
with psycopg.connect(env['SUPABASE_DB_URL']) as c:
    cur=c.cursor(); cur.execute("select id from questions"); have={r[0] for r in cur.fetchall()}
    rows=[(ids[i],'bge-768','['+','.join(f'{x:.5f}' for x in E[i])+']') for i in range(len(ids)) if ids[i] in have]
    for s in range(0,len(rows),200):
        cur.executemany("insert into question_embeddings(question_id,model,embedding) values(%s,%s,%s::vector) on conflict (question_id) do update set embedding=excluded.embedding,model=excluded.model",rows[s:s+200])
        c.commit()
    cur.execute("select count(*) from question_embeddings"); print('loaded',cur.fetchone(),'of',len(rows))
