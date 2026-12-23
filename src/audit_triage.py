"""Deterministic first pass of the question-bank audit.

Reads all paper jsonl files and crop images, emits question_bank/audit/audit.jsonl
and a machine-readable triage.json for the vision step. Never modifies papers.
"""
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
QB = Path("question_bank")
PAPERS = QB / "papers"
AUDIT = QB / "audit"
AUDIT.mkdir(parents=True, exist_ok=True)

BAD_PHRASES = re.compile(
    r"(immediately after the commencement|test booklet|\bP\.?T\.?O\.?\b|www\.|"
    r"space for rough work|do not open this test booklet|booklet series|serial no|"
    r"maximum marks\s*:|time allowed\s*:|instructions to candidates|instruction to candidates|"
    r"please note that|blacken|darken|"
    r"page\s*\d+\s*of\s*\d+)", re.I
)
DIRECTIONS = re.compile(r"(direction[s]? for the following|for the following (two|three|four|next) items|questions? \d+ and \d+ relate)", re.I)
FIG_WORDS = re.compile(r"\b(figure|fig\.|diagram|shown|graph|circuit|sketch|given below|depicted|illustrat\w+| plotted)\b", re.I)
SYMBOL_RUN = re.compile(r"[^\w\s]{5,}")
BAD_MATH = re.compile(r"(m\ufffd|n/m\ufffd|s\ufffd|\d-\d\s*(?:mm|cm|m|kg|n|s|k|%)|"
                      r"\b0-\d\b|\|\s*[A-Za-z0-9]|\\text\{|\ufffd)", re.I)
DUP_SPACES = re.compile(r"\s{3,}")


def crop_stats(path):
    if not path:
        return {"missing": True}
    p = QB / path
    if not p.exists():
        return {"missing": True}
    try:
        with Image.open(p) as im:
            im.load()
            w, h = im.size
            if w < 10 or h < 10:
                return {"exists": True, "tiny": True, "w": w, "h": h}
            g = np.asarray(im.convert("L"), dtype=np.float32)
            blank = float(g.std()) < 3.0 or float(np.mean(g < 200)) < 0.002
            border = np.concatenate([g[:4, :].ravel(), g[-4:, :].ravel(),
                                     g[:, :4].ravel(), g[:, -4:].ravel()])
            # Dark ink concentrated on the crop border (relative to the whole crop)
            # suggests a cut-off crop; tall two-column crops normally have edge ink.
            all_dark = float(np.mean(g < 130))
            cutoff = float(np.mean(border < 130)) > max(0.08, 2.5 * all_dark)
            area = w * h
            tiny = area < 8000 or w < 120 or h < 60
            oversized = area > 6_000_000 or w > 4000 or h > 4000
            aspect = w / max(1, h)
            weird_aspect = aspect < 0.18 or aspect > 7.0
            return {"exists": True, "w": w, "h": h, "blank": blank,
                    "cutoff": cutoff, "tiny": tiny, "oversized": oversized,
                    "weird_aspect": weird_aspect}
    except Exception as e:
        return {"exists": True, "error": type(e).__name__ + ": " + str(e)[:60]}


def add(issues, code, severity_map, sev):
    if code not in issues:
        issues.append(code)
    severity_map[code] = max(severity_map.get(code, 0), sev)


SEV = {
    "NO_CROP": 3, "CROP_BLANK": 3, "NOT_A_QUESTION": 3, "MERGED_QUESTIONS": 3,
    "OPTIONS_LT4": 2, "OPTIONS_GT4": 2, "OPTION_EMPTY": 2, "OPTIONS_MERGED": 2,
    "TEXT_IMAGE_MISMATCH": 2, "CROP_CUTOFF": 2, "STEM_GIBBERISH": 2,
    "DIRECTIONS_MISPLACED": 2, "BAD_MATH": 1, "NO_FIGURE": 1,
    "STEM_TOO_SHORT": 1, "STEM_TOO_LONG": 1, "DUPLICATE": 3,
    "CROP_TINY": 2, "CROP_OVERSIZED": 1, "CROP_WEIRD_ASPECT": 1,
    "OPTION_DUPLICATE": 1, "OPTION_LABEL_ONLY": 2, "SUSPECT_OCR": 1,
}
SEV_NAME = {3: "blocker", 2: "major", 1: "minor"}


