"""Local RapidOCR crop verification for all audit tasks (no API quota).

Reads each question crop image with RapidOCR and reconstructs number, stem and
A/B/C/D options using reading-order line grouping. Appends JSON lines to
question_bank/audit/ocr_verify_cache.jsonl (resumable).
"""
import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

os.environ["OMP_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np
from PIL import Image
from rapidocr_onnxruntime import RapidOCR

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
QB = Path("question_bank")
AUDIT = QB / "audit"
CACHE = AUDIT / "ocr_verify_cache.jsonl"
OCR = RapidOCR(det_intra_op_num_threads=1, cls_intra_op_num_threads=1, rec_intra_op_num_threads=1,
               det_inter_op_num_threads=1, cls_inter_op_num_threads=1, rec_inter_op_num_threads=1)
NUM = re.compile(r"^\s*\(?(\d{1,3})[\)\.\)]?(?:\s|$)")
OPT1 = re.compile(r"^\s*\(?([A-Da-d])[\)\]\.]\s+(.*)$")
OPT2 = re.compile(r"^\s*\(?([A-Da-d])[\)\]\.]([0-9A-Z\(\[\/].*)$")


def opt_match(line):
    for rx in (OPT1, OPT2):
        m = rx.match(line)
        if m:
            return m
    return None


def load_tasks():
    triage = json.loads((AUDIT / "triage.json").read_text(encoding="utf-8"))
    by_id = {a["id"]: a for a in triage["records"]}
    import random
    rng = random.Random(42)
    by_paper = {}
    for rid in by_id:
        by_paper.setdefault(rid.rsplit("-Q", 1)[0], []).append(rid)
    sampled = set()
    for pk, ids in sorted(by_paper.items()):
        unflagged = [i for i in ids if not by_id[i]["issues"]]
        sampled.update(rng.sample(unflagged, min(max(1, round(0.10 * len(unflagged))), len(unflagged))))
    gemini = set()
    if (AUDIT / "vision_cache.jsonl").exists():
        for line in (AUDIT / "vision_cache.jsonl").read_text(encoding="utf-8").splitlines():
            if line.strip():
                d = json.loads(line)
                if not d.get("error"):
                    gemini.add(d["id"])
    return [rid for rid, a in by_id.items() if (a["issues"] or rid in sampled) and rid not in gemini], len(gemini)


def done_ids(out_path):
    s = set()
    p = Path(out_path)
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                try:
                    s.add(json.loads(line)["id"])
                except Exception:
                    pass
    return s


def verify(rid, rec):
    cp = rec.get("crop_path")
    if not cp or not (QB / cp).exists():
        return {"id": rid, "error": "NO_CROP"}
    im = Image.open(QB / cp).convert("RGB")
    # Downscale if huge to keep OCR fast but legible
    if im.width > 1000:
        im.thumbnail((1000, 2200))
    arr = np.ascontiguousarray(np.array(im))
    res, _ = OCR(arr)
    boxes = []
    for box, txt, conf in (res or []):
        t = (txt or "").strip()
        if not t or conf < 0.40:
            continue
        xs = [q[0] for q in box]; ys = [q[1] for q in box]
        boxes.append({"x0": min(xs), "x1": max(xs), "y0": min(ys), "y1": max(ys), "t": t, "c": float(conf)})
    if not boxes:
        return {"id": rid, "error": "NO_OCR"}
    # Sort into lines by y center, tolerance = 0.6 * median box height
    medh = float(np.median([b["y1"] - b["y0"] for b in boxes]))
    tol = max(8.0, 0.6 * medh)
    lines = []
    for b in sorted(boxes, key=lambda b: (b["y0"] + b["y1"]) / 2):
        yc = (b["y0"] + b["y1"]) / 2
        if lines and abs(yc - lines[-1][0]) <= tol:
            lines[-1][1].append(b)
            lines[-1][0] = sum((q["y0"] + q["y1"]) / 2 for q in lines[-1][1]) / len(lines[-1][1])
        else:
            lines.append([yc, [b]])
    out_lines = []
    for _, lb in lines:
        lb.sort(key=lambda b: b["x0"])
        merged, cur = [], None
        for b in lb:
            if cur and (b["x0"] - cur["x1"]) < 0.6 * medh:
                cur["t"] += b["t"]
                cur["x1"] = max(cur["x1"], b["x1"])
                cur["c"] = min(cur["c"], b["c"])
            else:
                cur = dict(b)
                merged.append(cur)
        out_lines.append(" ".join(b["t"] for b in merged))
    text = "\n".join(out_lines)
    # Extract number from first line (leading integer) and any other leading numbers
    m = NUM.match(out_lines[0].strip()) if out_lines else None
    num = int(m.group(1)) if m else None
    if num is None and out_lines:
        m2 = re.match(r"^\s*Q\.?\s*(\d{1,3})", out_lines[0], re.I)
        if m2:
            num = int(m2.group(1))
    other_nums = []
    for line in out_lines:
        mm = re.match(r"^\s*\(?(\d{1,3})[\)\.\)](?:\s|$)", line)
        if mm and int(mm.group(1)) != num:
            other_nums.append(int(mm.group(1)))
    # Extract options A-D from lines beginning with option labels
    opts = {}
    stem_lines = []
    for line in out_lines:
        mm = opt_match(line.strip())
        if mm and mm.group(1).upper() not in opts:
            opts[mm.group(1).upper()] = mm.group(2).strip()
        elif not opts:
            stem_lines.append(line)
    stem = " ".join(stem_lines).strip()
    if num is not None:
        stem = re.sub(r"^\s*\(?\d{1,3}\)?[\.\)\s]*", "", stem).strip()
    return {"id": rid, "number": num, "stem": stem, "options": opts,
            "other_numbers": sorted(set(other_nums)),
            "ocr_lines": out_lines[:40], "conf": round(float(np.mean([b["c"] for b in boxes])), 3)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--offset", type=int, default=0)
    ap.add_argument("--shard", type=str, default="", help="i/N static shard assignment")
    ap.add_argument("--out", type=str, default=str(CACHE))
    args = ap.parse_args()
    recs = {}
    for fp in sorted((QB / "papers").glob("*_P*.jsonl")):
        for line in fp.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                recs[r["id"]] = r
    tasks, gem_n = load_tasks()
    done = done_ids(args.out)
    todo = [t for t in tasks if t not in done]
    if args.shard:
        i, n = map(int, args.shard.split("/"))
        todo = [t for j, t in enumerate(tasks) if j % n == i and t not in done]
    if args.offset:
        todo = todo[args.offset:]
    if args.limit:
        todo = todo[:args.limit]
    print(f"OCR verify: gemini_cached={gem_n}, total_needed={len(tasks)}, done={len(done)}, todo={len(todo)}", flush=True)
    t0 = time.time()
    with Path(args.out).open("a", encoding="utf-8") as out:
        for i, rid in enumerate(todo, 1):
            res = verify(rid, recs[rid])
            out.write(json.dumps(res, ensure_ascii=False) + "\n")
            out.flush()
            if i % 50 == 0 or i == len(todo):
                el = time.time() - t0
                print(f"  {i}/{len(todo)} in {el:.0f}s ({i/max(el,1):.2f}/s)", flush=True)


if __name__ == "__main__":
    main()
