import os, json, sys
from rapidocr_onnxruntime import RapidOCR
import pymupdf, numpy as np
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ocr = RapidOCR()
files = []
for root,_,fs in os.walk('ESE_ME_Papers'):
    for fn in sorted(fs):
        if fn.lower().endswith('.pdf') and 'Notif' not in fn:
            files.append(os.path.join(root,fn))
out=[]
for p in sorted(files):
    doc=pymupdf.open(p)
    pix=doc[0].get_pixmap(dpi=180)
    img=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width,pix.n)
    result, elapse = ocr(img)
    text=' | '.join([line[1] for line in (result or [])])
    row={'file':os.path.basename(p),'relative':p.replace('\\','/'),'pages':len(doc),'cover_ocr':text}
    out.append(row)
    print('===',row['file'],'pages=',len(doc))
    print(text[:1200])
    print()
    doc.close()
with open('question_bank/cover_ocr.json','w',encoding='utf-8') as f:
    json.dump(out,f,ensure_ascii=False,indent=2)
