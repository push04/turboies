"""OCR only the covers missing from question_bank/cover_ocr.json, saving after each file."""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pymupdf
from rapidocr_onnxruntime import RapidOCR

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
OCR = RapidOCR()
JSON = Path("question_bank/cover_ocr.json")
data = json.loads(JSON.read_text(encoding="utf-8"))
done = {r["file"] for r in data if r.get("cover_ocr", "").strip()}

files = []
for root, _, fs in os.walk("ESE_ME_Papers"):
    for fn in sorted(fs):
        if fn.lower().endswith(".pdf") and "Notif" not in fn and fn not in done:
            files.append(os.path.join(root, fn))
files.sort()

print(f"Missing covers: {len(files)}", flush=True)
for p in files:
    doc = pymupdf.open(p)
    pix = doc[0].get_pixmap(dpi=180)
    img = np.ascontiguousarray(
        np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
    )
    result, _ = OCR(img)
    text = " | ".join(line[1] for line in (result or []))
    row = {
        "file": os.path.basename(p),
        "relative": p.replace("\\", "/"),
        "pages": len(doc),
        "cover_ocr": text,
    }
    data = [r for r in data if r["file"] != row["file"]] + [row]
    data.sort(key=lambda r: r["relative"])
    JSON.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"=== {row['file']} pages={row['pages']} chars={len(text)}", flush=True)
    print(text[:700], flush=True)
    doc.close()
print("DONE", flush=True)
