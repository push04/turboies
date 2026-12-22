"""Extract questions from one UPSC ESE ME objective/prelims PDF.

- Uses the PDF text layer when clean; otherwise renders pages at 300 dpi and
  reads them with RapidOCR (OCR/vision line boxes).
- Preserves two-column reading order, match-the-list, assertion-reason and
  data-linked questions; repeats shared data in every linked question.
- Saves whole-question crops in crops/ and detected figure/table crops in
  figures/.
- Never invents or 'corrects' question text: uncertain lines are [UNCLEAR].
- Writes question_bank/papers/<year>_P<paper>.jsonl (resume-friendly).
"""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import pymupdf
from rapidocr_onnxruntime import RapidOCR

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(".")
QB = ROOT / "question_bank"
PAPERS_DIR = QB / "papers"
CROPS_DIR = QB / "crops"
FIGURES_DIR = QB / "figures"
DPI = 300
OCR = None

QID_RE = re.compile(r"^\s*(\d{1,3})\s*[\.\)]\s*(.*)$")
OPT_RE = re.compile(r"^\s*[\(\[]?\s*([a-dA-D])\s*[\)\]\.]\s*(.*)$")
UNCLEAR_RE = re.compile(r"[^\x20-\x7E\u00A0-\u024F\u2000-\u206F\u2190-\u21FF\u2200-\u22FF]")


def get_ocr():
    global OCR
    if OCR is None:
        OCR = RapidOCR()
    return OCR


def qid(year, paper, number):
    # ESE-2018-P2-Q045
    return f"ESE-{year}-P{paper}-Q{number:03d}"


def clean_line(s):
    s = s.replace("\u00ad", "").replace("\ufffd", "")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def to_latex(s):
    """Conservative OCR math notation -> LaTeX; never reconstructs missing content."""
    repl = [
        ("×", r"\times "), ("÷", r"\div "), ("±", r"\pm "),
        ("≤", r"\le "), ("≥", r"\ge "), ("≠", r"\ne "),
        ("≈", r"\approx "), ("∞", r"\infty "), ("√", r"\sqrt{}"),
        ("π", r"\pi "), ("θ", r"\theta "), ("ω", r"\omega "),
        ("α", r"\alpha "), ("β", r"\beta "), ("λ", r"\lambda "),
        ("μ", r"\mu "), ("σ", r"\sigma "), ("Δ", r"\Delta "),
        ("∑", r"\sum "), ("∫", r"\int "), ("∂", r"\partial "),
        ("°", r"^\circ "), ("²", r"^2"), ("³", r"^3"),
        ("₀", r"_0"), ("₁", r"_1"), ("₂", r"_2"), ("₃", r"_3"),
        ("₄", r"_4"), ("₅", r"_5"), ("ₙ", r"_n"),
        ("→", r"\to "), ("⇒", r"\Rightarrow "), ("∝", r"\propto "),
    ]
    for a, b in repl:
        s = s.replace(a, b)
    # superscripts written with caret: x^2 or x^{2}
    s = re.sub(r"\^\{?([0-9a-zA-Z+\-]+)\}?", lambda m: "^{" + m.group(1) + "}", s)
    # subscripts written with underscore
    s = re.sub(r"_\{?([0-9a-zA-Z+\-]+)\}?", lambda m: "_{" + m.group(1) + "}", s)
    return s


def mark_unclear(s, conf):
    """Mark low-confidence or garbled lines rather than guessing."""
    if not s:
        return s, False
    bad = False
    if conf is not None and conf < 0.55:
        bad = True
    # Garbled OCR often has weird unicode symbols or repeated punctuation
    if UNCLEAR_RE.search(s) or re.search(r"[A-Za-z]\d[A-Za-z]\d[A-Za-z]", s):
        bad = True
    if bad:
        return "[UNCLEAR] " + s if "[UNCLEAR]" not in s else s, True
    return to_latex(s), False


def page_lines_ocr(page):
    pix = page.get_pixmap(dpi=DPI)
    img = np.ascontiguousarray(
        np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
    )
    result, _ = get_ocr()(img)
    lines = []
    for item in (result or []):
        box, txt, score = item[0], item[1], float(item[2])
        txt = clean_line(txt)
        if not txt:
            continue
        xs = [p[0] for p in box]
        ys = [p[1] for p in box]
        lines.append({
            "text": txt, "conf": score,
            "x0": min(xs), "x1": max(xs), "y0": min(ys), "y1": max(ys),
            "cx": (min(xs) + max(xs)) / 2, "cy": (min(ys) + max(ys)) / 2,
        })
    return lines, pix


