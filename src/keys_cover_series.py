"""Inspect cover_ocr.json for booklet series codes of all 44 papers."""
import json
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
d = json.load(open("question_bank/cover_ocr.json", encoding="utf-8"))
for r in d:
    c = r.get("cover_ocr") or ""
    m = re.findall(r"(?:series|t\.?b\.?c\.?|code|booklet)[^\n|]{0,60}", c, re.I)
    print(r["relative"], "|", " ; ".join(x.strip() for x in m[:4])[:140])
