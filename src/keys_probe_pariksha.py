"""Extract official ESE answer-key links from parikshaindex.com."""
import re
import sys
import requests

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
u = "https://parikshaindex.com/upsc-ese-ies/answer-key/"
r = requests.get(u, timeout=40)
print("status", r.status_code, "len", len(r.text))
t = r.text
links = re.findall(r'href=["\']([^"\']+)["\']', t)
keys = [l for l in links if re.search(r"(ans ?key|answer|key)", l, re.I) or "web.archive.org" in l or "upsc.gov.in" in l]
print("candidate links", len(keys))
for l in sorted(set(keys)):
    print("  ", l)
plain = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t))
for m in re.finditer(r"Anskey|Answer Key", plain, re.I):
    s = plain[max(0, m.start() - 120):m.start() + 160]
    if "mechanical" in s.lower() or "201" in s or "202" in s:
        print("CTX:", s)
