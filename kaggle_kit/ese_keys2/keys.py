"""Read every UPSC ESE answer-key page with Qwen2.5-VL at two resolutions (two independent readings). Writes /kaggle/working/keys2_<shard>.jsonl"""
import os, sys, json, io, subprocess, time
from pathlib import Path
OUT = Path('/kaggle/working'); NS = 2; MODEL = 'Qwen/Qwen2.5-VL-7B-Instruct-AWQ'
PROMPT = ('This image is the left or right part of one page of an official UPSC Engineering Services Examination answer key. Reply with ONE JSON object and nothing else: '
          '{"heading": the exam/paper title printed above the table, "series": the booklet series letter (A, B, C or D) printed for this table or null, '
          '"answers": an object mapping each question number printed on this page to its answer letter (A, B, C or D) exactly as printed; '
          'use null for an entry you cannot read clearly}. Read row by row. Do not guess.')
def worker(shard):
    os.environ['CUDA_VISIBLE_DEVICES'] = str(shard)
    import fitz
    from PIL import Image
    from vllm import LLM, SamplingParams
    jobs = []
    for f in sorted(Path('/kaggle/input').rglob('*.pdf')):
        for pg in range(len(fitz.open(f))):
            for part in ('L', 'R'): jobs.append((f, pg, 300, part))
    jobs = jobs[shard::NS]
    llm = LLM(model=MODEL, dtype='half', max_model_len=9000, gpu_memory_utilization=0.90, limit_mm_per_prompt={'image': 1}, mm_processor_kwargs={'max_pixels': 2800000, 'min_pixels': 400000})
    sp = SamplingParams(temperature=0.0, max_tokens=1800)
    tmpl = '<|im_start|>system\nYou are a careful OCR assistant.<|im_end|>\n<|im_start|>user\n<|vision_start|><|image_pad|><|vision_end|>{t}<|im_end|>\n<|im_start|>assistant\n'
    docs = {}; B = 12; t0 = time.time()
    with open(OUT / f'keys2_{shard}.jsonl', 'w', encoding='utf-8') as out:
        for i in range(0, len(jobs), B):
            ch = jobs[i:i + B]; reqs = []
            for f, pg, dpi, part in ch:
                d = docs.setdefault(f, fitz.open(f)); pix = d[pg].get_pixmap(dpi=dpi); im = Image.open(io.BytesIO(pix.tobytes('png'))).convert('RGB'); W = im.width
                im = im.crop((0, 0, int(W * 0.53), im.height)) if part == 'L' else im.crop((int(W * 0.47), 0, W, im.height))
                reqs.append({'prompt': tmpl.format(t=PROMPT), 'multi_modal_data': {'image': im}})
            for (f, pg, dpi, part), o in zip(ch, llm.generate(reqs, sp, use_tqdm=False)):
                out.write(json.dumps({'file': f.name, 'page': pg + 1, 'dpi': dpi, 'part': part, 'raw': o.outputs[0].text}, ensure_ascii=False) + '\n')
            out.flush(); print(f'[{shard}] {i + len(ch)}/{len(jobs)} {time.time() - t0:.0f}s', flush=True)
if len(sys.argv) > 1 and sys.argv[1] == 'w': worker(int(sys.argv[2])); sys.exit()
subprocess.run('pip install -q vllm pymupdf 2>&1 | tail -2', shell=True)
ps = [subprocess.Popen([sys.executable, __file__, 'w', str(i)]) for i in range(NS)]
rc = [p.wait() for p in ps]; print('rc', rc, flush=True)
for i, r in enumerate(rc):
    if r:
        e = dict(os.environ); print('shard', i, 'failed; rerun alone', flush=True)
        print(subprocess.run([sys.executable, __file__, 'w', str(i)], env=e).returncode, flush=True)
