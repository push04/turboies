import fitz, os, json
base='ESE_ME_Papers'
rows=[]
for root,_,files in os.walk(base):
    for fn in sorted(files):
        if not fn.lower().endswith('.pdf'): continue
        p=os.path.join(root,fn)
        doc=fitz.open(p)
        texts=[]
        for i in range(min(3,len(doc))):
            texts.append(doc[i].get_text('text'))
        combined=' '.join('\n'.join(texts).split())
        rows.append({'file':fn,'path':p,'pages':len(doc),'p1chars':len(texts[0].strip()), 'sample':combined[:500]})
        doc.close()
for r in rows:
    print('===', r['file'], 'pages=',r['pages'], 'p1chars=',r['p1chars'])
    print(r['sample'][:400])
    print()
