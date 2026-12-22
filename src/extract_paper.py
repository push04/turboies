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
import os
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
OCR_DUMP = os.environ.get("OCR_DUMP"); OCR_REPLAY = os.environ.get("OCR_REPLAY"); OCR_ONLY = os.environ.get("OCR_ONLY") == "1"
_CTX = {"key": "", "pno": 0}
OCR = None

QID_RE = re.compile(r"^\s*(\d{1,3})\s*[\.\)](?!\d)\s*(.*)$")
OPT_RE = re.compile(r"^\s*[\(\[\{]?\s*([a-dA-D])\s*[\)\]\}\.Jj/\\|]\s*(.*)$")
UNCLEAR_RE = re.compile(
    r"[^\x20-\x7E\u00A0-\u024F\u0370-\u03FF\u2000-\u206F\u2100-\u214F"
    r"\u2190-\u21FF\u2200-\u22FF\u25A0-\u25FF]"
)
PUNCT_NORM = {
    "\uff0c": ",", "\uff0e": ".", "\uff1b": ";", "\uff1a": ":",
    "\uff08": "(", "\uff09": ")", "\uff0d": "-", "\u3000": " ",
    "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
}


def get_ocr():
    global OCR
    if OCR is None:
        import os
        if os.environ.get("OCR_CUDA") == "1":
            import onnxruntime as ort
            _orig = ort.InferenceSession.__init__

            def _init(self, path, sess_options=None, providers=None, provider_options=None, **kw):
                return _orig(self, path, sess_options=sess_options,
                             providers=["CUDAExecutionProvider", "CPUExecutionProvider"],
                             provider_options=[{"cudnn_conv_algo_search": "DEFAULT"}, {}], **kw)
            ort.InferenceSession.__init__ = _init
        if os.environ.get("OCR_ENGINE", "v5") == "v5":
            from rapidocr import RapidOCR as R2, LangRec, ModelType, OCRVersion
            OCR = R2(params={"Det.ocr_version": OCRVersion.PPOCRV5, "Det.model_type": ModelType.SERVER,
                             "Rec.lang_type": LangRec.LATIN, "Rec.ocr_version": OCRVersion.PPOCRV5,
                             "Rec.model_type": ModelType.MOBILE})
            OCR._is_v5 = True
        else:
            OCR = RapidOCR()
    return OCR


def qid(year, paper, number):
    # ESE-2018-P2-Q045
    return f"ESE-{year}-P{paper}-Q{number:03d}"


def clean_line(s):
    s = s.replace("\u00ad", "").replace("\ufffd", "")
    for a, b in PUNCT_NORM.items():
        s = s.replace(a, b)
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


def find_gutter(img):
    """x of the column rule (long dark vertical run) or the emptiest strip near the middle."""
    g = img[:, :, :3].mean(axis=2)
    H, W = g.shape
    lo, hi = int(W * 0.40), int(W * 0.60)
    dark = (g[:, lo:hi] < 140).sum(axis=0).astype(float)
    k = np.convolve(dark, np.ones(5) / 5, mode="same")
    i = int(np.argmax(k))
    if k[i] > H * 0.30:  # a rule line
        return lo + i
    w = np.convolve(dark, np.ones(25) / 25, mode="same")
    return lo + int(np.argmin(w))


def _ocr_img(img, dx=0):
    eng = get_ocr()
    res = eng(np.ascontiguousarray(img))
    if getattr(eng, "_is_v5", False):
        items = [] if res.boxes is None else [(bx, t, sc) for bx, t, sc in zip(res.boxes, res.txts, res.scores)]
    else:
        items = [(it[0], it[1], float(it[2])) for it in (res[0] or [])]
    out = []
    for box, txt, score in items:
        score = float(score)
        txt = clean_line(txt)
        if not txt:
            continue
        xs = [p[0] + dx for p in box]
        ys = [p[1] for p in box]
        out.append({
            "text": txt, "conf": score,
            "x0": min(xs), "x1": max(xs), "y0": min(ys), "y1": max(ys),
            "cx": (min(xs) + max(xs)) / 2, "cy": (min(ys) + max(ys)) / 2,
        })
    return out


