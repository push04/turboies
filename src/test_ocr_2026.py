import pymupdf, numpy as np, sys
from rapidocr_onnxruntime import RapidOCR
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ocr=RapidOCR()
doc=pymupdf.open('ESE_ME_Papers/2026/ESE_2026_ME_Prelims.pdf')
for pno in [0,1,2]:
    pix=doc[pno].get_pixmap(dpi=180)
    img=np.ascontiguousarray(np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width,pix.n))
    res,_=ocr(img)
    print('=== PAGE',pno+1,'lines',len(res or []))
    for box,txt,score in (res or []):
        print(f'  {box[0][0]:5.0f},{box[0][1]:5.0f} [{score:.2f}] {txt}')
