import sys, pymupdf
sys.path.insert(0,'src')
import extract_paper as ep
doc=pymupdf.open('ESE_ME_Papers/2026/ESE_2026_ME_Prelims.pdf')
lines,pix=ep.page_lines_ocr(doc[1])
ordered=ep.order_lines(lines,pix.width)
print('first 15 ordered:')
for i,l in enumerate(ordered[:15]):
    print(i, round(l['y0']), round(l['x0']), l['text'])
items=ep.reconstruct([l for l in ordered if l['cy']>pix.height*0.06],1)
print('item1 stem', items[0]['stem'])
doc.close()
