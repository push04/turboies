import json,re,collections,glob,sys
R=collections.defaultdict(lambda: collections.defaultdict(list))
for f in glob.glob('question_bank/_kaggle/gkeys_out/gkeys_*.jsonl'):
    for l in open(f,encoding='utf-8'):
        r=json.loads(l)
        try: j=json.loads(re.sub(r'^```(?:json)?|```$','',r['raw'].strip(),flags=re.M).strip())
        except Exception: continue
        R[r['file']][r['dpi']].append((r['page'],j.get('rows') or []))
def seq(file,dpi):
    out=[]
    for p,rows in sorted(R[file][dpi],key=lambda x:x[0]): out+=[x for x in rows if isinstance(x,dict) and isinstance(x.get('q'),int)]
    return out
norm=lambda k: re.sub(r'\s+','',str(k)).upper() if k is not None else ''
def tables(year):
    a,b=seq(f'ME_key_{year}.pdf',200),seq(f'ME_key_{year}.pdf',300); out=[]; cur={}; last=0
    for x,z in zip(a,b):
        q=x['q']
        if q<=last and q==1 and cur: out.append(cur); cur={}
        last=q
        if z.get('q')==q and re.fullmatch(r'[A-D]|MTA',norm(x.get('key'))) and norm(x.get('key'))==norm(z.get('key')): cur[q]=norm(x.get('key'))   # only plain MCQ letters or marks-to-all
    if cur: out.append(cur)
    return out
def papers(year):
    return sorted(glob.glob(f'question_bank/gate/papers/GATE-{year}*-ME.jsonl'))
APPLY=len(sys.argv)>1
for year in (2022,2024,2025,2026,2021,2023):
    T=tables(year); P=papers(year); 
    for t,pf in zip(T,P):
        rows=[json.loads(l) for l in open(pf,encoding='utf-8')]
        ok=bad=new=0
        for r in rows:
            k=t.get(r['q_no'] if r.get('session') in (None,) else r['q_no'])
            if k is None: continue
            cur=norm(r.get('answer'))
            if cur: ok+= (cur==k); bad+= (cur!=k)
            else:
                new+=1
                if APPLY and year == 2023: r['answer']=k; r['answer_source']='GATE official key (vision read at two resolutions, agreeing)'
        print(year,pf.split('/')[-1],'rows',len(rows),'key rows',len(t),'matches stored',ok,'conflicts',bad,'new answers',new)
        if APPLY and year == 2023: open(pf,'w',encoding='utf-8').write('\n'.join(json.dumps(r,ensure_ascii=False) for r in rows)+'\n')
