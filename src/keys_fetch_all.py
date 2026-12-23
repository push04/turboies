"""Download all located official UPSC ESE Mechanical answer keys with .url.txt sidecars."""
import sys
import time
from pathlib import Path
import requests

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAW = Path("question_bank/answer_keys/raw")

# (year, filename, key title, list of candidate URLs in priority order)
KEYS = [
    (2012, "upsc_ese_2012_all.pdf", "UPSC Answer Key 2012, Engineering Services Examination (ESE), ESE2012.pdf",
     ["https://web.archive.org/web/20140327024853id_/http://upsc.gov.in:80/exams/answerkeys/2012/ese/ESE2012.pdf"]),
    (2013, "upsc_ese_2013_all.pdf", "UPSC Answer Key 2013, Engineering Services Examination (ESE), engg2013.pdf",
     ["https://web.archive.org/web/20140430224305id_/http://upsc.gov.in:80/exams/answerkeys/2013/engg2013.pdf"]),
    (2014, "upsc_ese_2014_all.pdf", "UPSC Answer Key 2014, Engineering Services Examination, engg2014.pdf",
     ["https://web.archive.org/web/20160719162428id_/http://www.upsc.gov.in/exams/answerkeys/2014/engg2014.pdf",
      "https://web.archive.org/web/20161101202034id_/http://upsc.gov.in/sites/default/files/anskey-engg2014.pdf"]),
    (2015, "upsc_ese_2015_me_p1.pdf", "UPSC Answer Key 2015, Mechanical Engineering Paper I, Mech_Engg_I_20150001.pdf",
     ["https://web.archive.org/web/20160221225945id_/http://upsc.gov.in:80/exams/answerkeys/2015/Engg_2015/Mech_Engg_I_20150001.pdf"]),
    (2015, "upsc_ese_2015_me_p2.pdf", "UPSC Answer Key 2015, Mechanical Engineering Paper II, Mech_Engg_II_20150001.pdf",
     ["https://web.archive.org/web/20160221203119id_/http://upsc.gov.in:80/exams/answerkeys/2015/Engg_2015/Mech_Engg_II_20150001.pdf"]),
    (2016, "upsc_ese_2016_me_p1.pdf", "UPSC Answer Key 2016, Mechanical Engineering Paper I, Anskey_Mech_01_engg_16.pdf",
     ["https://web.archive.org/web/20170110144443id_/http://www.upsc.gov.in/sites/default/files/Anskey_Mech_01_engg_16.pdf"]),
    (2017, "upsc_ese_2017_me_p2.pdf", "UPSC Answer Key 2017, Mechanical Engineering Paper II, AnsKey_Mech_Engg_2017.pdf",
     ["https://web.archive.org/web/20171010190047id_/http://upsc.gov.in:80/sites/default/files/AnsKey_Mech_Engg_2017.pdf"]),
    (2018, "upsc_ese_2018_me_p2.pdf", "UPSC Answer Key 2018, Mechanical Engineering Paper II, AnsKey-ESE-2018-Mechanical-Engg.pdf",
     ["https://web.archive.org/web/20181123101024id_/http://www.upsc.gov.in:80/sites/default/files/AnsKey-ESE-2018-Mechanical-Engg.pdf"]),
    (2019, "upsc_ese_2019_me_p2.pdf", "UPSC Answer Key 2019, Mechanical Engineering Paper II, AnsKey-MechEngg-ESE19.pdf",
     ["https://web.archive.org/web/20201130131737id_/https://www.upsc.gov.in/sites/default/files/AnsKey-MechEngg-ESE19.pdf"]),
    (2020, "upsc_ese_2020_me_p2.pdf", "UPSC Answer Key 2020, Mechanical Engineering Paper II, AnsKey-ESE-20-Mechanical.pdf",
     ["https://web.archive.org/web/20210508105340id_/https://upsc.gov.in/sites/default/files/AnsKey-ESE-20-Mechanical.pdf"]),
    (2021, "upsc_ese_2021_me_p2.pdf", "UPSC Answer Key 2021, Mechanical Engineering Paper II, AnsKey-ESEP-21-MechEngg-300322.pdf",
     ["https://web.archive.org/web/20220816104132id_/https://www.upsc.gov.in/sites/default/files/AnsKey-ESEP-21-MechEngg-300322.pdf"]),
    (2022, "upsc_ese_2022_me_p2.pdf", "UPSC Answer Key 2022, Mechanical Engineering Paper II, Anskey-ESEP-22-MECHANICAL-271222.pdf",
     ["https://web.archive.org/web/20230127143832id_/https://upsc.gov.in/sites/default/files/Anskey-ESEP-22-MECHANICAL-271222.pdf"]),
    (2023, "upsc_ese_2023_me_p2.pdf", "UPSC Answer Key 2023, Mechanical Engineering Paper II, AnsKey-ESE-P-2023-MECHANICAL-ENGINEERING-231123.pdf",
     ["https://upsc.gov.in/sites/default/files/AnsKey-ESE-P-2023-MECHANICAL-ENGINEERING-231123.pdf",
      "https://web.archive.org/web/20240304142114id_/https://upsc.gov.in/sites/default/files/AnsKey-ESE-P-2023-MECHANICAL-ENGINEERING-231123.pdf"]),
]
# 2026 already downloaded
p2026 = RAW / "2026" / "upsc_ese_2026_me_p2_key.pdf"
if p2026.exists():
    (p2026.with_suffix(".pdf.url.txt")).write_text(
        "https://www.upsc.gov.in/uploads/2026/12/AnseKey-MechanicalEngineeringPaper-II-ESEP-2026-221226.pdf\n"
        "Title: UPSC Answer Key, ESE (Preliminary) Examination, 2026, Mechanical Engineering Paper - II\n",
        encoding="utf-8")

for year, fname, title, urls in KEYS:
    out = RAW / str(year) / fname
    if out.exists() and out.stat().st_size > 1000:
        print("EXISTS", year, fname, out.stat().st_size)
        continue
    out.parent.mkdir(parents=True, exist_ok=True)
    ok = False
    for u in urls:
        try:
            r = requests.get(u, timeout=120)
            ct = r.headers.get("content-type", "")
            if r.ok and len(r.content) > 1000 and (r.content[:5] == b"%PDF-" or "pdf" in ct.lower()):
                out.write_bytes(r.content)
                sidecar = "URL: " + u + "\nKey title: " + title + "\n"
                (out.with_suffix(out.suffix + ".url.txt")).write_text(sidecar, encoding="utf-8")
                print("SAVED", year, fname, len(r.content), u[:90])
                ok = True
                break
            print("  SKIP", r.status_code, len(r.content), ct[:40], u[:80])
        except Exception as e:
            print("  ERR", type(e).__name__, str(e)[:80], u[:80])
        time.sleep(1)
    if not ok:
        print("FAILED", year, fname)
