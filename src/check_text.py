import fitz, os
base='ESE_ME_Papers'
for root,_,files in os.walk(base):
    for fn in sorted(files):
        if not fn.lower().endswith('.pdf'): continue
        p=os.path.join(root,fn)
        doc=fitz.open(p)
        # sample a few pages
        samples = []
        for i in [0,1,2,3,5,10,15,min(20,len(doc)-1)]:
            if i < len(doc):
                t = doc[i].get_text('text').strip()
                samples.append((i+1, len(t), t[:120].replace('\n',' ')))
        print('===', fn, 'pages=',len(doc))
        for pg, ln, tx in samples:
            print(f'  p{pg}: chars={ln} :: {tx[:100]}')
        doc.close()
