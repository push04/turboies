"""OCR cover page of each paper PDF to extract booklet series letter and T.B.C. code."""
import os
import re
import sys
import numpy as np
import pymupdf
from rapidocr_onnxruntime import RapidOCR

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
os.environ.setdefault("PYTHONIOENCODING", "utf-8")
ocr = RapidOCR()
base = "ESE_ME_Papers"
for yr in range(2009, 2027):
    import glob
    for fp in sorted(glob.glob(f"{base}/{yr}/*.pdf")):
        doc = pymupdf.open(fp)
        pix = doc[0].get_pixmap(dpi=150)
        arr = np.ascontiguousarray(np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, :3])
        res, _ = ocr(arr)
        boxes = []
        for box, txt, conf in (res or []):
            xs = [q[0] for q in box]; ys = [q[1] for q in box]
            boxes.append((min(ys), min(xs), max(xs), max(ys), txt, conf))
        tbcs = [b for b in boxes if re.search(r"T\.?B\.?C\.?|SERIES|BOOKLET", b[4], re.I)]
        # single-letter tokens near 'Booklet Series' or 'Series'
        letters = [b for b in boxes if re.fullmatch(r"[A-D][\.\)]?", b[4]) and b[0] < 420]
        print(os.path.basename(fp), "| TBC:", [(round(b[0]), round(b[1]), b[4]) for b in tbcs[:4]],
              "| letters:", [(round(b[0]), round(b[1]), b[4], round(b[5], 2)) for b in letters[:8]])
        doc.close()
