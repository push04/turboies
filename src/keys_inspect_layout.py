"""Inspect OCR box layout of downloaded official key PDFs."""
import glob
import sys
import numpy as np
import pymupdf
from rapidocr_onnxruntime import RapidOCR

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ocr = RapidOCR()
for pdf in sorted(glob.glob("question_bank/answer_keys/raw/*/*.pdf")):
    try:
        doc = pymupdf.open(pdf)
    except Exception as e:
        print("== BAD", pdf, str(e)[:80])
        continue
    if len(doc) < 1:
        print("== EMPTY", pdf)
        continue
    p = doc[0]
    pix = p.get_pixmap(dpi=150)
    arr = np.ascontiguousarray(np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, :3])
    res, _ = ocr(arr)
    rows = []
    for box, txt, conf in (res or []):
        xs = [q[0] for q in box]; ys = [q[1] for q in box]
        rows.append((min(ys), min(xs), max(xs), max(ys), txt, conf))
    print("==", pdf.split("\\")[-1], "pages", len(doc), "size", pix.width, pix.height, "boxes", len(rows))
    for r in sorted(rows, key=lambda r: (round(r[0] / 20), r[1]))[:26]:
        print(f"  y={r[0]:6.1f} x={r[1]:6.1f}-{r[2]:6.1f} c={r[5]:.2f} {r[4]!r}")
    doc.close()
