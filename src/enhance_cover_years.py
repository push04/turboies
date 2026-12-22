"""Try contrast/sharpen/threshold enhancement to recover faded year lines on covers."""
import sys
from pathlib import Path

import cv2
import numpy as np
import pymupdf
from rapidocr_onnxruntime import RapidOCR

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ocr = RapidOCR()

FILES = [
    "ESE_2010_ME_Objective_Paper2.pdf",
    "ESE_2011_ME_Objective_Paper1.pdf",
    "ESE_2011_ME_Objective_Paper2.pdf",
    "ESE_2012_ME_Objective_Paper1.pdf",
    "ESE_2012_ME_Objective_Paper2.pdf",
    "ESE_2013_ME_Objective_Paper2.pdf",
]

def variants(rgb):
    g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(g)
    _, otsu = cv2.threshold(clahe, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    sharp = cv2.addWeighted(clahe, 1.8, cv2.GaussianBlur(clahe, (0, 0), 1.2), -0.8, 0)
    return [("gray", g), ("clahe", clahe), ("otsu", otsu), ("sharp", sharp)]

for fn in FILES:
    p = next(Path("ESE_ME_Papers").rglob(fn))
    doc = pymupdf.open(str(p))
    print("====", fn)
    for pno in (0, 1):
        pix = doc[pno].get_pixmap(dpi=300)
        rgb = np.ascontiguousarray(
            np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, :3]
        )
        h = int(pix.height * (0.32 if pno == 0 else 0.12))
        crop = rgb[:h, :, :]
        up = cv2.resize(crop, None, fx=1.5, fy=1.5, interpolation=cv2.INTER_CUBIC)
        for name, arr in variants(up):
            res, _ = ocr(np.ascontiguousarray(arr))
            txt = " | ".join(t for _, t, s in (res or []) if s > 0.45)
            if txt:
                print(f" p{pno+1} {name}: {txt[:260]}")
    doc.close()
