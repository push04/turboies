"""Embed every question text (ESE stored text + GATE/ISRO vision-read text) with BGE; one process per GPU. Output /kaggle/working/emb_<shard>.npy + ids_<shard>.json"""
import os, sys, json, subprocess
from pathlib import Path
if len(sys.argv) > 1 and sys.argv[1] == 'worker':
    sh = int(sys.argv[2]); os.environ['CUDA_VISIBLE_DEVICES'] = str(sh)
    import numpy as np
    from sentence_transformers import SentenceTransformer
    src = next(Path('/kaggle/input').rglob('texts.jsonl')); rows = [json.loads(l) for l in open(src, encoding='utf-8') if l.strip()][sh::2]
    m = SentenceTransformer('BAAI/bge-base-en-v1.5', device='cuda'); m.max_seq_length = 384
    e = m.encode([r['text'] or '.' for r in rows], batch_size=128, normalize_embeddings=True, show_progress_bar=False)
    np.save(f'/kaggle/working/emb_{sh}.npy', e.astype('float16')); json.dump([r['id'] for r in rows], open(f'/kaggle/working/ids_{sh}.json', 'w')); print('shard', sh, e.shape, flush=True); sys.exit()
subprocess.run('pip install -q sentence-transformers 2>&1 | tail -1', shell=True)
ps = [subprocess.Popen([sys.executable, __file__, 'worker', str(i)]) for i in range(2)]
for p in ps: p.wait()
print('ALL DONE', [p.returncode for p in ps])
