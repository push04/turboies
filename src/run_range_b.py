"""Unattended batch: extract every paper, validate, classify. No LLM calls.
Usage: python src/run_all.py   (resumable; skips papers whose jsonl is complete)
Logs: question_bank/run_all.log ; report: question_bank/extraction_report.md
"""
import csv, json, subprocess, sys, time
from pathlib import Path
QB = Path("question_bank")
LOG = QB / "run_all_b.log"

def log(m):
    with LOG.open("a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%H:%M:%S')} {m}\n")

def load(y, p):
    f = QB / "papers" / f"{y}_P{p}.jsonl"
    return [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()] if f.exists() else []

def busy():
    o = subprocess.run(["powershell","-NoProfile","-Command",
        "(Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | Where-Object {$_.CommandLine -match 'extract_paper'}).Count"],
        capture_output=True, text=True).stdout.strip()
    return o not in ("", "0")

rows = [r for r in csv.DictReader((QB / "manifest.csv").open(encoding="utf-8")) if r["file"].startswith("ESE_")]
rows = [r for r in rows if "Notif" not in r["file"] and int(r["year"]) >= 2017][::-1]
for r in rows:
    y, p = int(r["year"]), int(r["paper"])
    exp = 150 if y >= 2017 else 120
    recs = load(y, p)
    if len({x["number"] for x in recs}) >= exp:
        continue
    pdf = next(Path("ESE_ME_Papers").rglob(r["file"]))
    (QB / "papers" / f"{y}_P{p}.jsonl").unlink(missing_ok=True)
    log(f"extract {y} P{p}")
    t = time.time()
    res = subprocess.run([sys.executable, "src/extract_paper.py", "--year", str(y), "--paper", str(p),
                          "--pdf", str(pdf), "--no-resume"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    log(f"  done {y} P{p} rc={res.returncode} {time.time()-t:.0f}s :: {res.stdout.strip().splitlines()[-1:] or res.stderr.strip().splitlines()[-1:]}")

log("range B DONE")
