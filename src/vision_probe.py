"""Probe single Gemini call with downscaled JPEG crop and print latency/quota."""
import base64
import io
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
env = dict(l.strip().split("=", 1) for l in Path(".env").read_text(encoding="utf-8").splitlines()
           if "=" in l and not l.strip().startswith("#"))
r = json.loads(open("question_bank/papers/2023_P2.jsonl", encoding="utf-8").readline())
im = Image.open("question_bank/" + r["crop_path"]).convert("RGB")
im.thumbnail((900, 900))
b = io.BytesIO()
im.save(b, format="JPEG", quality=85)
d = base64.b64encode(b.getvalue()).decode()
prompt = 'Return ONLY JSON: {"number": int or null, "stem": string}. Read the printed question number and stem exactly.'
body = {"contents": [{"parts": [{"inline_data": {"mime_type": "image/jpeg", "data": d}},
                                {"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0, "maxOutputTokens": 2048}}
req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent",
                             data=json.dumps(body).encode(),
                             headers={"x-goog-api-key": env["GEMINI_API_KEY"], "Content-Type": "application/json"})
t = time.time()
try:
    with urllib.request.urlopen(req, timeout=60) as resp:
        res = json.load(resp)
    print("OK", round(time.time() - t, 2), "s", len(d) // 1024, "KB b64", str(res)[:400])
except urllib.error.HTTPError as e:
    print("ERR", e.code, round(time.time() - t, 2), e.read()[:600].decode("utf-8", "replace"))
