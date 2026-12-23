"""Extract the embedded answer-keys JSON from the UPSC answer-key page."""
import html
import json
import re
import sys
import requests

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
t = requests.get("https://www.upsc.gov.in/exam-documents/answer-key/", timeout=30).text
# Find the JSON object starting with {"title":"Answer Keys"
start = t.find('{\\"title\\":\\"Answer Keys')  # escaped form?
if start < 0:
    start = t.find('{"title":"Answer Keys"')
seg = t[start:]
# Decode escaped quotes if needed
if "\\\"title\\\"" in seg[:60]:
    seg = seg.replace('\\"', '"')
obj, _ = json.JSONDecoder().raw_decode(seg)
Path_out = "question_bank/answer_keys/upsc_answer_key_index.json"
import pathlib
pathlib.Path(Path_out).parent.mkdir(parents=True, exist_ok=True)
pathlib.Path(Path_out).write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
print("groups", len(obj.get("groups", [])))
for g in obj.get("groups", []):
    nm = g.get("examName", "")
    if "Engineering Services" in nm or "ESE" in nm:
        print("==", nm, g.get("year"))
        for d in g.get("documents", []):
            print("  ", d.get("title"), "->", d.get("url"))
