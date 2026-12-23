"""Read the cover pages of every ESE question paper: which booklet series (A/B/C/D) is printed. Writes /kaggle/working/covers.jsonl. Never edits anything."""
import os, sys, json, io, subprocess, time
from pathlib import Path
subprocess.run('pip install -q vllm pymupdf 2>&1 | tail -1', shell=True)
import fitz
from PIL import Image
from vllm import LLM, SamplingParams
SRC = next(Path('/kaggle/input').rglob('targets.json')).parent
llm = LLM(model='Qwen/Qwen2.5-VL-7B-Instruct-AWQ', dtype='half', max_model_len=6144, gpu_memory_utilization=0.90, limit_mm_per_prompt={'image': 1}, mm_processor_kwargs={'max_pixels': 1300000, 'min_pixels': 200000})
P = ("This is a page of an official UPSC Engineering Services Examination question booklet. Read exactly what is printed. Reply with ONE JSON object and nothing else with these keys: "
     '"series" (the booklet series or set letter printed on the page, one of A, B, C, D, or null if none is printed), "series_text" (the exact printed words around it, e.g. the label), '
     '"paper_title" (the printed paper or subject title), "is_cover" (true if this is the front cover or instruction page), "booklet_code" (any printed code like Q-xxx, or null). Do not guess; use null when nothing is printed.')
tmpl = '<|im_start|>system\nYou are a careful OCR assistant.<|im_end|>\n<|im_start|>user\n<|vision_start|><|image_pad|><|vision_end|>{t}<|im_end|>\n<|im_start|>assistant\n'
sp = SamplingParams(temperature=0.0, max_tokens=300)
jobs = []
for f in sorted((SRC / 'pdf').glob('*.pdf')):
    n = len(fitz.open(f)); jobs += [(f, p) for p in range(min(2, n))]
    if n > 3: jobs += [(f, n - 1)]
out = open('/kaggle/working/covers.jsonl', 'w'); t0 = time.time(); B = 16
for i in range(0, len(jobs), B):
    ch = jobs[i:i + B]; reqs = []
    for f, p in ch:
        pix = fitz.open(f)[p].get_pixmap(dpi=130); im = Image.open(io.BytesIO(pix.tobytes('png'))).convert('RGB'); reqs.append({'prompt': tmpl.format(t=P), 'multi_modal_data': {'image': im}})
    for (f, p), o in zip(ch, llm.generate(reqs, sp, use_tqdm=False)): out.write(json.dumps({'file': f.name, 'page': p + 1, 'raw': o.outputs[0].text}, ensure_ascii=False) + '\n')
    out.flush(); print(f'[covers] {i + len(ch)}/{len(jobs)} {time.time() - t0:.0f}s', flush=True)
print('ALL DONE', flush=True)
