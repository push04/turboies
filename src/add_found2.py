import json,zipfile,io,psycopg
from PIL import Image
env={}
for l in open('.env',encoding='utf-8'):
    if '=' in l and not l.startswith('#'): k,v=l.rstrip('\n').split('=',1); env[k.strip()]=v.strip().strip('"')
cand={json.loads(l)['id']:json.loads(l) for l in open('question_bank/answer_keys/candidates2.jsonl',encoding='utf-8')}
def opts(r):
    o=(r.get('read') or {}).get('options') or {}
    if isinstance(o,list): o=dict(zip('ABCD',o))
    o={str(k).strip('() ').upper():str(v).strip() for k,v in o.items() if str(k).strip('() ').upper() in 'ABCD'}
    return o
good={}; bad=set(); prev=set(json.load(open('question_bank/audit/found_ids.json')))
for d in ('find_out','find2_out','find3_out','find4_out','find5_out'):
    base='question_bank/_kaggle/'+d+'/'; z=zipfile.ZipFile(base+'find_pass.zip'); names={n[:-4] for n in z.namelist()}
    for r in json.load(open(base+'recut_judged.json',encoding='utf-8')):
        if not r['pass'] or r['id'] not in names: continue
        o=opts(r); full=all(o.get(k) for k in 'ABCD') and (r.get('read') or {}).get('stem')
        if full and r['id'] not in prev and Image.open(io.BytesIO(z.read(r['id']+'.jpg'))).height > 1000: continue   # tall crop = other questions dragged in
        if full:
            if r['id'] not in good: good[r['id']]=(r,o,z.read(r['id']+'.jpg'))
        elif r['id'] in prev: bad.add(r['id'])
with psycopg.connect(env['SUPABASE_DB_URL']) as c:
    cur=c.cursor()
    cur.execute("delete from questions q where q.id = any(%s) and not exists (select 1 from attempts a where a.question_id=q.id) and not exists (select 1 from fsrs_cards f where f.question_id=q.id)",(sorted(bad-set(good)),)); print('removed incomplete',cur.rowcount,'of',len(bad-set(good)))
    n=0; new=[]
    for i,(r,o,jpg) in good.items():
        Image.open(io.BytesIO(jpg)).convert('RGB').save(f'question_bank/crops/{i}.png')
        y,p,num=i.split('-')[1],i.split('-')[2],i.split('-')[3]; cd=cand.get(i)
        cur.execute("""insert into questions(id,year,paper,number,stem,options,crop_path,extraction_method,extraction_confidence,unclear,options_inferred,answer,answer_source,answer_verified,review_status,tags)
        values(%s,%s,%s,%s,%s,%s::jsonb,%s,'vlm-find',0.7,false,false,%s,%s,%s,'new',%s::jsonb) on conflict (id) do nothing""",
        (i,int(y),int(p[1:]),int(num[1:]),r['read']['stem'],json.dumps(o),f'crops/{i}.png',cd['answer'] if cd else None,cd['source'] if cd else None,bool(cd and cd.get('verified')),json.dumps({'needs_review':True,'review_reason':'recovered by vision finder; topic not assigned'})))
        if cur.rowcount: n+=1; new.append(i)
    c.commit(); print('inserted',n,'of',len(good))
json.dump(sorted(good),open('question_bank/audit/found_ids2.json','w'))
