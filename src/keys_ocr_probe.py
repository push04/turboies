"""OCR probe for an answer-key PDF."""
import sys
import numpy as np
import pymupdf
from rapidocr_onnxruntime import RapidOCR

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
pdf, dpi = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 200
ocr = RapidOCR()
doc = pymupdf.open(pdf)
for i, page in enumerate(doc):
    pix = page.get_pixmap(dpi=dpi)
    arr = np.ascontiguousarray(np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, :3])
    res, _ = ocr(arr)
    txt = " | ".join(x[1] for x in (res or []) if x[2] > 0.4)
    print(f"== page {i+1} ({pix.width}x{pix.height}) len={len(txt)}")
    print(txt[:900])
doc.close()
