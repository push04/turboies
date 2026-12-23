"""Debug OCR box layout of an answer key page."""
import sys
import numpy as np
import pymupdf
from rapidocr_onnxruntime import RapidOCR

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
pdf = sys.argv[1]
pno = int(sys.argv[2]) - 1
dpi = int(sys.argv[3]) if len(sys.argv) > 3 else 200
ocr = RapidOCR()
pix = pymupdf.open(pdf)[pno].get_pixmap(dpi=dpi)
arr = np.ascontiguousarray(np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, :3])
res, _ = ocr(arr)
rows = []
for box, txt, conf in (res or []):
    xs = [p[0] for p in box]; ys = [p[1] for p in box]
    rows.append((min(ys), min(xs), max(xs), max(ys), txt, conf))
for r in sorted(rows, key=lambda r: (round(r[0] / 30), r[1]))[:90]:
    print(f"y={r[0]:7.1f} x={r[1]:7.1f}-{r[2]:7.1f} c={r[5]:.2f} {r[4]!r}")
