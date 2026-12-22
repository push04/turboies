"""High-DPI verification of two anomalous covers: 2015 P1 year and 2014 P2 paper number."""
import sys
import numpy as np
import pymupdf
from rapidocr_onnxruntime import RapidOCR

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ocr = RapidOCR()
files = [
    "ESE_ME_Papers/2015/ESE_2015_ME_Objective_Paper1.pdf",
    "ESE_ME_Papers/2014/ESE_2014_ME_Objective_Paper2.pdf",
]
for f in files:
    doc = pymupdf.open(f)
    page = doc[0]
    pix = page.get_pixmap(dpi=300)
    img = np.ascontiguousarray(
        np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
    )
    result, _ = ocr(img)
    print("====", f)
    for box, txt, score in (result or []):
        y = min(p[1] for p in box)
        if y > pix.height * 0.55:
            break
        print(f" {y:6.0f} [{score:.2f}] {txt}")
    doc.close()