def main():
    all_recs = []
    paper_stats = {}
    for fp in sorted(PAPERS.glob("*_P*.jsonl")):
        m = re.match(r"(\d{4})_P(\d)\.jsonl", fp.name)
        year, paper = int(m.group(1)), int(m.group(2))
        expected = 150 if year >= 2017 else 120
        recs = [json.loads(l) for l in fp.read_text(encoding="utf-8").splitlines() if l.strip()]
        nums = [r.get("number") for r in recs]
        counts = Counter(nums)
        present = set(nums)
        missing = [n for n in range(1, expected + 1) if n not in present]
        bad_num = [n for n in nums if not isinstance(n, int) or n < 1 or n > expected]
        paper_stats[f"{year}_P{paper}"] = {
            "year": year, "paper": paper, "expected": expected, "found": len(recs),
            "missing": missing, "duplicates": sorted(n for n, c in counts.items() if c > 1),
            "bad_numbers": bad_num,
        }
        for r in recs:
            issues, smap = [], {}
            stem = r.get("stem") or ""
            opts = r.get("options") or {}

            # Structure
            if r.get("number") in paper_stats[f"{year}_P{paper}"]["duplicates"]:
                add(issues, "DUPLICATE", smap, 3)
            if r.get("number") not in range(1, expected + 1):
                add(issues, "MISSING_NUMBER", smap, 3)

            # Options
            keys = sorted(opts.keys())
            vals = [str(opts.get(k, "")).strip() for k in "ABCD"]
            if len(keys) > 4 or any(k not in "ABCD" for k in keys):
                add(issues, "OPTIONS_GT4", smap, 2)
            if len(keys) < 4:
                add(issues, "OPTIONS_LT4", smap, 2)
            if any(not v for v in vals):
                add(issues, "OPTION_EMPTY", smap, 2)
            norm_vals = [re.sub(r"[^a-z0-9]", "", v.lower()) for v in vals if v]
            if len(set(norm_vals)) < len(norm_vals):
                add(issues, "OPTION_DUPLICATE", smap, 1)
            for k, v in opts.items():
                vs = str(v).strip()
                if re.fullmatch(r"[\(\[]?[A-Da-d][\)\]\.]?", vs):
                    add(issues, "OPTION_LABEL_ONLY", smap, 2)
            nonempty = [len(v) for v in vals if v]
            is_match = bool(re.match(r"^\s*match\s+(?:the\s+)?(?:list|following|column|pair)", stem, re.I))
            if len(nonempty) >= 2 and not is_match:
                med = statistics.median(nonempty)
                if max(nonempty) > max(110, 3.5 * med) and max(nonempty) - med > 80 and \
                   re.search(r"\(\s*[a-d]\s*\)|\b\d{1,3}\.\s+[A-Z]", max(vals, key=len)):
                    add(issues, "OPTIONS_MERGED", smap, 2)

            # Crop
            cs = crop_stats(r.get("crop_path"))
            if cs.get("missing"):
                add(issues, "NO_CROP", smap, 3)
            else:
                if cs.get("error"):
                    add(issues, "CROP_BLANK", smap, 3)
                if cs.get("blank"):
                    add(issues, "CROP_BLANK", smap, 3)
                if cs.get("cutoff"):
                    add(issues, "CROP_CUTOFF", smap, 2)
                if cs.get("tiny"):
                    add(issues, "CROP_TINY", smap, 2)
                if cs.get("oversized"):
                    add(issues, "CROP_OVERSIZED", smap, 1)
                if cs.get("weird_aspect"):
                    add(issues, "CROP_WEIRD_ASPECT", smap, 1)

            # Figure
            figs = r.get("figure_paths") or ([r["figure_path"]] if r.get("figure_path") else [])
            if FIG_WORDS.search(stem) and not figs and not re.search(r"\b(shown above|as shown|above figure|the figure|following figure)\b", stem, re.I):
                pass
            if re.search(r"\b(figure|fig\.|diagram|sketch|circuit|graph)\s*(shown|given|below|above)?\b", stem, re.I) and not figs:
                add(issues, "NO_FIGURE", smap, 1)

            # Gibberish / structure of stem
            if "\ufffd" in stem or SYMBOL_RUN.search(stem):
                add(issues, "STEM_GIBBERISH", smap, 2)
            if BAD_PHRASES.search(stem):
                add(issues, "NOT_A_QUESTION", smap, 3)
            if DIRECTIONS.search(stem):
                add(issues, "DIRECTIONS_MISPLACED", smap, 2)
            if len(stem.strip()) < 15:
                add(issues, "STEM_TOO_SHORT", smap, 1)
            if len(stem.strip()) > 900:
                add(issues, "STEM_TOO_LONG", smap, 1)
            # A new numbered question appearing after a completed question in the stem
            if re.search(r"\?\s*(?:Q(?:uestion)?\.?\s*)?\d{1,3}\s*[\.\)]\s*[A-Z]", stem) or \
               all(re.search(r"\(\s*" + c + r"\s*\)", stem) for c in "abcd"):
                add(issues, "MERGED_QUESTIONS", smap, 3)
            words = re.findall(r"[A-Za-z]{3,}", stem)
            if len(words) >= 8:
                novowel = [w for w in words if not re.search(r"[aeiou]", w.lower())]
                if len(novowel) / len(words) > 0.35:
                    add(issues, "STEM_GIBBERISH", smap, 2)

            # Math
            if BAD_MATH.search(stem) or any(BAD_MATH.search(str(v)) for v in vals):
                add(issues, "BAD_MATH", smap, 1)
            if r.get("unclear") and not issues:
                add(issues, "SUSPECT_OCR", smap, 1)

            sev_num = max(smap.values()) if smap else 0
            rec_audit = {
                "id": r.get("id"), "issues": issues,
                "severity": SEV_NAME.get(sev_num, "none"),
                "fixed": False, "notes": "",
            }
            all_recs.append(rec_audit)

    # Write audit.jsonl (one line per question)
    with (AUDIT / "audit.jsonl").open("w", encoding="utf-8") as f:
        for a in all_recs:
            f.write(json.dumps(a, ensure_ascii=False) + "\n")
    (AUDIT / "triage.json").write_text(
        json.dumps({"papers": paper_stats, "records": all_recs}, ensure_ascii=False),
        encoding="utf-8",
    )
    tot = Counter(a["severity"] for a in all_recs)
    codes = Counter(c for a in all_recs for c in a["issues"])
    flagged = sum(1 for a in all_recs if a["issues"])
    print(f"Total {len(all_recs)} records; flagged {flagged}; severity {dict(tot)}")
    print("Issue counts:", dict(codes.most_common()))
    print("Missing numbers total:", sum(len(v["missing"]) for v in paper_stats.values()))
    for k, v in paper_stats.items():
        if v["missing"] or v["duplicates"]:
            print(f"  {k}: missing={len(v['missing'])} {v['missing'][:12]} dup={v['duplicates']}")


if __name__ == "__main__":
    main()
