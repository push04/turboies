import fitz, os
# inspect newly downloaded 2014-2016
for p in [
 'ESE_ME_Papers/2014/ESE_2014_ME_Objective_Paper1.pdf',
 'ESE_ME_Papers/2014/ESE_2014_ME_Objective_Paper2.pdf',
 'ESE_ME_Papers/2015/ESE_2015_ME_Objective_Paper1.pdf',
 'ESE_ME_Papers/2015/ESE_2015_ME_Objective_Paper2.pdf',
 'ESE_ME_Papers/2016/ESE_2016_ME_Objective_Paper1.pdf',
]:
    doc=fitz.open(p)
    t0=doc[0].get_text('text')[:300]
    t2=doc[2].get_text('text')[:300]
    print('===',os.path.basename(p),'pages=',len(doc))
    print('p1:',t0.encode('ascii','ignore').decode()[:200].replace('\n',' '))
    print('p3:',t2.encode('ascii','ignore').decode()[:200].replace('\n',' '))
    doc.close()
