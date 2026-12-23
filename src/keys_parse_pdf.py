"""Parse image-only official UPSC ESE answer-key PDFs via RapidOCR + coordinate pairing.

For each PDF, writes a .ocr.txt sidecar next to the raw file and a structured JSON
at question_bank/answer_keys/parsed/<year>_<stem>.json containing every series found.
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pymupdf
from rapidocr_onnxruntime import RapidOCR

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAW = Path("question_bank/answer_keys/raw")
PARSED = Path("question_bank/answer_keys/parsed")
PARSED.mkdir(parents=True, exist_ok=True)
OCR = RapidOCR()
DPI = 160

NUM = re.compile(r"^\d{1,3}$")
LET = re.compile(r"^([A-D])[\.\):]?$")


def ocr_page(page):
    pix = page.get_pixmap(dpi=DPI)
    arr = np.ascontiguousarray(np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, :3])
    res, _ = OCR(arr)
    boxes = []
    for box, txt, conf in (res or []):
        xs = [q[0] for q in box]; ys = [q[1] for q in box]
        t = (txt or "").strip()
        if not t or conf < 0.45:
            continue
        boxes.append({"x0": min(xs), "x1": max(xs), "y0": min(ys), "y1": max(ys), "t": t, "c": float(conf)})
    return boxes, pix.width, pix.height


def get_rows(boxes, tol):
    """Cluster boxes into horizontal rows by y-center."""
    rows = []
    for b in sorted(boxes, key=lambda b: (b["y0"] + b["y1"]) / 2):
        yc = (b["y0"] + b["y1"]) / 2
        if rows and abs(yc - rows[-1][0]) <= tol:
            rows[-1][1].append(b)
            rows[-1][0] = sum((q["y0"] + q["y1"]) / 2 for q in rows[-1][1]) / len(rows[-1][1])
        else:
            rows.append([yc, [b]])
    return [sorted(r[1], key=lambda b: b["x0"]) for r in rows]


def parse_page(boxes, w, h):
    """Return (header_text, series, subject, paper_hint, answers_dict, stats)."""
    heights = [b["y1"] - b["y0"] for b in boxes]
    medh = float(np.median(heights)) if heights else 12.0
    tol = max(8.0, 0.75 * medh)
    rows = get_rows(boxes, tol)
    # Identify data rows: >= 4 number tokens in the row
    data_rows = []
    for r in rows:
        nums = [b for b in r if NUM.fullmatch(b["t"])]
        if len(nums) >= 4:
            data_rows.append(r)
    header = " ".join(b["t"] for r in rows[:max(1, len(rows) - len(data_rows))] for b in r)
    # series from header
    sm = re.search(r"[Ss]eries\s*[\-:.]?\s*([A-D])\b", header) or re.search(r"\b([A-D])\s*[Ss]eries\b", header)
    series = sm.group(1) if sm else None
    subj = "MECH" if re.search(r"MECH|MCH|MECHANICAL", header.replace(" ", ""), re.I) else ("GAT" if "GAT" in header.upper() else "OTHER")
    paper = 1 if re.search(r"PAPER[\s\-]*I(?!I)|PAPER[\s\-]*1(?!\d)", header, re.I) else (2 if re.search(r"PAPER[\s\-]*II|PAPER[\s\-]*2", header, re.I) else None)
    m200 = re.search(r"200", header)
    if paper is None and m200:
        paper = 1
    elif paper is None and re.search(r"300", header):
        paper = 2
    # pair numbers with letters
    ans = {}
    conflicts = 0
    for r in data_rows:
        toks = [b for b in r if NUM.fullmatch(b["t"]) or LET.match(b["t"])]
        for i, b in enumerate(toks):
            if not NUM.fullmatch(b["t"]):
                continue
            n = int(b["t"])
            if n < 1 or n > 150:
                continue
            # next token should be the answer letter close on the right
            cand = None
            for c in toks[i + 1:]:
                m = LET.match(c["t"])
                if m and c["x0"] > b["x1"] and (c["x0"] - b["x1"]) < 2.5 * medh + 45:
                    cand = m.group(1)
                    break
                if NUM.fullmatch(c["t"]):
                    break
            if cand:
                if n in ans and ans[n] != cand:
                    conflicts += 1
                ans[n] = cand
    stats = {"rows": len(data_rows), "boxes": len(boxes), "pairs": len(ans), "conflicts": conflicts,
             "series": series, "subject": subj, "paper_hint": paper, "medh": round(medh, 1)}
    return header, series, subj, paper, ans, stats


def main():
    only = set(sys.argv[1:])
    for pdf in sorted(RAW.glob("*/*.pdf")):
        year = int(pdf.parent.name)
        if only and str(year) not in only:
            continue
        try:
            doc = pymupdf.open(pdf)
        except Exception as e:
            print("BAD PDF", pdf.name, str(e)[:80], flush=True)
            continue
        if len(doc) == 0:
            print("EMPTY PDF", pdf.name, flush=True)
            continue
        sidecar = pdf.with_suffix(pdf.suffix + ".ocr.txt")
        lines = []
        series_data = defaultdict(dict)
        series_stats = defaultdict(list)
        for pno, page in enumerate(doc):
            boxes, w, h = ocr_page(page)
            header, series, subj, paper, ans, stats = parse_page(boxes, w, h)
            lines.append(f"=== PAGE {pno+1} ({w}x{h}) | series={series} subject={subj} paper={paper} pairs={len(ans)}")
            lines.append(header)
            lines.append(" ".join(f"{n}:{v}" for n, v in sorted(ans.items())))
            if series and subj == "MECH" and ans:
                series_data[series].update(ans)
                series_stats[series].append({**stats, "page": pno + 1})
        doc.close()
        sidecar.write_text("\n".join(lines) + "\n", encoding="utf-8")
        out = PARSED / f"{pdf.stem}.json"
        info = {"file": str(pdf), "year": year, "series": {}}
        url_sidecar = pdf.with_suffix(pdf.suffix + ".url.txt")
        info["source"] = url_sidecar.read_text(encoding="utf-8").strip() if url_sidecar.exists() else ""
        for s, answers in sorted(series_data.items()):
            expected = 150 if year >= 2017 else 120
            missing = [n for n in range(1, expected + 1) if n not in answers]
            info["series"][s] = {
                "answers": {str(k): answers[k] for k in sorted(answers)},
                "count": len(answers), "missing": missing, "pages": series_stats[s],
            }
        out.write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8")
        print(pdf.name, "->", {s: (len(v["answers"]), len(v["missing"]), v["pages"][0]["paper_hint"])
                               for s, v in info["series"].items()}, flush=True)


if __name__ == "__main__":
    main()
