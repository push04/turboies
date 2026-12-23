"""Extract all ESE Prelims Answer Key document URLs from UPSC previous-exam-details."""
import json
import re
import sys
from pathlib import Path
import requests

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
t = requests.get("https://www.upsc.gov.in/previous-exam-details/", timeout=45).text.replace('\\"', '"')
Path("question_bank/answer_keys/upsc_prev_page.html").write_text(t, encoding="utf-8")
urls = sorted(set(re.findall(r'https://www\.upsc\.gov\.in/uploads/[^"\s\\]+\.pdf', t, re.I)))
print("all upload pdfs", len(urls))
key_urls = [u for u in urls if re.search(r"(answer|anskey|key)", u, re.I)]
print("answer-key-ish urls", len(key_urls))
for u in key_urls:
    print("  ", u)
# Show JSON snippets around ESE Preliminary labels
for m in re.finditer(r'"label":"Engineering Services \(Preliminary\) Examination, (\d{4})"', t):
    print("LABEL", m.group(1), t[m.start():m.start() + 900][:900])
