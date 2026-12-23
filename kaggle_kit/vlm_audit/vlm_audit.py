"""Kaggle GPU script: read every question crop with a vision-language model (Qwen2.5-VL-7B AWQ via vLLM, one process per GPU).
Writes /kaggle/working/vlm_<shard>.jsonl  (one JSON line per question: what the model SEES in the crop).
It never edits anything: comparing with the stored text is done locally."""
import os, sys, json, subprocess, time
from pathlib import Path
DATA = next(Path('/kaggle/input').glob('*/questions.jsonl')).parent if list(Path('/kaggle/input').glob('*/questions.jsonl')) else None
if DATA is None:  # dataset mounted one level deeper
    DATA = next(Path('/kaggle/input').rglob('questions.jsonl')).parent
OUT = Path('/kaggle/working'); NSHARD = 2
LIMIT = 96   # per shard; 0 = all (test run first, GPU hours are limited)
MODEL = 'Qwen/Qwen2.5-VL-7B-Instruct-AWQ'
PROMPT = ("This image is a crop from a printed UPSC Engineering Services (Mechanical) exam paper. It should show question number {n}. "
          "Read it exactly as printed. Reply with ONE JSON object and nothing else, with these keys: "
          '"number_seen" (the question number printed at the start of the question this crop mainly shows, integer or null), '
          '"found" (true if question {n} is fully present, else false), '
          '"stem" (the question text, formulas in LaTeX between $...$, keep any statements/lists/matching tables as text), '
          '"options" (object with keys A,B,C,D and their exact text, "" if an option is not visible), '
          '"has_figure" (true if the question includes a diagram, graph, circuit, sketch or table that is an image), '
          '"figure" (one short sentence describing the figure, "" if none), '
          '"other_questions_visible" (true if parts of other numbered questions are also visible), '
          '"cut_off" (true if the question or its options are cut off), "legible" (false if the scan is too poor to read). '
          "Do not solve the question. Do not guess unreadable text; write [?] instead.")

def worker(shard, mode):
    os.environ['CUDA_VISIBLE_DEVICES'] = str(shard)
    from PIL import Image
    rows = [json.loads(l) for l in open(DATA / 'questions.jsonl', encoding='utf-8') if l.strip()]
    rows = [r for i, r in enumerate(rows) if i % NSHARD == shard and (DATA / 'img' / (r['id'] + '.jpg')).exists()]
    outf = OUT / f'vlm_{shard}.jsonl'
    done = {json.loads(l)['id'] for l in open(outf, encoding='utf-8')} if outf.exists() else set()
    rows = [r for r in rows if r['id'] not in done]
    if LIMIT: rows = rows[:LIMIT]
    print(f'[shard {shard}] mode={mode} {len(rows)} to do', flush=True)
    img = lambda r: Image.open(DATA / 'img' / (r['id'] + '.jpg')).convert('RGB')
    if mode == 'vllm':
        from vllm import LLM, SamplingParams
        llm = LLM(model=MODEL, dtype='half', max_model_len=6144, gpu_memory_utilization=0.90, limit_mm_per_prompt={'image': 1}, mm_processor_kwargs={'max_pixels': 1300000, 'min_pixels': 200000})
        sp = SamplingParams(temperature=0.0, max_tokens=900); B = 48
        tmpl = '<|im_start|>system\nYou are a careful OCR assistant.<|im_end|>\n<|im_start|>user\n<|vision_start|><|image_pad|><|vision_end|>{t}<|im_end|>\n<|im_start|>assistant\n'
        def run(chunk):
            reqs = [{'prompt': tmpl.format(t=PROMPT.format(n=r['number'])), 'multi_modal_data': {'image': img(r)}} for r in chunk]
            return [o.outputs[0].text for o in llm.generate(reqs, sp, use_tqdm=False)]
    else:  # transformers, 4-bit
        import torch
        from transformers import Qwen2_5_VLForConditionalGeneration, AutoProcessor, BitsAndBytesConfig
        HF = 'Qwen/Qwen2.5-VL-7B-Instruct'
        model = Qwen2_5_VLForConditionalGeneration.from_pretrained(HF, quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type='nf4', bnb_4bit_compute_dtype=torch.float16), device_map={'': 0}, torch_dtype=torch.float16)
        proc = AutoProcessor.from_pretrained(HF, min_pixels=200000, max_pixels=1000000); proc.tokenizer.padding_side = 'left'; B = 8
        def run(chunk):
            texts = [proc.apply_chat_template([{'role': 'user', 'content': [{'type': 'image'}, {'type': 'text', 'text': PROMPT.format(n=r['number'])}]}], tokenize=False, add_generation_prompt=True) for r in chunk]
            inp = proc(text=texts, images=[img(r) for r in chunk], padding=True, return_tensors='pt').to('cuda')
            with torch.no_grad(): out = model.generate(**inp, max_new_tokens=700, do_sample=False)
            return proc.batch_decode(out[:, inp['input_ids'].shape[1]:], skip_special_tokens=True)
    t0 = time.time()
    with open(outf, 'a', encoding='utf-8') as f:
        for i in range(0, len(rows), B):
            chunk = rows[i:i + B]
            for r, txt in zip(chunk, run(chunk)): f.write(json.dumps({'id': r['id'], 'raw': txt}, ensure_ascii=False) + '\n')
            f.flush(); print(f'[shard {shard}] {i + len(chunk)}/{len(rows)} {time.time() - t0:.0f}s', flush=True)

if len(sys.argv) > 1 and sys.argv[1] == 'worker':
    worker(int(sys.argv[2]), sys.argv[3]); sys.exit()
subprocess.run('pip install -q vllm 2>&1 | tail -2', shell=True)
ok = subprocess.run([sys.executable, '-c', 'import vllm, torch; assert torch.cuda.is_available(); print(vllm.__version__)']).returncode == 0
mode = 'vllm' if ok else 'hf'
if mode == 'hf': subprocess.run('pip install -q -U bitsandbytes accelerate transformers 2>&1 | tail -2', shell=True)
print('MODE', mode, flush=True)
ps = [subprocess.Popen([sys.executable, __file__, 'worker', str(s), mode]) for s in range(NSHARD)]
for p in ps: p.wait()
if mode == 'vllm' and not any((OUT / f'vlm_{s}.jsonl').exists() and (OUT / f'vlm_{s}.jsonl').stat().st_size > 0 for s in range(NSHARD)):
    print('vllm produced nothing; falling back to hf', flush=True)
    subprocess.run('pip install -q -U bitsandbytes accelerate transformers 2>&1 | tail -2', shell=True)
    ps = [subprocess.Popen([sys.executable, __file__, 'worker', str(s), 'hf']) for s in range(NSHARD)]
    for p in ps: p.wait()
print('ALL DONE', [p.returncode for p in ps])
