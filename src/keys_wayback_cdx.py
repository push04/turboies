"""Query Wayback CDX for archived official UPSC ESE answer keys."""
import json
import sys
import requests

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
queries = [
    "upsc.gov.in/sites/default/files/AnsKey*",
    "upsc.gov.in/sites/default/files/Ans*ESE*",
    "upsc.gov.in/exams/answerkeys/*",
]
for q in queries:
    url = "https://web.archive.org/cdx/search/cdx"
    try:
        r = requests.get(url, params={"url": q, "output": "json", "filter": "mimetype:application/pdf",
                                      "collapse": "urlkey", "fl": "timestamp,original,statuscode,digest",
                                      "limit": "3000"}, timeout=90)
        print("QUERY", q, "status", r.status_code, "len", len(r.text))
        rows = r.json() if r.ok else []
        if rows:
            hdr, data = rows[0], rows[1:]
            print("  rows", len(data))
            for row in data:
                ts, orig = row[0], row[1]
                if "ESE" in orig.upper() or "IES" in orig.upper() or "201" in orig or "202" in orig:
                    print(" ", ts, orig)
    except Exception as e:
        print("ERR", q, type(e).__name__, str(e)[:120])
