"""Pack question crops for Kaggle: JPEG, width <= 1500, into question_bank/_kaggle/ese-crops (+ questions.jsonl with the stored text).
Usage: python -I src/kaggle_pack.py   (then: kaggle datasets create -p question_bank/_kaggle/ese-crops --dir-mode zip)"""
import json, sys
from pathlib import Path
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
QB = Path('question_bank'); OUT = QB / '_kaggle' / 'ese-crops'; (OUT / 'img').mkdir(parents=True, exist_ok=True)
rows = [json.loads(l) for l in open('db/seed/questions.jsonl', encoding='utf-8') if l.strip()]
def conv(r):
    d = OUT / 'img' / (r['id'] + '.jpg')
    if d.exists() or not r['crop_path']: return 0
    f = QB / r['crop_path']
    if not f.exists(): return 1
    im = Image.open(f).convert('RGB')
    if im.width > 1500: im = im.resize((1500, round(im.height * 1500 / im.width)), Image.LANCZOS)
    im.save(d, 'JPEG', quality=86, optimize=True); return 0
with ThreadPoolExecutor(6) as ex: miss = sum(ex.map(conv, rows))
with open(OUT / 'questions.jsonl', 'w', encoding='utf-8') as f:
    for r in rows: f.write(json.dumps({k: r[k] for k in ('id', 'year', 'paper', 'number', 'stem', 'options', 'unclear')}, ensure_ascii=False) + '\n')
(OUT / 'dataset-metadata.json').write_text(json.dumps({'title': 'ese-crops', 'id': 'levitatelabs/ese-crops', 'licenses': [{'name': 'other'}]}))
print('done, missing', miss, 'files', len(list((OUT / 'img').glob('*.jpg'))))