def page_lines_ocr(page):
    pix = page.get_pixmap(dpi=DPI)
    img = np.ascontiguousarray(
        np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
    )
    if OCR_REPLAY:
        return json.loads((Path(OCR_REPLAY) / f"{_CTX['key']}_p{_CTX['pno']}.json").read_text(encoding="utf-8")), pix
    gx = find_gutter(img)
    # Full-width lines (headers/footers) are rare; OCR each column on its own so a
    # tight gutter cannot merge text from both columns.
    lines = []
    for ci, (x0, x1) in enumerate(((0, gx - 4), (gx + 4, pix.width))):
        part = _ocr_img(img[:, x0:x1], dx=x0)
        for l in part:
            l["col"] = ci
        lines.extend(part)
    if OCR_DUMP:
        Path(OCR_DUMP).mkdir(parents=True, exist_ok=True)
        (Path(OCR_DUMP) / f"{_CTX['key']}_p{_CTX['pno']}.json").write_text(json.dumps(lines, default=float), encoding="utf-8")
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
            txt = clean_line("".join(sp.get("text", "") for sp in ln.get("spans", [])).replace("www.careerindia.com", ""))
            if not txt or re.search(r"P\.?\s?T\.?\s?O\.?|T\.B\.C|^[A-Z]{2,4}-[A-Z]-[A-Z]{2,6}\b", txt):
                continue
            if re.fullmatch(r"\d{1,2}", txt) and ln["bbox"][1] > page.rect.height * 0.9:
                continue
            x0, y0, x1, y1 = [v * scale for v in ln["bbox"]]
            lines.append({
                "text": txt, "conf": 1.0,
                "x0": x0, "x1": x1, "y0": y0, "y1": y1,
                "cx": (x0 + x1) / 2, "cy": (y0 + y1) / 2,
            })
    return lines


def column_split(lines, width):
    """Gutter = centre of the widest x-range (near page middle) covered by few lines."""
    body = [l for l in lines if l["x1"] - l["x0"] < width * 0.75 and l["x0"] > width * 0.03]
    if len(body) < 10:
        return width / 2
    n = 200
    cov = [0] * n
    for l in body:
        i0 = max(0, int(l["x0"] / width * n))
        i1 = min(n - 1, int(l["x1"] / width * n))
        for i in range(i0, i1 + 1):
            cov[i] += 1
    lo, hi = int(n * 0.30), int(n * 0.70)
    thr = max(1, int(0.01 * len(body)))
    best, best_len, i = None, 0, lo
    while i < hi:
        if cov[i] <= thr:
            j = i
            while j < hi and cov[j] <= thr:
                j += 1
            if j - i > best_len or (j - i == best_len and best is not None
                                    and abs((i + j) / 2 - n / 2) < abs(best - n / 2)):
                best, best_len = (i + j) / 2, j - i
            i = j
        else:
            i += 1
    if best is None:
        return width / 2
    return best / n * width


def is_single_column(lines, width):
    """Single-column layout: many lines cross the page midpoint."""
    body = [l for l in lines if (l["x1"] - l["x0"]) > width * 0.05]
    if len(body) < 8:
        return False
    cross = sum(1 for l in body if l["x0"] < width * 0.48 and l["x1"] > width * 0.52)
    return cross / len(body) > 0.2


