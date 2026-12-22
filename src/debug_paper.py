import json,re
j=json.load(open('question_bank/cover_ocr.json',encoding='utf-8'))
r=[x for x in j if x['file']=='ESE_2013_ME_Objective_Paper2.pdf'][0]
t=r['cover_ocr']; pos=t.find('PAPER'); print(repr(t[pos:pos+20])); print([hex(ord(c)) for c in t[pos:pos+10]])
t2=re.sub(r'[\s\-]','',re.sub(r'\s+',' ',t).lower()); print('paperii' in t2, repr(t2[t2.find('paper'):t2.find('paper')+15]))
