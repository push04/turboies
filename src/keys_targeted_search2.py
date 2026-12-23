import re, sys, requests
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
r = requests.get("https://upsc.gov.in/examinations/previous-question-papers?field_exam_name_value=Engineering+Services+%28Preliminary%29+Examination%2C+2024", timeout=60, headers={"User-Agent":"Mozilla/5.0"})
links = re.findall(r'href="([^"]+\.pdf)"[^>]*>([^<]*)', r.text, re.I)
for h,t in links:
    blob=(h+" "+t).lower()
    if any(x in blob for x in ["mech","answer","key","ans"]):
        print(t.strip()[:80], "|", h[:180])
# also try 2025
r = requests.get("https://upsc.gov.in/examinations/previous-question-papers?field_exam_name_value=Engineering+Services+%28Preliminary%29+Examination%2C+2025", timeout=60, headers={"User-Agent":"Mozilla/5.0"})
links = re.findall(r'href="([^"]+\.pdf)"[^>]*>([^<]*)', r.text, re.I)
print("==2025==")
for h,t in links:
    blob=(h+" "+t).lower()
    if any(x in blob for x in ["mech","answer","key","ans"]):
        print(t.strip()[:80], "|", h[:180])
# 2016
r = requests.get("https://upsc.gov.in/examinations/previous-question-papers?field_exam_name_value=Engineering+Services+%28Preliminary%29+Examination%2C+2016", timeout=60, headers={"User-Agent":"Mozilla/5.0"})
links = re.findall(r'href="([^"]+\.pdf)"[^>]*>([^<]*)', r.text, re.I)
print("==2016==")
for h,t in links:
    blob=(h+" "+t).lower()
    if any(x in blob for x in ["mech","answer","key","ans"]):
        print(t.strip()[:80], "|", h[:180])
