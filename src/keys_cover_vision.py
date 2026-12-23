"""Read booklet series letter (A/B/C/D) from cover crops using Gemini vision."""
import base64
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pymupdf
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
env = dict(l.strip().split("=", 1) for l in Path(".env").read_text(encoding="utf-8").splitlines()
           if "=" in l and not l.strip().startswith("#"))
KEY = env["GEMINI_API_KEY"]
MODEL = "gemini-2.5-flash"
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
OUT = Path("question_bank/answer_keys/cover_vision.json")
cache = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}

PROMPT = ("This is the top of a UPSC exam test booklet cover. Read the 'Test Booklet Series' box. "
          "Return ONLY JSON: {\"series\": \"A\"|\"B\"|\"C\"|\"D\"|null, \"tbc\": string|null, "
          "\"note\": short string}. The series letter may be printed or encircled; do not guess if unreadable.")


def call(fp, key):
    doc = pymupdf.open(fp)
    p = doc[0].get_pixmap(dpi=130)
    im = Image.frombytes("RGB", (p.width, p.height), p.samples)
    im = im.crop((0, 0, p.width, int(p.height * 0.32)))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    doc.close()
    data = base64.b64encode(buf.getvalue()).decode()
    body = {"contents": [{"parts": [{"inline_data": {"mime_type": "image/png", "data": data}},
                                   {"text": PROMPT}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0}}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(),
                                 headers={"x-goog-api-key": KEY, "Content-Type": "application/json"})
    for a in range(5):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                d = json.load(r)
            txt = d["candidates"][0]["content"]["parts"][0]["text"].strip()
            txt = re.sub(r"^```(?:json)?\s*|\s*```$", "", txt)
            return key, json.loads(txt)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 503):
                time.sleep(4 * (2 ** a))
                continue
            return key, {"error": f"HTTP {e.code}"}
        except Exception as e:
            time.sleep(2 + 2 * a)
    return key, {"error": "retries exhausted"}


def main():
    import glob
    tasks = []
    for fp in sorted(glob.glob("ESE_ME_Papers/*/*.pdf")):
        bn = os.path.basename(fp)
        yr = int(re.search(r"(\d{4})", bn).group(1))
        if yr < 2009:
            continue
        key = f"{yr}_P" + ("1" if "Paper1" in bn else "2")
        if key not in cache or cache[key].get("error") or not cache[key].get("series"):
            tasks.append((fp, key))
    print("Cover vision tasks", len(tasks), flush=True)
    with ThreadPoolExecutor(max_workers=2) as ex:
        futs = {ex.submit(call, fp, k): k for fp, k in tasks}
        for fut in as_completed(futs):
            k, res = fut.result()
            cache[k] = res
            OUT.write_text(json.dumps(cache, indent=2, ensure_ascii=False), encoding="utf-8")
            print(k, res, flush=True)


if __name__ == "__main__":
    main()
