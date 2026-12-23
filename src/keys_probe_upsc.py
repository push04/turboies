"""Probe UPSC answer-key page for ESE PDF links."""
import re
import sys
import requests

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
url = "https://www.upsc.gov.in/exam-documents/answer-key/"
r = requests.get(url, timeout=30)
t = r.text
print("status", r.status_code, "len", len(t))
links = re.findall(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', t, re.I)
print("pdf links", len(links))
for l in links[:60]:
    print("  ", l)
plain = re.sub(r"<[^>]+>", " ", t)
plain = re.sub(r"\s+", " ", plain)
for m in re.finditer(r"Engineering Services", plain, re.I):
    print("CTX:", plain[max(0, m.start() - 100):m.start() + 300])
