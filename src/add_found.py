import json,zipfile,io,psycopg
from PIL import Image
env={}
for l in open('.env',encoding='utf-8'):
    if '=' in l and not l.startswith('#'): k,v=l.rstrip('\n').split('=',1); env[k.strip()]=v.strip().strip('"')
cand={json.loads(l)['id']:json.loads(l) for l in open('question_bank/answer_keys/candidates.jsonl',encoding='utf-8')}
rows=[]; ids=[]
for d,zn in (('find_out','find_pass.zip'),('find2_out','recut2_pass.zip' if False else 'find_pass.zip')):
    base='question_bank/_kaggle/'+d+'/'
    z=zipfile.ZipFile(base+zn); names={n[:-4] for n in z.namelist()}
    for r in json.load(open(base+'recut_judged.json',encoding='utf-8')):
        if not r['pass'] or r['id'] not in names: continue
        i=r['id']; Image.open(io.BytesIO(z.read(i+'.jpg'))).convert('RGB').save(f'question_bank/crops/{i}.png')
        rd=r.get('read') or {}; opt=rd.get('options') or {}
        if isinstance(opt,list): opt={'ABCD'[k]:v for k,v in enumerate(opt[:4])}
        opt={str(k).strip('() ').upper():v for k,v in opt.items() if str(k).strip('() ').upper() in 'ABCD'}
        y,p,n=i.split('-')[1],i.split('-')[2],i.split('-')[3]
        rows.append((i,int(y),int(p[1:]),int(n[1:]),rd.get('stem') or '',json.dumps(opt),f'crops/{i}.png',len(opt)<4 or not rd.get('stem'),cand.get(i)));ids.append(i)
print(len(rows))
with psycopg.connect(env['SUPABASE_DB_URL']) as c:
    cur=c.cursor(); n=0
    for i,y,p,num,stem,opt,cp,unc,cd in rows:
        cur.execute("""insert into questions(id,year,paper,number,stem,options,crop_path,extraction_method,extraction_confidence,unclear,options_inferred,answer,answer_source,answer_verified,review_status,tags)
        values(%s,%s,%s,%s,%s,%s::jsonb,%s,'vlm-find',0.7,%s,false,%s,%s,%s,'new',%s::jsonb) on conflict (id) do nothing""",
        (i,y,p,num,stem,opt,cp,unc,cd['answer'] if cd else None,cd['source'] if cd else None,bool(cd),json.dumps({'needs_review':True,'review_reason':'recovered by vision finder; topic not assigned'})))
        n+=cur.rowcount
    c.commit(); print('inserted',n,'with answers',sum(1 for r in rows if r[8]),'unclear',sum(1 for r in rows if r[7]))
json.dump(ids,open('question_bank/audit/found_ids.json','w'))
