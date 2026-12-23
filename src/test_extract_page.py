"""Smoke-test extract_paper.py on one scanned question page."""
import sys
sys.path.insert(0, "src")
import pymupdf
import extract_paper as ep

pdf = sys.argv[1] if len(sys.argv) > 1 else "ESE_ME_Papers/2026/ESE_2026_ME_Prelims.pdf"
pno = int(sys.argv[2]) - 1 if len(sys.argv) > 2 else 1
doc = pymupdf.open(pdf)
page = doc[pno]
lines, pix = ep.page_lines_ocr(page)
ordered = ep.order_lines(lines, pix.width)
items = ep.reconstruct([l for l in ordered if l["cy"] > pix.height * 0.06 and not ep.is_footer(l, pix.height)], 1)
print("page", pno + 1, "lines", len(lines), "items", len(items))
for it in items:
    print(f"Q{it['number']} conf={sum(it['line_confs'])/len(it['line_confs']):.2f}")
    print("  STEM:", it["stem"])
    print("  OPTS:", it["options"])
doc.close()
