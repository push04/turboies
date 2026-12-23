"""Probe UPSC previous-exam-details page for ESE answer-key links."""
import json
import re
import sys
import requests

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
url = "https://www.upsc.gov.in/previous-exam-details/"
t = requests.get(url, timeout=30).text
print("status", len(t))
plain = re.sub(r"<[^>]+>", " ", t)
plain = re.sub(r"\s+", " ", plain)
for m in re.finditer(r"Engineering Services", plain, re.I):
    print("CTX:", plain[max(0, m.start() - 120):m.start() + 220])
links = re.findall(r'href=["\']([^"\']+)["\']', t)
ese = [l for l in links if "Engineering" in l or "ESE" in l or "AnsKey" in l or "Answer" in l]
print("ESE-ish links", len(ese))
for l in ese[:60]:
    print("  ", l)