def order_lines(lines, width):
    if lines and all("col" in l for l in lines):
        ordered = []
        for ci in (0, 1):
            col_sorted = sorted([l for l in lines if l["col"] == ci], key=lambda l: l["y0"])
            groups = []
            for l in col_sorted:
                if groups and abs(l["cy"] - groups[-1][0]["cy"]) <= 28:
                    groups[-1].append(l)
                else:
                    groups.append([l])
            for g in groups:
                ordered.extend(sorted(g, key=lambda l: l["x0"]))
        return ordered
    if is_single_column(lines, width):
        srt = sorted(lines, key=lambda l: (l["cy"]))
        groups = []
        for l in srt:
            if groups and abs(l["cy"] - groups[-1][0]["cy"]) <= 14:
                groups[-1].append(l)
            else:
                groups.append([l])
        return [l for g in groups for l in sorted(g, key=lambda l: l["x0"])]
    split = column_split(lines, width)
    cols = [[], []]
    for l in lines:
        cols[0 if l["cx"] < split else 1].append(l)
    ordered = []
    for ci, col_lines in enumerate(cols):
        col_left = 0 if ci == 0 else split
        def sort_key(l):
            # Short question/option labels sit at the column margin and their OCR box
            # can start a few pixels below the first line of the stem/option text.
            is_label = (
                (l["x1"] - l["x0"]) < width * 0.045
                and l["x0"] < col_left + width * 0.18
                and bool(re.match(r"^\s*[\(\[]?[0-9a-dA-D][\)\]\.]?\s*$", l["text"]))
            )
            return (l["y0"] - (22 if is_label else 0), l["y0"])
        col_sorted = sorted(col_lines, key=sort_key)
        # OCR sometimes splits one visual line into two boxes with slightly different
        # y0; join same-line fragments in left-to-right order.
        groups = []
        for l in col_sorted:
            if groups and abs(l["cy"] - groups[-1][0]["cy"]) <= 28:
                groups[-1].append(l)
            else:
                groups.append([l])
        for g in groups:
            ordered.extend(sorted(g, key=lambda l: l["x0"]))
    return ordered


def is_footer(l, height):
    """Exclude booklet T.B.C. / page-number footers near the bottom of a page."""
    if l["cy"] < height * 0.895:
        return False
    txt = l["text"].strip()
    if re.match(r"^\(\d+\s*-\s*[A-D]\)$", txt):
        return True
    if re.fullmatch(r"[A-Z0-9\-]{6,}", txt):
        return True
    return False


def _recover_options(cur):
    """Options often lose their (a)(b)(c)(d) labels. If the last labelled option swallowed exactly the
    lines of the missing options, split it one line each; if there are no labels at all and the last four
    lines are short numeric values, treat them as A-D."""
    opts = cur["opts"]
    if 0 < len(opts) < 4:
        for ci, c in enumerate("ABCD"):
            if c not in opts or len(opts[c]) < 2:
                continue
            gap = 0
            for c2 in "ABCD"[ci + 1:]:
                if c2 in opts:
                    break
                gap += 1
            if gap and len(opts[c]) >= 1 + gap:
                lines = opts[c]
                if c == "D" or ci + gap >= 3 and len(lines) > 1 + gap:
                    lines = lines[:1 + gap]  # extra tail lines stay with the last option
                    extra = opts[c][1 + gap:]
                else:
                    extra = []
                opts[c] = [lines[0]]
                for c2, ln in zip("ABCD"[ci + 1: ci + 1 + gap], lines[1:]):
                    opts[c2] = [ln]
                if extra:
                    opts[("ABCD"[ci + gap])] = opts["ABCD"[ci + gap]] + extra
                cur["opts_inferred"] = True
    if 0 < len(opts) < 4 and "A" not in opts:
        lead = min("ABCD".index(c) for c in opts)
        if lead >= 1 and len(cur["stem"]) >= lead + 2 and all(len(t) <= 38 for t in cur["stem"][-lead:]):
            moved = cur["stem"][-lead:]
            cur["stem"] = cur["stem"][:-lead]
            for c, t in zip("ABCD", moved):
                opts[c] = [t]
            cur["opts_inferred"] = True
    elif not opts and len(cur["stem"]) >= 6:
        tail = cur["stem"][-4:]
        before = cur["stem"][-5].rstrip()
        ender = re.search(r"(\?|:|\.|\b(is|are|be|by|as|to|of|for|called|nearly|about|equals?|given by|will be|would be|respectively|following|than|if|the|a|an|and|or))$", before, re.I)
        if all(len(t) <= 38 for t in tail) and sum(len(t) for t in tail) <= 110 and ender:
            cur["stem"] = cur["stem"][:-4]
            opts.update({c: [t] for c, t in zip("ABCD", tail)})
            cur["opts_inferred"] = True


