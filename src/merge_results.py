"""Merge newest Downloads/results*.zip into question_bank (keeps the version with more questions)."""
import glob, json, os, shutil, zipfile
from pathlib import Path
zs = sorted(glob.glob(os.path.expanduser('~/Downloads/results*.zip')), key=os.path.getmtime)
z = zs[-1]; print(z)
QB = Path('question_bank'); tmp = QB / '_tmp_results'; shutil.rmtree(tmp, ignore_errors=True)
zipfile.ZipFile(z).extractall(tmp)
def cnt(p): return len({json.loads(l)['number'] for l in p.read_text(encoding='utf-8').splitlines() if l.strip()}) if p.exists() else 0
for j in sorted((tmp / 'question_bank/papers').glob('*.jsonl')):
    d = QB / 'papers' / j.name; a, b = cnt(j), cnt(d)
    if a >= b: shutil.copy2(j, d); print('merged', j.name, a, '(local was', b, ')')
    else: print('kept local', j.name, b, '>', a)
for sub in ('crops', 'figures'):
    s = tmp / 'question_bank' / sub
    if s.exists():
        (QB / sub).mkdir(exist_ok=True)
        for f in s.glob('*.png'): shutil.copy2(f, QB / sub / f.name)
if (tmp / 'batch.log').exists(): shutil.copy2(tmp / 'batch.log', QB / 'colab_batch.log')
shutil.rmtree(tmp)
