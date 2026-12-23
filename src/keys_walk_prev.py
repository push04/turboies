"""Walk the UPSC previous-exam-details nested JSON for ESE answer-key URLs."""
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
t = Path("question_bank/answer_keys/upsc_prev_page.html").read_text(encoding="utf-8")
# find the large JSON blob near "Engineering Services (Preliminary) Examination, 2026"
idx = t.find('"label":"Engineering Services (Preliminary) Examination, 2026"')
print("label idx", idx)
start = t.rfind('[{"id":', 0, idx)
if start < 0:
    start = t.find('{"id":"')
seg = t[start:]
obj, end = json.JSONDecoder().raw_decode(seg)
print("parsed", type(obj), len(obj), "used", end)

def walk(node, path=""):
    if isinstance(node, dict):
        lab = str(node.get("label") or node.get("title") or node.get("examName") or "")
        p2 = path + "/" + lab
        if "Engineering Services" in lab and "Preliminary" in lab:
            hits = re.findall(r'https?://[^"\\\s]+\.pdf', json.dumps(node))
            print("ESE NODE", p2[:120], "pdfs", len(hits))
            for h in sorted(set(hits)):
                if re.search(r"(ans|key)", h, re.I):
                    print("   KEY", h)
        for k, v in node.items():
            walk(v, p2)
    elif isinstance(node, list):
        for x in node:
            walk(x, path)

walk(obj)
# also just dump all pdf URLs with ESE or AnsKey in filename
allu = sorted(set(re.findall(r'https?://[^"\\\s]+\.pdf', t)))
print("ALL PDFS", len(allu))
for u in allu:
    if re.search(r"(anse?key|answer.?key|ESE[-_]?P?-?\d{4})", u, re.I):
        print(" ", u)
