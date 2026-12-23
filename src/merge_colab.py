"""Watch Downloads for colab_part_*.zip, merge into question_bank/, finish when batch says ALL DONE."""
import glob, json, os, shutil, subprocess, sys, time, zipfile
from pathlib import Path
DL = Path.home() / "Downloads"; QB = Path("question_bank"); LOG = QB / "merge_colab.log"
seen = set(); deadline = time.time() + 6 * 3600
def log(m):
    with LOG.open("a", encoding="utf-8") as f: f.write(time.strftime("%H:%M:%S ") + m + "\n")
def count(p):
    return len({json.loads(l)["number"] for l in p.read_text(encoding="utf-8").splitlines() if l.strip()}) if p.exists() else 0
done = False
while time.time() < deadline and not done:
    for z in sorted(list(DL.glob("colab_part_*.zip")) + list(DL.glob("paper_*.zip"))):
        if z.name in seen or time.time() - z.stat().st_mtime < 15: continue
        tmp = Path("question_bank/_tmp_colab"); shutil.rmtree(tmp, ignore_errors=True)
        try:
            zipfile.ZipFile(z).extractall(tmp)
        except Exception as e:
            log(f"bad zip {z.name}: {e}"); continue
        seen.add(z.name)
        src = tmp / "question_bank"
        for j in (src / "papers").glob("*.jsonl") if (src / "papers").exists() else []:
            dst = QB / "papers" / j.name
            if count(j) >= count(dst):
                shutil.copy2(j, dst); log(f"{j.name}: {count(j)} questions (merged)")
            else:
                log(f"{j.name}: kept local ({count(dst)} > {count(j)})")
        for sub in ("crops", "figures"):
            if (src / sub).exists():
                (QB / sub).mkdir(exist_ok=True)
                for f in (src / sub).glob("*.png"): shutil.copy2(f, QB / sub / f.name)
        bl = tmp / "batch.log"
        if bl.exists():
            shutil.copy2(bl, QB / "colab_batch.log")
            if "ALL DONE" in bl.read_text(encoding="utf-8", errors="ignore"): done = True
        shutil.rmtree(tmp, ignore_errors=True)
        log(f"processed {z.name}")
    time.sleep(60)
if done:
    r = subprocess.run([sys.executable, "src/classify.py"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    log("classify: " + (r.stdout[-300:] or r.stderr[-300:]))
    log("ALL MERGED")
else:
    log("watcher timed out")
