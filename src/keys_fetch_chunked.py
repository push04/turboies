"""Chunked Wayback/PDF downloader (512 KB Range chunks) to avoid 1 MB proxy truncation."""
import sys
import time
from pathlib import Path
import requests

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAW = Path("question_bank/answer_keys/raw")
CH = 512 * 1024

JOBS = [
    (2012, "upsc_ese_2012_all.pdf", "UPSC Answer Key 2012, Engineering Services Examination (ESE), ESE2012.pdf",
     "https://web.archive.org/web/20140327024853id_/http://upsc.gov.in:80/exams/answerkeys/2012/ese/ESE2012.pdf"),
    (2013, "upsc_ese_2013_all.pdf", "UPSC Answer Key 2013, Engineering Services Examination (ESE), engg2013.pdf",
     "https://web.archive.org/web/20140430224305id_/http://upsc.gov.in:80/exams/answerkeys/2013/engg2013.pdf"),
    (2014, "upsc_ese_2014_all.pdf", "UPSC Answer Key 2014, Engineering Services Examination, anskey-engg2014.pdf",
     "https://web.archive.org/web/20231229115835id_/https://www.upsc.gov.in/sites/default/files/anskey-engg2014.pdf"),
    (2015, "upsc_ese_2015_me_p1.pdf", "UPSC Answer Key 2015, Mechanical Engineering Paper I, Mech_Engg_I_20150001.pdf",
     "https://web.archive.org/web/20160221225945id_/http://upsc.gov.in:80/exams/answerkeys/2015/Engg_2015/Mech_Engg_I_20150001.pdf"),
    (2015, "upsc_ese_2015_me_p2.pdf", "UPSC Answer Key 2015, Mechanical Engineering Paper II, Mech_Engg_II_20150001.pdf",
     "https://web.archive.org/web/20160221203119id_/http://upsc.gov.in:80/exams/answerkeys/2015/Engg_2015/Mech_Engg_II_20150001.pdf"),
    (2016, "upsc_ese_2016_me_p1.pdf", "UPSC Answer Key 2016, Mechanical Engineering Paper I, Anskey_Mech_01_engg_16.pdf",
     "https://web.archive.org/web/20170110144443id_/http://www.upsc.gov.in/sites/default/files/Anskey_Mech_01_engg_16.pdf"),
    (2020, "upsc_ese_2020_me_p2.pdf", "UPSC Answer Key 2020, Mechanical Engineering Paper II, AnsKey-ESE-20-Mechanical.pdf",
     "https://web.archive.org/web/20211116085645id_/https://upsc.gov.in/sites/default/files/AnsKey-ESE-20-Mechanical.pdf"),
    (2021, "upsc_ese_2021_me_p2.pdf", "UPSC Answer Key 2021, Mechanical Engineering Paper II, AnsKey-ESEP-21-MechEngg-300322.pdf",
     "https://web.archive.org/web/20220817124235id_/https://upsc.gov.in/sites/default/files/AnsKey-ESEP-21-MechEngg-300322.pdf"),
]


def download(url, out, title):
    out.parent.mkdir(parents=True, exist_ok=True)
    # get total length via Range
    total = None
    for a in range(14):
        try:
            r = requests.get(url, headers={"Range": f"bytes=0-{CH-1}"}, timeout=120)
            if r.status_code in (200, 206) and r.content[:5] == b"%PDF-":
                cr = r.headers.get("Content-Range", "")
                if "/" in cr:
                    total = int(cr.split("/")[-1])
                if r.status_code == 200:
                    out.write_bytes(r.content)
                    total = len(r.content)
                    break
                part0 = r.content
                break
        except Exception as e:
            print("  retry head", a, type(e).__name__, flush=True)
            time.sleep(3 + a * 2)
    if total is None:
        print("HEAD FAILED", url[:90], flush=True)
        return False
    buf = bytearray()
    start = 0
    if len(part0) >= CH or total <= CH:
        buf.extend(part0)
        start = len(part0)
    while start < total:
        end = min(start + CH - 1, total - 1)
        got = None
        for a in range(6):
            try:
                r = requests.get(url, headers={"Range": f"bytes={start}-{end}"}, timeout=90)
                if r.status_code == 206 and len(r.content) == end - start + 1:
                    got = r.content
                    break
                print("  chunk bad", r.status_code, len(r.content), start, flush=True)
            except Exception as e:
                print("  chunk err", type(e).__name__, start, flush=True)
            time.sleep(2 + a * 2)
        if got is None:
            print("CHUNK FAILED", start, flush=True)
            return False
        buf.extend(got)
        start = end + 1
    if len(buf) != total or b"%%EOF" not in buf[-2048:]:
        print("VERIFY FAILED", len(buf), total, flush=True)
        return False
    out.write_bytes(bytes(buf))
    (out.with_suffix(out.suffix + ".url.txt")).write_text(
        "URL: " + url + "\nKey title: " + title + "\n", encoding="utf-8")
    print("SAVED", out.parent.name, out.name, len(buf), flush=True)
    return True


if __name__ == "__main__":
    only = set(sys.argv[1:])
    for year, fname, title, url in JOBS:
        if only and str(year) not in only:
            continue
        out = RAW / str(year) / fname
        if out.exists() and out.stat().st_size > 10000 and out.read_bytes()[-2048:].find(b"%%EOF") >= 0:
            print("OK EXISTS", year, fname, out.stat().st_size, flush=True)
            continue
        print("FETCH", year, fname, flush=True)
        download(url, out, title)
