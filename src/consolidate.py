"""Consolidate all downloaded Colab zips + local papers into question_bank: dedupe, union, sort, verify images.
Usage: python -I src/consolidate.py   (safe to re-run; backs up papers/ first)"""
import glob, json, os, re, shutil, zipfile, collections, time
from pathlib import Path
QB = Path('question_bank'); W = QB / '_consolidate'
shutil.rmtree(W, ignore_errors=True); W.mkdir()
zs = sorted([z for pat in ('paper_*.zip', 'results*.zip') for z in glob.glob(os.path.expanduser('~/Downloads/' + pat))], key=os.path.getmtime)
# sources: (rank, root dir). local is oldest, newer zips win ties
sources = [(0, QB)]
for i, z in enumerate(zs, 1):
    d = W / f'{i:02d}'
    try: zipfile.ZipFile(z).extractall(d)
    except Exception as e: print('SKIP bad zip', z, e); continue
    r = d / 'question_bank'
    if (r / 'papers').exists(): sources.append((i, r))
def load(p):
    out = []
    for l in p.read_text(encoding='utf-8').splitlines():
        if l.strip():
            try: out.append(json.loads(l))
            except Exception: pass
    return out
def score(r): return (r.get('extraction_confidence') or 0, not r.get('unclear', False))
papers = collections.defaultdict(list)  # name -> [(rank, root, [records])]
for rank, root in sources:
    for j in sorted((root / 'papers').glob('*.jsonl')):
        papers[j.name].append((rank, root, load(j)))
bak = QB / f'papers_backup_{time.strftime("%H%M%S")}'; shutil.copytree(QB / 'papers', bak)
stats = {'dups_removed': 0, 'filled': 0}; report = []; (QB / 'crops').mkdir(exist_ok=True); (QB / 'figures').mkdir(exist_ok=True)
missing_img = 0
for name, vers in sorted(papers.items()):
    uniq = lambda recs: len({r['number'] for r in recs})
    vers.sort(key=lambda v: (uniq(v[2]), v[0]))      # best last
    chosen = {}
    for rank, root, recs in vers:                   # worst -> best, best overwrites; unique per number
        by = {}
        for r in recs:
            n = r['number']
            if n in by: stats['dups_removed'] += 1
            if n not in by or score(r) > score(by[n]): by[n] = r
        for n, r in by.items():
            if n not in chosen: chosen[n] = (root, r); stats['filled'] += (rank != vers[-1][0])
            elif vers[-1][0] == rank: chosen[n] = (root, r)
    # copy images for chosen records
    for n, (root, r) in chosen.items():
        for key in [r.get('crop_path')] + list(r.get('figure_paths') or []):
            if not key: continue
            src, dst = root / key, QB / key
            if src.exists():
                if src.resolve() != dst.resolve(): dst.parent.mkdir(exist_ok=True); shutil.copy2(src, dst)
            elif not dst.exists(): missing_img += 1
    final = [chosen[n][1] for n in sorted(chosen)]
    tmp = QB / 'papers' / (name + '.tmp')
    tmp.write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in final) + '\n', encoding='utf-8')
    os.replace(tmp, QB / 'papers' / name)
    y, p = re.match(r'(\d+)_P(\d)', name).groups(); exp = 120 if int(y) <= 2016 else 150
    nums = {r['number'] for r in final}; miss = [n for n in range(1, exp + 1) if n not in nums]
    report.append((name, len(final), exp, miss))
# cross-paper duplicate text (informational) + orphan images
norm = lambda s: re.sub(r'\W+', ' ', (s or '').lower()).strip()
seen = collections.defaultdict(list)
refd = set()
for name, *_ in report:
    for r in load(QB / 'papers' / name):
        refd.add(r.get('crop_path')); refd.update(r.get('figure_paths') or [])
        k = norm(r.get('stem'))
        if len(k) > 40: seen[k].append(r['id'])
xdup = {k: v for k, v in seen.items() if len(v) > 1}
orph = [f for sub in ('crops', 'figures') for f in (str(Path(sub) / x.name).replace('\\', '/') for x in (QB / sub).glob('*.png')) if f not in refd]
tot = sum(c for _, c, _, _ in report)
lines = ['# Consolidation report', f'zips read: {len(zs)}  | papers: {len(report)} | questions: {tot}',
         f'duplicate numbers removed: {stats["dups_removed"]} | referenced images missing: {missing_img} | orphan images (unreferenced): {len(orph)} | cross-paper identical stems: {len(xdup)}', '',
         '| paper | have | expected | missing numbers |', '|---|---|---|---|']
for n, c, e, m in report: lines.append(f'| {n[:-6]} | {c} | {e} | {",".join(map(str, m[:40]))}{"…" if len(m) > 40 else ""} |')
if xdup:
    lines += ['', '## Same question text in several papers (likely repeats; kept, not removed)'] + [f'- {" , ".join(v)}' for v in list(xdup.values())[:60]]
(QB / 'consolidation_report.md').write_text('\n'.join(lines), encoding='utf-8')
shutil.rmtree(W, ignore_errors=True)
print('\n'.join(lines[:3])); print(f'full report: {QB}/consolidation_report.md; backup: {bak}')
