import fitz
for fn in ['ESE_ME_Papers/2014/ESE_2014_ME_Objective_Paper1.pdf','ESE_ME_Papers/2014/ESE_2014_ME_Objective_Paper2.pdf']:
    doc=fitz.open(fn)
    t = doc[2].get_text('text')[:300]
    print('===',fn,'pages=',len(doc))
    print(t.encode('ascii','ignore').decode()[:300])
    doc.close()
