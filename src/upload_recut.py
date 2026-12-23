import json,sys,urllib.request,concurrent.futures as cf
from pathlib import Path
env={}
for l in open('.env',encoding='utf-8'):
    if '=' in l and not l.startswith('#'): k,v=l.rstrip('\n').split('=',1); env[k.strip()]=v.strip().strip('"')
ids=json.load(open(sys.argv[1],encoding='utf-8'))
if isinstance(ids,dict): ids=list(ids)
def up(i):
    f=Path('question_bank/crops')/f'{i}.png'
    for t in range(3):
        try:
            r=urllib.request.Request(env['SUPABASE_URL']+'/storage/v1/object/question-images/crops/'+i+'.png',data=f.read_bytes(),method='POST',headers={'apikey':env['SUPABASE_SECRET_KEY'],'Authorization':'Bearer '+env['SUPABASE_SECRET_KEY'],'Content-Type':'image/png','x-upsert':'true'})
            urllib.request.urlopen(r,timeout=60).read(); return None
        except Exception as e: err=str(e)
    return i+' '+err
with cf.ThreadPoolExecutor(6) as ex: bad=[b for b in ex.map(up,ids) if b]
print('uploaded',len(ids)-len(bad),'failed',len(bad)); print('\n'.join(bad[:10]))