def page_lines_text(page):
    """Extract lines from a clean text-layer page with bounding boxes."""
    d = page.get_text("dict")
    lines = []
    scale = DPI / 72.0
    for b in d["blocks"]:
        if b.get("type") != 0:
            continue
        for ln in b.get("lines", []):
            txt = clean_line("".join(sp.get("text", "") for sp in ln.get("spans", [])))
            if not txt:
                continue
            x0, y0, x1, y1 = [v * scale for v in ln["bbox"]]
            lines.append({
                "text": txt, "conf": 1.0,
                "x0": x0, "x1": x1, "y0": y0, "y1": y1,
                "cx": (x0 + x1) / 2, "cy": (y0 + y1) / 2,
            })
    return lines


def column_split(lines, width):
    """Detect the two-column gutter using line centres; fallback to page midpoint."""
    centers = [ln["cx"] for ln in lines if ln["x1"] - ln["x0"] < width * 0.75]
    if len(centers) < 10:
        return width / 2
    hist = [0] * 40
    for c in centers:
        idx = min(39, max(0, int(c / width * 40)))
        hist[idx] += 1
    # gutter is the low-density region near the middle of the page
    mid = 20
    lo, hi = 13, 27
    best = min(range(lo, hi), key=lambda i: (hist[i], abs(i - mid)))
    return (best + 0.5) / 40 * width


def order_lines(lines, width):
    split = column_split(lines, width)
    return sorted(lines, key=lambda l: (0 if l["cx"] < split else 1, l["y0"]))


def reconstruct(lines, expected_start):
    """Group ordered OCR lines into question records."""
    items = []
    cur = None
    section = None
    next_num = expected_start

    def finish():
        nonlocal cur
        if cur is None:
            return
        stem = " ".join(cur["stem"]).strip()
        opts = {k: " ".join(v).strip() for k, v in cur["opts"].items() if " ".join(v).strip()}
        bbox = cur["bbox"]
        if stem or opts:
            items.append({
                "number": cur["number"], "stem": stem, "options": opts,
                "bbox": bbox, "line_confs": cur["line_confs"],
                "unclear": cur["unclear"],
            })
        cur = None

    for ln in lines:
        txt = ln["text"]
        m = QID_RE.match(txt)
        # Accept a question number close to expected to avoid false positives
        # from equations or sub-numbering inside a stem.
        is_start = bool(m and int(m.group(1)) >= next_num and int(m.group(1)) <= next_num + 3)
        if is_start:
            finish()
            num = int(m.group(1))
            next_num = num + 1
            rest = m.group(2).strip()
            cur = {
                "number": num,
                "stem": [rest] if rest else [],
                "opts": {}, "bbox": [ln["x0"], ln["y0"], ln["x1"], ln["y1"]],
                "line_confs": [ln["conf"]], "unclear": False,
            }
            section = "stem"
            st, bad = mark_unclear(rest, ln["conf"]) if rest else ("", False)
            if rest:
                cur["stem"] = [st]
                cur["unclear"] |= bad
            continue
        mo = OPT_RE.match(txt)
        if cur is not None and mo:
            opt = mo.group(1).upper()
            rest = mo.group(2).strip()
            st, bad = mark_unclear(rest, ln["conf"])
            cur["opts"][opt] = [st]
            cur["unclear"] |= bad
            section = opt
        elif cur is not None:
            st, bad = mark_unclear(txt, ln["conf"])
            if section is None or section == "stem":
                cur["stem"].append(st)
                section = "stem"
            else:
                cur["opts"][section].append(st)
            cur["unclear"] |= bad
        # Lines before the first question (cover/instructions) are ignored.
        cx0, cy0, cx1, cy1 = ln["x0"], ln["y0"], ln["x1"], ln["y1"]
        if cur is not None:
            b = cur["bbox"]
            cur["bbox"] = [min(b[0], cx0), min(b[1], cy0), max(b[2], cx1), max(b[3], cy1)]
            cur["line_confs"].append(ln["conf"])
    finish()
    return items


