import sys, pymupdf
sys.path.insert(0,'src')
import extract_paper as ep
doc=pymupdf.open('ESE_ME_Papers/2026/ESE_2026_ME_Prelims.pdf')
lines,pix=ep.page_lines_ocr(doc[1])
split=ep.column_split(lines,pix.width)
print('width',pix.width,'split',split)
ord_lines=ep.order_lines(lines,pix.width)
for i,l in enumerate(ord_lines):
    print(f"{i:3d} {'L' if l['cx']<split else 'R'} y={l['y0']:6.0f} x={l['x0']:6.0f}-{l['x1']:6.0f} c={l['conf']:.2f} {l['text']}")
doc.close()
