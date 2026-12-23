"""Deterministic crop-vs-record number check (no API).

For each question crop, OCR the top portion and extract leading question number(s).
Records result in audit.jsonl as crop_number_ok: true|false|unknown and adds
CROP_NUMBER_MISMATCH / CROP_TALL_PAGE issues. Writes question_bank/audit/crop_mismatch.csv.
Does NOT modify question text or re-crop.
"""
import csv
import json
import os
import re
import sys
from pathlib import Path

os.environ["OMP_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np
from PIL import Image
from rapidocr_onnxruntime import RapidOCR

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
QB = Path("question_bank")
AUDIT = QB / "audit"
PAPERS = QB / "papers"
OCR = RapidOCR(det_intra_op_num_threads=1, cls_intra_op_num_threads=1, rec_intra_op_num_threads=1,
               det_inter_op_num_threads=1, cls_inter_op_num_threads=1, rec_inter_op_num_threads=1)
NUM_RE = re.compile(r"(?<!\d)(\d{1,3})[\.\)\:]?(?!\d)")


def load_records():
    recs = []
    for fp in sorted(PAPERS.glob("*_P*.jsonl")):
        for line in fp.read_text(encoding="utf-8").splitlines():
            if line.strip():
                recs.append(json.loads(line))
    return recs


def ocr_top_numbers(crop_path):
    p = QB / crop_path
    if not p.exists():
        return {"status": "unknown", "reason": "missing_crop", "nums": [], "size": None}
    im = Image.open(p).convert("RGB")
    w, h = im.size
    # OCR top strip (enough to catch leading number) and also a bit wider context
    top_h = min(h, max(220, int(h * 0.35)))
    strip = im.crop((0, 0, w, top_h))
    # downscale for speed
    if strip.width > 1000:
        strip.thumbnail((1000, 2200))
    arr = np.ascontiguousarray(np.array(strip))
    res, _ = OCR(arr)
    nums = []
    lines = []
    for box, txt, conf in (res or []):
        t = (txt or "").strip()
        if not t or conf < 0.35:
            continue
        xs = [q[0] for q in box]; ys = [q[1] for q in box]
        lines.append((min(ys), min(xs), t, float(conf)))
    lines.sort()
    # leading number candidates: numbers appearing near left side in top lines
    for y, x, t, c in lines[:12]:
        m = re.match(r"^\s*\(?(\d{1,3})[\.\)\s]", t)
        if m:
            nums.append(int(m.group(1)))
        else:
            # sometimes "1." merged oddly; also look for standalone small number token
            m2 = re.match(r"^\s*(\d{1,3})\s*$", t)
            if m2 and x < 120:
                nums.append(int(m2.group(1)))
    # also collect any numbers seen in very first line text
    first_nums = []
    if lines:
        for y, x, t, c in lines[:3]:
            for mm in NUM_RE.finditer(t[:12]):
                first_nums.append(int(mm.group(1)))
    all_nums = list(dict.fromkeys(nums + first_nums))
    return {"status": "ok", "nums": all_nums[:8], "size": [w, h], "lines": [t for _, _, t, _ in lines[:6]]}


def main():
    recs = load_records()
    # resume support: if audit.jsonl already has crop_number_ok for all, still recompute? no, compute fresh.
    aud_path = AUDIT / "audit.jsonl"
    existing = {}
    if aud_path.exists():
        for line in aud_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                d = json.loads(line)
                existing[d["id"]] = d

    mismatches = []
    checked = 0
    for r in recs:
        rid = r["id"]
        a = existing.get(rid, {"id": rid, "issues": [], "severity": "none", "fixed": False, "notes": ""})
        crop = r.get("crop_path")
        info = ocr_top_numbers(crop) if crop else {"status": "unknown", "reason": "no_crop_path", "nums": [], "size": None}
        expected = int(r["number"])
        nums = info.get("nums", [])
        size = info.get("size")
        tall = bool(size and size[1] > 900)
        a["crop_tall"] = tall
        a["crop_size"] = size
        a["crop_ocr_top_nums"] = nums

        if info["status"] != "ok":
            a["crop_number_ok"] = "unknown"
            a["crop_number_reason"] = info.get("reason", "ocr_failed")
        elif expected in nums:
            # if expected appears but another different leading number appears first prominently, be cautious
            first = nums[0] if nums else None
            if first is not None and first != expected and expected in nums[1:]:
                a["crop_number_ok"] = "unknown"
                a["crop_number_reason"] = f"leading={first}, expected={expected} also_present"
            else:
                a["crop_number_ok"] = True
                a["crop_number_reason"] = f"matched expected {expected}"
        elif nums:
            a["crop_number_ok"] = False
            a["crop_number_reason"] = f"expected {expected}, saw {nums[:4]}"
        else:
            a["crop_number_ok"] = "unknown"
            a["crop_number_reason"] = "no_leading_number_detected"

        # add issue flags (non-destructive)
        issues = list(a.get("issues", []))
        if a["crop_number_ok"] is False and "CROP_NUMBER_MISMATCH" not in issues:
            issues.append("CROP_NUMBER_MISMATCH")
        if tall and "CROP_TALL_PAGE" not in issues:
            issues.append("CROP_TALL_PAGE")
        a["issues"] = issues
        # bump severity conservatively
        sev_rank = {"none": 0, "minor": 1, "major": 2, "blocker": 3}
        sev = sev_rank.get(a.get("severity", "none"), 0)
        if a["crop_number_ok"] is False:
            sev = max(sev, 3)
        elif tall:
            sev = max(sev, 2)
        a["severity"] = ["none", "minor", "major", "blocker"][sev]
        existing[rid] = a

        if a["crop_number_ok"] is False or tall:
            mismatches.append({
                "paper": f"{r['year']}_P{r['paper']}",
                "year": r["year"],
                "paper_no": r["paper"],
                "number": r["number"],
                "id": rid,
                "crop_path": crop or "",
                "crop_number_ok": a["crop_number_ok"],
                "reason": a["crop_number_reason"],
                "crop_height": size[1] if size else "",
                "crop_width": size[0] if size else "",
                "top_ocr_lines": " | ".join(info.get("lines", [])[:3]),
            })
        checked += 1
        if checked % 200 == 0:
            print(f"checked {checked}/{len(recs)} mismatches={len(mismatches)}", flush=True)

    # write audit.jsonl (preserve all existing fields, update/add crop fields)
    # ensure records in original audit order where possible
    ordered = []
    seen = set()
    if aud_path.exists():
        for line in aud_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                d = json.loads(line)
                if d["id"] in existing:
                    ordered.append(existing[d["id"]])
                    seen.add(d["id"])
    for r in recs:
        if r["id"] not in seen:
            ordered.append(existing[r["id"]])
    with aud_path.open("w", encoding="utf-8") as f:
        for a in ordered:
            f.write(json.dumps(a, ensure_ascii=False) + "\n")

    out = AUDIT / "crop_mismatch.csv"
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["paper", "year", "paper_no", "number", "id", "crop_path",
                                          "crop_number_ok", "reason", "crop_height", "crop_width", "top_ocr_lines"])
        w.writeheader()
        for row in mismatches:
            w.writerow(row)

    # summary counts
    total = len(recs)
    ok = sum(1 for a in existing.values() if a.get("crop_number_ok") is True)
    bad = sum(1 for a in existing.values() if a.get("crop_number_ok") is False)
    unk = sum(1 for a in existing.values() if a.get("crop_number_ok") == "unknown")
    tall = sum(1 for a in existing.values() if a.get("crop_tall"))
    print(f"DONE total={total} ok={ok} mismatch={bad} unknown={unk} tall>900={tall} csv={out}", flush=True)


if __name__ == "__main__":
    main()
