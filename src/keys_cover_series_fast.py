"""Fast cover-series extraction (2009-2026): OCR top 22% of page 1."""
import glob
import json
import os
import re
import sys
from pathlib import Path
import numpy as np
import pymupdf
from rapidocr_onnxruntime import RapidOCR

os.environ["OMP_NUM_THREADS"] = "1"
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ocr = RapidOCR()
out = {}
for fp in sorted(glob.glob("ESE_ME_Papers/*/*.pdf")):
    bn = os.path.basename(fp)
    m = re.search(r"(\d{4})_ME_(.+)", bn)
    yr = int(m.group(1))
    if yr < 2009:
        continue
    key = f"{yr}_P" + ("1" if "Paper1" in bn else "2")
    doc = pymupdf.open(fp)
    p = doc[0].get_pixmap(dpi=110)
    arr = np.ascontiguousarray(np.frombuffer(p.samples, dtype=np.uint8).reshape(p.height, p.width, p.n)[:, :, :3])
    crop = np.ascontiguousarray(arr[:int(p.height * 0.24), :, :])
    res, _ = ocr(crop)
    boxes = []
    for b, t, c in (res or []):
        xs = [q[0] for q in b]; ys = [q[1] for q in b]
        boxes.append((min(ys), min(xs), max(xs), max(ys), t.strip(), float(c)))
    doc.close()
    s_idx = [i for i, b in enumerate(boxes) if re.search(r"SERIES", b[4], re.I)]
    series = None
    for i in s_idx:
        sy = boxes[i][0]
        cands = [b for b in boxes if b[0] > sy + 8 and b[0] < sy + 90 and re.fullmatch(r"[A-D][\.\)]?", b[4])]
        if cands:
            series = min(cands, key=lambda b: b[0])[4][0]
            break
    tbc = None
    for b in boxes:
        mm = re.search(r"T\.?\s*B\.?\s*C\.?\s*[:\-]?\s*([A-Z0-9\-\s]+)", b[4], re.I)
        if mm:
            tbc = mm.group(1).strip()
            break
    out[key] = {"file": fp, "series": series, "tbc": tbc,
                "boxes": [(round(b[0]), round(b[1]), b[4]) for b in boxes[:12]]}
    print(key, "series=", series, "tbc=", tbc, flush=True)

Path("question_bank/answer_keys/cover_series.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
