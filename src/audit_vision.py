"""Bulk Gemini vision verification of question crops with disk cache.

Usage: python -I src/audit_vision.py [--limit N] [--workers W] [--sample-only]
Cache: question_bank/audit/vision_cache.jsonl (append-only, resumable).
"""
import argparse
import base64
import json
import random
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
QB = Path("question_bank")
AUDIT = QB / "audit"
CACHE = AUDIT / "vision_cache.jsonl"
MODEL = "gemini-2.5-flash"
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"

env = dict(l.strip().split("=", 1) for l in Path(".env").read_text(encoding="utf-8").splitlines()
           if "=" in l and not l.strip().startswith("#"))
KEY = env["GEMINI_API_KEY"]

PROMPT = (
    "Read the printed exam question in this image exactly as it appears. "
    "Do NOT solve, correct, or infer anything not printed. "
    "Return ONLY JSON with keys: "
    "number (integer or null), stem (string, full question text including any 'Code :' tables and directions, "
    "without the leading question number), options (object with keys A,B,C,D holding the four printed answer "
    "choices; use empty string if an option is not visible in this crop), "
    "crop_ok (boolean: false if the image is cut off, blank, or contains a different question number), "
    "notes (short string about cut-off text, extra/other questions, or booklet instructions)."
)


def load_records():
    recs = {}
    for fp in sorted((QB / "papers").glob("*_P*.jsonl")):
        for line in fp.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                recs[r["id"]] = r
    return recs


def load_cache():
    cache = {}
    if CACHE.exists():
        for line in CACHE.read_text(encoding="utf-8").splitlines():
            if line.strip():
                try:
                    d = json.loads(line)
                    if not d.get("error"):
                        cache[d["id"]] = d
                except Exception:
                    pass
    return cache


def build_tasks(recs, cache):
    triage = json.loads((AUDIT / "triage.json").read_text(encoding="utf-8"))
    by_id = {a["id"]: a for a in triage["records"]}
    rng = random.Random(42)
    by_paper = {}
    for rid, a in by_id.items():
        by_paper.setdefault(rid.rsplit("-Q", 1)[0], []).append(rid)
    tasks = []
    sampled = []
    for pk, ids in sorted(by_paper.items()):
        unflagged = [i for i in ids if not by_id[i]["issues"]]
        k = max(1, round(0.10 * len(unflagged)))
        sampled.extend(rng.sample(unflagged, min(k, len(unflagged))))
    for rid, a in by_id.items():
        if rid in cache:
            continue
        if a["issues"] or rid in sampled:
            tasks.append((rid, bool(a["issues"]), rid in sampled))
    return tasks, len(sampled)


def call_vision(rid, rec):
    cp = rec.get("crop_path")
    if not cp or not (QB / cp).exists():
        return {"id": rid, "error": "NO_CROP"}
    data = base64.b64encode((QB / cp).read_bytes()).decode()
    body = {
        "contents": [{"parts": [{"inline_data": {"mime_type": "image/png", "data": data}},
                                 {"text": PROMPT}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0,
                             "maxOutputTokens": 4096},
    }
    req = urllib.request.Request(URL, data=json.dumps(body).encode(),
                                 headers={"x-goog-api-key": KEY, "Content-Type": "application/json"})
    last = ""
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                d = json.load(r)
            txt = d["candidates"][0]["content"]["parts"][0].get("text", "").strip()
            txt = re.sub(r"^```(?:json)?\s*|\s*```$", "", txt)
            obj = json.loads(txt)
            return {"id": rid, "number": obj.get("number"), "stem": obj.get("stem", ""),
                    "options": obj.get("options", {}), "crop_ok": obj.get("crop_ok", True),
                    "notes": obj.get("notes", "")}
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code in (429, 500, 503):
                time.sleep(min(45, 4 * (2 ** attempt) + random.random() * 3))
                continue
            return {"id": rid, "error": last + " " + e.read()[:120].decode("utf-8", "replace")}
        except Exception as e:
            last = type(e).__name__ + ": " + str(e)[:80]
            time.sleep(1 + attempt * 2)
    return {"id": rid, "error": last}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    recs = load_records()
    cache = load_cache()
    tasks, sample_n = build_tasks(recs, cache)
    if args.limit:
        tasks = tasks[:args.limit]
    print(f"Tasks {len(tasks)} (cached {len(cache)}, unflagged sample {sample_n}), workers={args.workers}", flush=True)
    lock = threading.Lock()
    done = 0
    t0 = time.time()
    with CACHE.open("a", encoding="utf-8") as out, ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(call_vision, rid, recs[rid]): rid for rid, _, _ in tasks}
        for fut in as_completed(futs):
            res = fut.result()
            with lock:
                out.write(json.dumps(res, ensure_ascii=False) + "\n")
                out.flush()
                done += 1
                if done % 50 == 0 or done == len(tasks):
                    el = time.time() - t0
                    print(f"  {done}/{len(tasks)} in {el:.0f}s ({done/max(el,1):.2f}/s)", flush=True)


if __name__ == "__main__":
    main()
