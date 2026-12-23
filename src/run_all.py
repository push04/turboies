"""Unattended batch: extract every paper, validate, classify. No LLM calls.
Usage: python src/run_all.py   (resumable; skips papers whose jsonl is complete)
Logs: question_bank/run_all.log ; report: question_bank/extraction_report.md
"""
import csv, json, subprocess, sys, time
from pathlib import Path
QB = Path("question_bank")
LOG = QB / "run_all.log"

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
while busy():
    time.sleep(20)

rows = [r for r in csv.DictReader((QB / "manifest.csv").open(encoding="utf-8")) if r["file"].startswith("ESE_")]
rows = [r for r in rows if "Notif" not in r["file"]]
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

out = ["# Extraction report\n", "| paper | got | expected | missing | not-4-options | unclear | low-conf |", "|---|---|---|---|---|---|---|"]
for r in rows:
    y, p = int(r["year"]), int(r["paper"]); exp = 150 if y >= 2017 else 120
    recs = load(y, p); n = {x["number"] for x in recs}
    miss = [i for i in range(1, exp + 1) if i not in n]
    out.append(f"| {y} P{p} | {len(n)} | {exp} | {miss} | {sum(len(x['options'])!=4 for x in recs)} | "
               f"{sum(x['unclear'] for x in recs)} | {sum(x['extraction_confidence']<0.8 for x in recs)} |")
(QB / "extraction_report.md").write_text("\n".join(out), encoding="utf-8")
log("report written")
res = subprocess.run([sys.executable, "src/classify.py"], capture_output=True, text=True, encoding="utf-8", errors="replace")
log(f"classify rc={res.returncode} {res.stdout.strip()[-200:]} {res.stderr.strip()[-200:]}")
log("ALL DONE")
