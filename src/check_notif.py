import fitz, os
# check the notif file
p='ESE_ME_Papers/Notif-ESEP-2027-Engl-160926.pdf'
doc=fitz.open(p)
for i in range(len(doc)):
    t=doc[i].get_text('text')
    print('--- page',i+1,'---')
    print(t[:800].encode('ascii','ignore').decode())
doc.close()