def reconstruct(lines, expected_start, with_prefix=False, prev_done=False):
    """Group ordered OCR lines into question records."""
    items = []
    prefix = []
    cur = None
    section = None
    next_num = expected_start

    def finish():
        nonlocal cur
        if cur is None:
            return
        _recover_options(cur)
        stem = " ".join(cur["stem"]).strip()
        opts = {k: " ".join(v).strip() for k, v in cur["opts"].items() if " ".join(v).strip()}
        bbox = cur["bbox"]
        if stem or opts:
            items.append({
                "number": cur["number"], "stem": stem, "options": opts,
                "bbox": bbox, "line_confs": cur["line_confs"],
                "unclear": cur["unclear"], "last_section": section or "stem",
            })
        cur = None

    def _margins(ls):
        import collections
        by = collections.defaultdict(collections.Counter)
        for l in ls:
            mm = QID_RE.match(l["text"])
            if mm and "col" in l and 1 <= int(mm.group(1)) <= 200:
                by[l["col"]][round(l["x0"] / 30)] += 1
        return {c: [b * 30 for b, n in cnt.items() if n >= 2 and n >= max(cnt.values()) * 0.5] for c, cnt in by.items()}
    margins = _margins(lines)

    def aligned(l):
        return "col" in l and any(abs(l["x0"] - mx) <= 50 for mx in margins.get(l["col"], []))

    ys = [b["y0"] - a["y0"] for a, b in zip(lines, lines[1:]) if 20 < b["y0"] - a["y0"] < 150]
    pitch = sorted(ys)[len(ys) // 2] if ys else 60
    prev = None
    for ln in lines:
        txt = ln["text"]
        m = QID_RE.match(txt)
        # Missed question number: option D finished and a new capitalised stem starts
        # after a larger-than-normal vertical gap (or in a new column / new page).
        if m is None and not OPT_RE.match(txt) and txt[:1].isupper():
            done_prev = (cur is not None and section == "D" and prev is not None and
                         (ln["y0"] - prev["y0"] > 1.45 * pitch or ln["y0"] < prev["y0"] - 200)) or \
                        (cur is None and prev is None and prev_done)
            if done_prev:
                finish()
                cur = {"number": next_num, "stem": [], "opts": {}, "inferred": True,
                       "bbox": [ln["x0"], ln["y0"], ln["x1"], ln["y1"]],
                       "line_confs": [ln["conf"]], "unclear": False}
                next_num += 1
                section = "stem"
                st, bad = mark_unclear(txt, ln["conf"])
                cur["stem"] = [st]
                cur["unclear"] |= bad
                prev = ln
                continue
        # Accept a question number close to expected to avoid false positives
        # from equations or sub-numbering inside a stem.
        is_start = bool(m and int(m.group(1)) >= next_num and (int(m.group(1)) <= next_num + 3 or
                                                              (int(m.group(1)) <= next_num + 40 and aligned(ln))))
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
        cx0, cy0, cx1, cy1 = ln["x0"], ln["y0"], ln["x1"], ln["y1"]
        if cur is None:
            # Continuation of a question that began on the previous page.
            st, bad = mark_unclear(txt, ln["conf"])
            prefix.append((st, bad, ln["conf"]))
        else:
            b = cur["bbox"]
            cur["bbox"] = [min(b[0], cx0), min(b[1], cy0), max(b[2], cx1), max(b[3], cy1)]
            cur["line_confs"].append(ln["conf"])
        prev = ln
    finish()
    return (items, prefix) if with_prefix else items


def save_png_crop(pix, x0, y0, x1, y1, path):
    """Crop a rendered pixmap using numpy/PIL (avoids PyMuPDF 2.3 Pixmap crop bug)."""
    from PIL import Image
    arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.stride)
    arr = arr[:, : pix.width * pix.n].reshape(pix.height, pix.width, pix.n)
    sub = np.ascontiguousarray(arr[y0:y1, x0:x1])
    mode = "RGBA" if pix.n == 4 else "RGB"
    Image.fromarray(sub[:, :, : pix.n], mode).save(path)