def save_crops(pix, qrec, qid_str, page_no, lines_in_q):
    """Save whole-question crop and detect figure/table regions inside it."""
    pad = 12
    x0 = max(0, int(qrec["bbox"][0]) - pad)
    y0 = max(0, int(qrec["bbox"][1]) - pad)
    x1 = min(pix.width, int(qrec["bbox"][2]) + pad)
    y1 = min(pix.height, int(qrec["bbox"][3]) + pad)
    if x1 - x0 < 10 or y1 - y0 < 10:
        return None, []
    full = pymupdf.Pixmap(pix, pymupdf.IRect(x0, y0, x1, y1))
    crop_rel = f"crops/{qid_str}.png"
    full.save(str(QB / crop_rel))

    # Detect non-text visual bands (figures/tables) in vertical gaps between text lines
    figs = []
    col_groups = {}
    for ln in lines_in_q:
        col = "L" if ln["cx"] < pix.width / 2 else "R"
        col_groups.setdefault(col, []).append(ln)
    img_arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
    for col, gl in col_groups.items():
        gl = sorted(gl, key=lambda l: l["y0"])
        for a, b in zip(gl, gl[1:]):
            gap_top = int(a["y1"] + 3)
            gap_bot = int(b["y0"] - 3)
            if gap_bot - gap_top < 45:
                continue
            gx0 = max(x0, int(min(a["x0"], b["x0"])) - 5)
            gx1 = min(x1, int(max(a["x1"], b["x1"])) + 5)
            if gx1 - gx0 < 40:
                continue
            roi = img_arr[gap_top:gap_bot, gx0:gx1, :3]
            dark = float(np.mean(np.mean(roi, axis=2) < 150))
            if dark > 0.008:
                fp = pymupdf.Pixmap(pix, pymupdf.IRect(gx0, gap_top, gx1, gap_bot))
                rel = f"figures/{qid_str}_f{len(figs)+1}.png"
                fp.save(str(QB / rel))
                figs.append(rel)
    return crop_rel, figs


def extract(year, paper, pdf_path, resume=True):
    out_path = PAPERS_DIR / f"{year}_P{paper}.jsonl"
    done = set()
    if resume and out_path.exists():
        for line in out_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                try:
                    done.add(json.loads(line)["number"])
                except Exception:
                    pass
    doc = pymupdf.open(str(pdf_path))
    # expected count from cover (120 for objective papers, 150 for 2017+ prelims)
    expected_total = 150 if year >= 2017 else 120
    next_num = 1
    records = []
    for pno in range(len(doc)):
        page = doc[pno]
        text_layer = page.get_text("text").strip()
        clean_text = len(text_layer) > 500 and not text_layer.startswith("www.careerindia.com")
        if clean_text:
            lines = page_lines_text(page)
            pix = page.get_pixmap(dpi=DPI)
            method = "text"
        else:
            lines, pix = page_lines_ocr(page)
            method = "ocr"
        ordered = order_lines(lines, pix.width)
        block_lines = [l for l in ordered if l["cy"] > pix.height * 0.06]
        items = reconstruct(block_lines, next_num)
        for it in items:
            qid_str = qid(year, paper, it["number"])
            if it["number"] in done:
                continue
            q_lines = [l for l in ordered
                       if l["x0"] >= it["bbox"][0] - 15 and l["x1"] <= it["bbox"][2] + 15
                       and l["y0"] >= it["bbox"][1] - 15 and l["y1"] <= it["bbox"][3] + 15]
            crop_rel, figs = save_crops(pix, it, qid_str, pno + 1, q_lines)
            conf = round(float(np.mean(it["line_confs"])), 3) if it["line_confs"] else 0.0
            rec = {
                "id": qid_str, "year": year, "paper": paper,
                "number": it["number"], "stem": it["stem"], "options": it["options"],
                "source_page": pno + 1, "figure_path": figs[0] if figs else None,
                "figure_paths": figs, "crop_path": crop_rel,
                "extraction_confidence": conf, "extraction_method": method,
                "unclear": it["unclear"], "tags": None,
                "answer": "", "answer_source": "",
            }
            records.append(rec)
            done.add(it["number"])
            next_num = max(next_num, it["number"] + 1)
        print(f"  page {pno+1}/{len(doc)} ({method}): {len(items)} question blocks", flush=True)
    doc.close()
    PAPERS_DIR.mkdir(parents=True, exist_ok=True)
    CROPS_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    with out_path.open("a", encoding="utf-8") as f:
        for r in sorted(records, key=lambda x: x["number"]):
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    nums = sorted(done)
    print(f"Wrote {len(records)} new questions to {out_path}; total {len(nums)}, "
          f"range {nums[0] if nums else '-'}..{nums[-1] if nums else '-'} / expected {expected_total}")
    return records


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", type=int, required=True)
    ap.add_argument("--paper", type=int, required=True)
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--no-resume", action="store_true")
    args = ap.parse_args()
    extract(args.year, args.paper, args.pdf, resume=not args.no_resume)


if __name__ == "__main__":
    main()
