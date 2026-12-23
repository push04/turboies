"""More targeted Wayback CDX queries for missing years."""
import sys
import requests

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
queries = [
    "upsc.gov.in/exams/answerkeys/2016/*",
    "upsc.gov.in/exams/answerkeys/2011/*",
    "upsc.gov.in/exams/answerkeys/2010/*",
    "upsc.gov.in/exams/answerkeys/*engg*",
    "upsc.gov.in/uploads/2024/*AnsKey*",
    "upsc.gov.in/uploads/2025/*AnsKey*",
    "upsc.gov.in/sites/default/files/*ESE*2024*",
    "upsc.gov.in/sites/default/files/*ESE*2025*",
    "upsc.gov.in/sites/default/files/*ESEP-24*",
    "upsc.gov.in/sites/default/files/*ESEP-25*",
]
for q in queries:
    try:
        r = requests.get("https://web.archive.org/cdx/search/cdx",
                         params={"url": q, "output": "json", "filter": "mimetype:application/pdf",
                                 "collapse": "urlkey", "fl": "timestamp,original", "limit": "1000"}, timeout=60)
        rows = r.json() if r.ok else []
        data = rows[1:] if rows else []
        print("QUERY", q, "status", r.status_code, "rows", len(data))
        for ts, orig in data:
            if any(k in orig.lower() for k in ("ese", "ies", "mech", "engg", "answer", "anskey", "ans key")):
                print("  ", ts, orig)
    except Exception as e:
        print("ERR", q, type(e).__name__, str(e)[:100])
