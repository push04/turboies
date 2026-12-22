"""Add GPU/CPU split modes to extract_paper.py (idempotent). Usage: python patch_split.py <path>
OCR_ONLY=1 OCR_DUMP=dir : (Colab/GPU) OCR pages, write per-page lines JSON, skip crops/reconstruct (output is tiny)
OCR_REPLAY=dir          : (local/CPU) load saved lines instead of running OCR; renders pages + crops + reconstructs locally"""
import sys
p = sys.argv[1]; s = open(p, encoding="utf-8").read()
if "OCR_REPLAY" in s: print("already patched"); sys.exit()
def rep(a, b):
    global s
    assert s.count(a) == 1, a[:50]; s = s.replace(a, b)
rep("import json\nimport re\n", "import json\nimport os\nimport re\n")
rep("DPI = 300\n", 'DPI = 300\nOCR_DUMP = os.environ.get("OCR_DUMP"); OCR_REPLAY = os.environ.get("OCR_REPLAY"); OCR_ONLY = os.environ.get("OCR_ONLY") == "1"\n_CTX = {"key": "", "pno": 0}\n')
rep("    gx = find_gutter(img)\n", '    if OCR_REPLAY:\n        return json.loads((Path(OCR_REPLAY) / f"{_CTX[\'key\']}_p{_CTX[\'pno\']}.json").read_text(encoding="utf-8")), pix\n    gx = find_gutter(img)\n')
rep("        lines.extend(part)\n    return lines, pix", '        lines.extend(part)\n    if OCR_DUMP:\n        Path(OCR_DUMP).mkdir(parents=True, exist_ok=True)\n        (Path(OCR_DUMP) / f"{_CTX[\'key\']}_p{_CTX[\'pno\']}.json").write_text(json.dumps(lines, default=float), encoding="utf-8")\n    return lines, pix')
rep('            lines, pix = page_lines_ocr(page)\n            method = "ocr"\n', '            _CTX["key"] = f"{year}_P{paper}"; _CTX["pno"] = pno\n            lines, pix = page_lines_ocr(page)\n            method = "ocr"\n            if OCR_ONLY:\n                print(f"  page {pno+1}/{len(doc)}: ocr dumped", flush=True); continue\n')
rep("    doc.close()\n    PAPERS_DIR.mkdir(parents=True, exist_ok=True)\n", "    doc.close()\n    if OCR_ONLY:\n        print('OCR-only done'); return []\n    PAPERS_DIR.mkdir(parents=True, exist_ok=True)\n")
open(p, "w", encoding="utf-8").write(s); print("patched", p)
