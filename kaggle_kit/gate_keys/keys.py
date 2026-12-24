"""Read every UPSC ESE answer-key page with Qwen2.5-VL at two resolutions (two independent readings). Writes /kaggle/working/gkeys_<shard>.jsonl"""
import os, sys, json, io, subprocess, time
from pathlib import Path
OUT = Path('/kaggle/working'); NS = 2; MODEL = 'Qwen/Qwen2.5-VL-7B-Instruct-AWQ'
PROMPT = ('This image is one page of an official GATE (Mechanical Engineering, ME) answer key table. Reply with ONE JSON object and nothing else: '
          '{"heading": the title or session text printed on the page, "rows": a list with one entry per table row, in order, each exactly as printed: '
          '{"q": question number as integer, "type": "MCQ" or "MSQ" or "NAT" if shown else null, "key": the key exactly as printed (a letter, several letters, a number, or a range such as 3.0 to 3.2), "marks": number if shown else null}}. '
          'Use null for a value you cannot read clearly. Do not guess.')
def worker(shard):
    os.environ['CUDA_VISIBLE_DEVICES'] = str(shard)
    import fitz
    from PIL import Image
    from vllm import LLM, SamplingParams
    jobs = []
    for f in sorted(Path('/kaggle/input').rglob('*.pdf')):
        for pg in range(len(fitz.open(f))):
            for dpi in (200, 300): jobs.append((f, pg, dpi))
    jobs = jobs[shard::NS]
    llm = LLM(model=MODEL, dtype='half', max_model_len=9000, gpu_memory_utilization=0.90, limit_mm_per_prompt={'image': 1}, mm_processor_kwargs={'max_pixels': 2800000, 'min_pixels': 400000})
    sp = SamplingParams(temperature=0.0, max_tokens=3500)
    tmpl = '<|im_start|>system\nYou are a careful OCR assistant.<|im_end|>\n<|im_start|>user\n<|vision_start|><|image_pad|><|vision_end|>{t}<|im_end|>\n<|im_start|>assistant\n'
    docs = {}; B = 12; t0 = time.time()
    with open(OUT / f'gkeys_{shard}.jsonl', 'w', encoding='utf-8') as out:
        for i in range(0, len(jobs), B):
            ch = jobs[i:i + B]; reqs = []
            for f, pg, dpi in ch:
                d = docs.setdefault(f, fitz.open(f)); pix = d[pg].get_pixmap(dpi=dpi)
                reqs.append({'prompt': tmpl.format(t=PROMPT), 'multi_modal_data': {'image': Image.open(io.BytesIO(pix.tobytes('png'))).convert('RGB')}})
            for (f, pg, dpi), o in zip(ch, llm.generate(reqs, sp, use_tqdm=False)):
                out.write(json.dumps({'file': f.name, 'page': pg + 1, 'dpi': dpi, 'raw': o.outputs[0].text}, ensure_ascii=False) + '\n')
            out.flush(); print(f'[{shard}] {i + len(ch)}/{len(jobs)} {time.time() - t0:.0f}s', flush=True)
if len(sys.argv) > 1 and sys.argv[1] == 'w': worker(int(sys.argv[2])); sys.exit()
subprocess.run('pip install -q vllm pymupdf 2>&1 | tail -2', shell=True)
ps = [subprocess.Popen([sys.executable, __file__, 'w', str(i)]) for i in range(NS)]
rc = [p.wait() for p in ps]; print('rc', rc, flush=True)
for i, r in enumerate(rc):
    if r:
        e = dict(os.environ); print('shard', i, 'failed; rerun alone', flush=True)
        print(subprocess.run([sys.executable, __file__, 'w', str(i)], env=e).returncode, flush=True)
