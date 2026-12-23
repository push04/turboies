import json,re,subprocess,time
from pathlib import Path
QB=Path("question_bank");P=QB/"papers"
done={};q=0
for f in P.glob("*_P*.jsonl"):
    y,p=re.match(r"(\d+)_P(\d)",f.name).groups();n=len({json.loads(l)["number"] for l in f.open(encoding="utf-8") if l.strip()})
    exp=150 if int(y)>=2017 else 120
    q+=n
    if n>=exp-2: done.setdefault(y,[]).append(p)
need={str(y):(1 if y>=2017 else 2) for y in range(2000,2027)}
full=[y for y in need if len(done.get(y,[]))>=need[y]]
papers=sum(len(v) for v in done.values())
left_p=44-papers
logs=[l for l in (QB/"run_all.log").read_text(encoding="utf-8").splitlines() if "done" in l and "s ::" in l]
secs=[int(re.search(r" (\d+)s ::",l).group(1)) for l in logs[-8:] if re.search(r" (\d+)s ::",l)]
avg=sum(secs)/len(secs) if secs else 600
out=subprocess.run(["powershell","-NoProfile","-Command","(Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | Where-Object {$_.CommandLine -match 'extract_paper|run_all|run_range'}).Count"],capture_output=True,text=True).stdout.strip()
print(f"Years completed: {len(full)}/27 | left: {27-len(full)}")
print(f"Papers done: {papers}/44 | left: {left_p}")
print(f"Questions in database: {q}")
print(f"Time left (est): ~{left_p*avg/3600:.1f} h (avg {avg/60:.0f} min/paper, one runner)")
print(f"Processes running: {out}")
