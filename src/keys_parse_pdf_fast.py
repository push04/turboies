"""Fast two-stage parse of official UPSC answer-key PDFs.

Stage 1: low-res header scan of every page to find Mechanical Engineering pages.
Stage 2: full OCR only of those pages, then coordinate pairing of number/letter.
"""
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

os.environ["OMP_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np
import pymupdf
from rapidocr_onnxruntime import RapidOCR

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAW = Path("question_bank/answer_keys/raw")
PARSED = Path("question_bank/answer_keys/parsed")
PARSED.mkdir(parents=True, exist_ok=True)
OCR = RapidOCR(det_intra_op_num_threads=1, cls_intra_op_num_threads=1, rec_intra_op_num_threads=1,
               det_inter_op_num_threads=1, cls_inter_op_num_threads=1, rec_inter_op_num_threads=1)
DPI = 150
NUM = re.compile(r"^\d{1,3}$")
LET = re.compile(r"^([A-D])[\.\):]?$")


def ocr_arr(arr):
    res, _ = OCR(np.ascontiguousarray(arr))
    boxes = []
    for box, txt, conf in (res or []):
        t = (txt or "").strip()
        if not t or conf < 0.45:
            continue
        xs = [q[0] for q in box]; ys = [q[1] for q in box]
        boxes.append({"x0": min(xs), "x1": max(xs), "y0": min(ys), "y1": max(ys), "t": t, "c": float(conf)})
    return boxes


def pix_arr(page, dpi):
    pix = page.get_pixmap(dpi=dpi)
    arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, :3]
    return arr, pix.width, pix.height


def get_rows(boxes, tol):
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
    heights = [b["y1"] - b["y0"] for b in boxes]
    medh = float(np.median(heights)) if heights else 12.0
    tol = max(8.0, 0.75 * medh)
    rows = get_rows(boxes, tol)
    data_rows = [r for r in rows if sum(1 for b in r if NUM.fullmatch(b["t"])) >= 4]
    header = " ".join(b["t"] for r in rows[:max(1, len(rows) - len(data_rows))] for b in r)
    sm = re.search(r"[Ss]eries\s*[\-:.]?\s*([A-D])\b", header) or re.search(r"\b([A-D])\s*[Ss]eries\b", header)
    series = sm.group(1) if sm else None
    hc = header.replace(" ", "")
    subj = "MECH" if re.search(r"MECH|MCH", hc, re.I) else ("GAT" if "GAT" in hc.upper() else "OTHER")
    paper = 1 if re.search(r"PAPER[\s\-]*I(?!I)|PAPER[\s\-]*1(?!\d)", header, re.I) else (
        2 if re.search(r"PAPER[\s\-]*II|PAPER[\s\-]*2", header, re.I) else None)
    if paper is None and "200" in header:
        paper = 1
    elif paper is None and "300" in header:
        paper = 2
    ans, conflicts = {}, 0
    for r in data_rows:
        toks = [b for b in r if NUM.fullmatch(b["t"]) or LET.match(b["t"])]
        for i, b in enumerate(toks):
            if not NUM.fullmatch(b["t"]):
                continue
            n = int(b["t"])
            if n < 1 or n > 150:
                continue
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
    return header, series, subj, paper, ans, {"rows": len(data_rows), "boxes": len(boxes),
                                              "pairs": len(ans), "conflicts": conflicts,
                                              "series": series, "subject": subj, "paper_hint": paper}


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
        n = len(doc)
        # Stage 1: quick header scan
        scan = []
        for pno, page in enumerate(doc):
            arr, w, h = pix_arr(page, 65)
            head = np.ascontiguousarray(arr[:int(h * 0.30), :, :])
            hb = ocr_arr(head)
            ht = "".join(b["t"] for b in hb).replace(" ", "")
            is_mech = bool(re.search(r"MECH|MCH", ht, re.I))
            sm = re.search(r"[Ss]eries[\-:.]?([A-D])\b", ht)
            scan.append((pno, is_mech, sm.group(1) if sm else None, ht[:100]))
        print(pdf.name, "pages", n, "mech pages", [s[0] + 1 for s in scan if s[1]], flush=True)
        # Stage 2: full OCR on Mechanical pages (or all pages if <= 4 and none matched)
        targets = [s[0] for s in scan if s[1]]
        if not targets and n <= 4:
            targets = list(range(n))
        lines, series_data, series_stats = [], defaultdict(dict), defaultdict(list)
        for pno in targets:
            page = doc[pno]
            arr, w, h = pix_arr(page, DPI)
            boxes = ocr_arr(arr)
            header, series, subj, paper, ans, stats = parse_page(boxes, w, h)
            lines.append(f"=== PAGE {pno+1} ({w}x{h}) | series={series} subject={subj} paper={paper} pairs={len(ans)}")
            lines.append(header)
            lines.append(" ".join(f"{k}:{v}" for k, v in sorted(ans.items())))
            if (series or scan[pno][2]) and ans:
                s = series or scan[pno][2]
                series_data[s].update(ans)
                series_stats[s].append({**stats, "page": pno + 1})
        doc.close()
        pdf.with_suffix(pdf.suffix + ".ocr.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        info = {"file": str(pdf), "year": year, "series": {}}
        sf = pdf.with_suffix(pdf.suffix + ".url.txt")
        info["source"] = sf.read_text(encoding="utf-8").strip() if sf.exists() else ""
        expected = 150 if year >= 2017 else 120
        for s, answers in sorted(series_data.items()):
            info["series"][s] = {
                "answers": {str(k): answers[k] for k in sorted(answers)},
                "count": len(answers), "missing": [q for q in range(1, expected + 1) if q not in answers],
                "pages": series_stats[s],
            }
        (PARSED / f"{pdf.stem}.json").write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8")
        print("  ->", {s: (len(v["answers"]), len(v["missing"]), [p["paper_hint"] for p in v["pages"]])
                       for s, v in info["series"].items()}, flush=True)


if __name__ == "__main__":
    main()
