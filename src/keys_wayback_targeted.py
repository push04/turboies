"""Targeted Wayback CDX for 2016 mechanical and 2024/2025 ESE answer keys."""
import sys
import requests

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
queries = [
    "upsc.gov.in/sites/default/files/Anskey_Mech*",
    "upsc.gov.in/sites/default/files/*engg_16.pdf*",
    "upsc.gov.in/sites/default/files/*ESE*2024*.pdf*",
    "upsc.gov.in/sites/default/files/*ESEP-24*.pdf*",
    "upsc.gov.in/uploads/2024/*ESE*.pdf*",
    "upsc.gov.in/uploads/2025/*ESE*.pdf*",
    "upsc.gov.in/exams/answerkeys/2016/Engg_2016/*",
]
for q in queries:
    try:
        r = requests.get("https://web.archive.org/cdx/search/cdx",
                         params={"url": q, "output": "json", "matchType": "prefix" if "*" not in q else None,
                                 "filter": "mimetype:application/pdf", "collapse": "urlkey",
                                 "fl": "timestamp,original", "limit": "500"}, timeout=60)
        rows = r.json() if r.ok else []
        data = rows[1:] if rows else []
        print("QUERY", q, "status", r.status_code, "rows", len(data))
        for ts, orig in data[:120]:
            print("  ", ts, orig)
    except Exception as e:
        print("ERR", q, type(e).__name__, str(e)[:100])
