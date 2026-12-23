"""List all Wayback snapshots for specific official key URLs."""
import sys
import requests

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
targets = [
    "upsc.gov.in/exams/answerkeys/2012/ese/ESE2012.pdf",
    "upsc.gov.in/exams/answerkeys/2013/engg2013.pdf",
    "upsc.gov.in/exams/answerkeys/2014/engg2014.pdf",
    "upsc.gov.in/sites/default/files/anskey-engg2014.pdf",
    "upsc.gov.in/exams/answerkeys/2015/Engg_2015/Mech_Engg_I_20150001.pdf",
    "upsc.gov.in/exams/answerkeys/2015/Engg_2015/Mech_Engg_II_20150001.pdf",
    "upsc.gov.in/sites/default/files/Anskey_Mech_01_engg_16.pdf",
    "upsc.gov.in/sites/default/files/AnsKey-ESE-20-Mechanical.pdf",
    "upsc.gov.in/sites/default/files/AnsKey-ESEP-21-MechEngg-300322.pdf",
]
for u in targets:
    try:
        r = requests.get("https://web.archive.org/cdx/search/cdx",
                         params={"url": u, "output": "json", "fl": "timestamp,original,statuscode,length,digest",
                                 "filter": "statuscode:200"}, timeout=45)
        rows = r.json() if r.ok else []
        print("==", u, "captures", max(0, len(rows) - 1))
        for row in rows[1:8]:
            print("  ", *row)
    except Exception as e:
        print("ERR", u, type(e).__name__)
