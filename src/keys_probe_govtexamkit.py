"""Extract official paper + answer key links from govtexamkit.com."""
import re
import sys
import requests

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
u = "https://govtexamkit.com/previous-papers/upsc-ese/"
r = requests.get(u, timeout=45)
print("status", r.status_code, "len", len(r.text))
t = r.text
urls = sorted(set(re.findall(r'https?://[^"\'<>\s]+', t)))
urls = [x.rstrip('),])') for x in urls]
for x in urls:
    if re.search(r"(anskey|answer.?key|web\.archive\.org|upsc\.gov\.in)", x, re.I):
        print(" ", x)
