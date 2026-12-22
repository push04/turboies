"""Replay Colab v5 OCR lines through the local extractor (renders pages, crops, rebuilds questions). Resumable; 3 parallel."""
import csv, json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
QB = Path("question_bank"); LINES = (QB / "_lz" / "lines_v5").resolve(); LOG = QB / "replay.log"
def log(m): open(LOG, "a", encoding="utf-8").write(f"{time.strftime('%H:%M:%S')} {m}\n")
rows = [r for r in csv.DictReader((QB / "manifest.csv").open(encoding="utf-8")) if r["file"].startswith("ESE_") and "Notif" not in r["file"]]
jobs = [r for r in rows if (LINES / f"{r['year']}_P{r['paper']}_p1.json").exists()]
def run(r):
    y, p = r["year"], r["paper"]; pdf = next(Path("ESE_ME_Papers").rglob(r["file"])); t = time.time()
    env = {**os.environ, "OCR_REPLAY": str(LINES)}
    res = subprocess.run([sys.executable, "src/extract_paper.py", "--year", y, "--paper", p, "--pdf", str(pdf), "--no-resume"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    f = QB / "papers" / f"{y}_P{p}.jsonl"
    n = len({json.loads(l)["number"] for l in f.read_text(encoding="utf-8").splitlines() if l.strip()}) if f.exists() else 0
    log(f"{y} P{p} rc={res.returncode} questions={n} {time.time()-t:.0f}s {res.stderr.strip()[-120:] if res.returncode else ''}")
log(f"start {len(jobs)} jobs")
with ThreadPoolExecutor(3) as ex: list(ex.map(run, jobs))
log("REPLAY DONE")
