import pymupdf, sys, json
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
doc=pymupdf.open('ESE_ME_Papers/Notif-ESEP-2027-Engl-160926.pdf')
print('pages',len(doc))
for i,p in enumerate(doc):
    t=p.get_text('text')
    if 'Mechanical Engineering' in t or 'MECHANICAL ENGINEERING' in t:
        print('PAGE',i+1, len(t))
        # Print snippet around headings
        for key in ['Mechanical Engineering','MECHANICAL ENGINEERING']:
            pos=t.find(key)
            if pos>=0:
                print(t[max(0,pos-200):pos+600].replace('\n',' | '))
                break
