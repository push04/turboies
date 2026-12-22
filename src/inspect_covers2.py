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
        combined='\n'.join(texts)
        outdir = os.path.join('question_bank','cover_checks')
        os.makedirs(outdir, exist_ok=True)
        pix = doc[0].get_pixmap(dpi=150)
        img_path = os.path.join(outdir, os.path.splitext(fn)[0]+'_p1.png')
        pix.save(img_path)
        # also sample a middle page
        mid = min(5, len(doc)-1)
        pix2 = doc[mid].get_pixmap(dpi=120)
        pix2.save(os.path.join(outdir, os.path.splitext(fn)[0]+f'_p{mid+1}.png'))
        rows.append({
            'file': fn,'path': p,'pages': len(doc),
            'page1_chars': len(texts[0].strip()),
            'text_sample': ' '.join(combined.split())[:800]
        })
        doc.close()
with open('question_bank/cover_text.json','w',encoding='utf-8') as f:
    json.dump(rows,f,ensure_ascii=False,indent=2)
print('ok', len(rows))
