import re
import sys
import requests

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
urls = [
    "https://upsc.gov.in/examinations/previous-question-papers?field_exam_name_value=Engineering+Services+%28Preliminary%29+Examination%2C+2024",
    "https://upsc.gov.in/examinations/previous-question-papers?field_exam_name_value=Engineering+Services+%28Preliminary%29+Examination%2C+2025",
    "https://upsc.gov.in/examination/engineering-services-preliminary-examination-2024",
    "https://upsc.gov.in/examination/engineering-services-preliminary-examination-2025",
]
for u in urls:
    try:
        r = requests.get(u, timeout=60, headers={"User-Agent": "Mozilla/5.0"})
        print("==", r.status_code, len(r.text), u)
        for m in re.finditer(r'href="([^"]*(?:Ans|Key|answer)[^"]*\.pdf)"', r.text, re.I):
            print("  ", m.group(1))
        # also look for mech key mentions
        for m in re.finditer(r"([^\n<]{0,120}(?:Mechanical|ME)[^\n<]{0,120}(?:Answer Key|AnsKey)[^\n<]{0,120})", r.text, re.I):
            print("  TEXT:", m.group(1).strip()[:180])
    except Exception as e:
        print("ERR", u, e)

# 2016 paper II key
u = "https://upsc.gov.in/examinations/previous-question-papers?field_exam_name_value=Engineering+Services+%28Preliminary%29+Examination%2C+2016"
r = requests.get(u, timeout=60, headers={"User-Agent": "Mozilla/5.0"})
print("== 2016", r.status_code)
for m in re.finditer(r'href="([^"]*\.pdf)"', r.text, re.I):
    href = m.group(1)
    if "mech" in href.lower() or "ans" in href.lower():
        print("  ", href)
