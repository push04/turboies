"""300 dpi verification of flagged covers, plus 2016 P1/P2 content comparison."""
import csv
import sys
from pathlib import Path

import numpy as np
import pymupdf
from rapidocr_onnxruntime import RapidOCR

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
OUT = Path("question_bank/flagged_cover_ocr.txt")
ocr = RapidOCR()

flags = [r["file"] for r in csv.DictReader(open("question_bank/manifest.csv", encoding="utf-8"))
         if r["status"].startswith("NEEDS_REVIEW")]
lines_out = []
for fn in flags:
    p = next(Path("ESE_ME_Papers").rglob(fn))
    doc = pymupdf.open(str(p))
    pix = doc[0].get_pixmap(dpi=300)
    img = np.ascontiguousarray(
        np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
    )
    result, _ = ocr(img)
    lines_out.append("=== " + fn)
    for box, txt, score in (result or []):
        y = min(q[1] for q in box)
        if y < pix.height * 0.48 or "items" in txt.lower() or "questions" in txt.lower():
            lines_out.append(f" {y:6.0f} [{score:.2f}] {txt}")
    lines_out.append("")
    doc.close()

# Compare first-page question text of 2016 P1 and P2 (same => duplicate file).
lines_out.append("=== 2016 P1/P2 FIRST-PAGE CONTENT CHECK")
for fn in ("ESE_2016_ME_Objective_Paper1.pdf", "ESE_2016_ME_Objective_Paper2.pdf"):
    p = next(Path("ESE_ME_Papers").rglob(fn))
    doc = pymupdf.open(str(p))
    pix = doc[1].get_pixmap(dpi=220)
    img = np.ascontiguousarray(
        np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
    )
    result, _ = ocr(img)
    lines_out.append("--- " + fn)
    for box, txt, score in (result or [])[:35]:
        lines_out.append(f"  [{score:.2f}] {txt}")
    doc.close()

OUT.write_text("\n".join(lines_out), encoding="utf-8")
print(f"Wrote {OUT} ({len(lines_out)} lines)")