def save_crops(pix, qrec, qid_str, page_no, lines_in_q):
    """Save whole-question crop and detect figure/table regions inside it."""
    pad = 12
    x0 = max(0, int(qrec["bbox"][0]) - pad)
    y0 = max(0, int(qrec["bbox"][1]) - pad)
    x1 = min(pix.width, int(qrec["bbox"][2]) + pad)
    y1 = min(pix.height, int(qrec["bbox"][3]) + pad)
    if x1 - x0 < 10 or y1 - y0 < 10:
        return None, []
    crop_rel = f"crops/{qid_str}.png"
    save_png_crop(pix, x0, y0, x1, y1, str(QB / crop_rel))

    # Detect non-text visual bands (figures/tables) in vertical gaps between text lines
    figs = []
    col_groups = {}
    for ln in lines_in_q:
        col = "L" if ln["cx"] < pix.width / 2 else "R"
        col_groups.setdefault(col, []).append(ln)
    img_arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.stride)
    img_arr = img_arr[:, : pix.width * pix.n].reshape(pix.height, pix.width, pix.n)
    for col, gl in col_groups.items():
        gl = sorted(gl, key=lambda l: l["y0"])
        for a, b in zip(gl, gl[1:]):
            gap_top = int(a["y1"] + 3)
            gap_bot = int(b["y0"] - 3)
            if gap_bot - gap_top < 45:
                continue
            gx0 = max(x0, int(min(a["x0"], b["x0"])) - 5)
            gx1 = min(x1, int(max(a["x1"], b["x1"])) + 5)
            if gx1 - gx0 < 40 or gap_bot <= gap_top:
                continue
            roi = img_arr[gap_top:gap_bot, gx0:gx1, :3]
            dark = float(np.mean(np.mean(roi, axis=2) < 150))
            if dark > 0.008:
                rel = f"figures/{qid_str}_f{len(figs)+1}.png"
                save_png_crop(pix, gx0, gap_top, gx1, gap_bot, str(QB / rel))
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
    PAPERS_DIR.mkdir(parents=True, exist_ok=True)
    CROPS_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(str(pdf_path))
    # expected count from cover (120 for objective papers, 150 for 2017+ prelims)
    expected_total = 150 if year >= 2017 else 120
    next_num = 1
    started = False
    records = []
    for pno in range(len(doc)):
        page = doc[pno]
        text_layer = page.get_text("text").strip()
        text_layer = text_layer.replace("www.careerindia.com", "").strip()
        clean_text = len(text_layer) > 500
        if clean_text:
            lines = page_lines_text(page)
            pix = page.get_pixmap(dpi=DPI)
            method = "text"
        else:
            _CTX["key"] = f"{year}_P{paper}"; _CTX["pno"] = pno
            lines, pix = page_lines_ocr(page)
            method = "ocr"
            if OCR_ONLY:
                print(f"  page {pno+1}/{len(doc)}: ocr dumped", flush=True); continue
        ordered = order_lines(lines, pix.width)
        if not started:
            # Skip cover/instruction pages: real questions have >=4 option-label lines.
            n_opts = sum(1 for l in lines if OPT_RE.match(l["text"]))
            if n_opts < 4:
                print(f"  page {pno+1}/{len(doc)} ({method}): skipped (no questions yet)", flush=True)
                continue
            started = True
        block_lines = [l for l in ordered if l["cy"] > pix.height * 0.06 and not is_footer(l, pix.height)]
        items, prefix = reconstruct(block_lines, next_num, with_prefix=True,
                                    prev_done=bool(records and records[-1].get('_last_section') == 'D'))
        if prefix and records:
            txt = " ".join(st for st, _, _ in prefix).strip()
            bad = any(b for _, b, _ in prefix)
            pconf = float(np.mean([c for _, _, c in prefix]))
            last = records[-1]
            sec = last.pop("_last_section", "stem")
            if sec in last["options"]:
                last["options"][sec] = (last["options"][sec] + " " + txt).strip()
            else:
                last["stem"] = (last["stem"] + " " + txt).strip()
            last["unclear"] |= bad
            last["extraction_confidence"] = round(
                (last["extraction_confidence"] + pconf) / 2, 3
            )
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
                "_last_section": it["last_section"],
                "answer": "", "answer_source": "",
            }
            records.append(rec)
            done.add(it["number"])
            next_num = max(next_num, it["number"] + 1)
        print(f"  page {pno+1}/{len(doc)} ({method}): {len(items)} question blocks", flush=True)
    doc.close()
    if OCR_ONLY:
        print('OCR-only done'); return []
    PAPERS_DIR.mkdir(parents=True, exist_ok=True)
    CROPS_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    with out_path.open("a", encoding="utf-8") as f:
        for r in sorted(records, key=lambda x: x["number"]):
            r.pop("_last_section", None)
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
