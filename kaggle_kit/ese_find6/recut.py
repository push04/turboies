"""RE-CUT of flagged ESE crops: stage A (GPU OCR finds question-number positions on the source page, re-cuts the crop), stage B (vision model verifies the new crops).
Kaggle GPU script: read every question crop with a vision-language model (Qwen2.5-VL-7B AWQ via vLLM, one process per GPU).
Writes /kaggle/working/vlm_<shard>.jsonl  (one JSON line per question: what the model SEES in the crop).
It never edits anything: comparing with the stored text is done locally."""
import os, sys, json, subprocess, time
from pathlib import Path
DATA = Path('/kaggle/working/recut')
OUT = Path('/kaggle/working'); NSHARD = 2
LIMIT = 0   # 0 = all questions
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
    outf = OUT / f'vlm_recut_{shard}.jsonl'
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



def stage_cut():
    import fitz
    from PIL import Image
    import io, re, glob
    DPI = 200; K = DPI / 72
    SRC = str(next(Path('/kaggle/input').rglob('pdf'))) + '/'; OUT = '/kaggle/working/recut/'; os.makedirs(OUT + 'img', exist_ok=True)
    miss = json.load(open(next(Path('/kaggle/input').rglob('missing.json'))))
    dumps = {os.path.basename(f)[:-5]: json.load(open(f, encoding='utf-8')) for f in [str(x) for x in Path('/kaggle/input').rglob('eseocr/*.json')]}
    docs = {}; cache = {}
    def page(fn, p):
        key = (fn, p)
        if key in cache: return cache[key]
        d = dumps[fn[:-4]]; pg = next((x for x in d['pages'] if x['page'] == p), None)
        if not pg: return None
        doc = docs.setdefault(fn, fitz.open(SRC + fn)); im = Image.open(io.BytesIO(doc[p - 1].get_pixmap(dpi=DPI).tobytes('png'))).convert('RGB')
        lines = [(w[0] * K, w[1] * K, w[2] * K, w[3] * K, w[4]) for w in pg['words']]
        cache[key] = {'im': im, 'W': im.width, 'H': im.height, 'lines': lines}
        if len(cache) > 60: cache.pop(next(iter(cache)))
        return cache[key]
    def labels(pg, E):
        W = pg['W']; c = []
        for x0, y0, x1, y1, t in pg['lines']:
            m = re.match(r'^\s*(?:Q\s*[.:\-]?\s*)?(\d{1,3})\s*[.):\-]?\s*(\S.*)?$', t)
            if m and int(m.group(1)) in E and (len(t.strip()) < 8 or re.match(r'^\s*(?:Q\s*[.:\-]?\s*)?\d{1,3}\s*[.):\-]', t)):
                c.append({'n': int(m.group(1)), 'col': 0 if x0 < 0.5 * W else 1, 'x0': x0, 'y0': y0, 'y1': y1})
        keep = []
        for col in (0, 1):
            cc = [l for l in c if l['col'] == col]
            if not cc: continue
            xs = sorted(l['x0'] for l in cc); med = xs[len(xs) // 2] if len(xs) > 2 else xs[0]
            keep += [l for l in cc if abs(l['x0'] - med) < 0.10 * W]
        best = {}
        for l in sorted(keep, key=lambda l: (l['col'], l['y0'])): best.setdefault(l['n'], l)
        return sorted(best.values(), key=lambda l: (l['col'], l['y0']))
    def colbox(pg, col):
        W = pg['W']; L = [l for l in pg['lines'] if len(l[4].strip()) > 3 and 0.04 * pg['H'] < l[1] < 0.95 * pg['H']]
        c0 = [l for l in L if (l[0] + l[2]) / 2 < 0.5 * W]; c1 = [l for l in L if (l[0] + l[2]) / 2 >= 0.5 * W]
        if len(c0) < 3 or len(c1) < 3: return (int(0.02 * W), int(0.505 * W)) if col == 0 else (int(0.495 * W), int(0.98 * W))
        r0 = sorted(l[2] for l in c0)[int(0.9 * (len(c0) - 1))]; l1 = sorted(l[0] for l in c1)[int(0.1 * (len(c1) - 1))]; g = (r0 + l1) / 2
        if col == 0: return (max(0, int(min(l[0] for l in c0) - 14)), int(min(max(l[2] for l in c0) + 14, g)))
        return (int(max(min(l[0] for l in c1) - 14, g)), min(W, int(max(l[2] for l in c1) + 14)))
    def body_bottom(pg, col):
        W, H = pg['W'], pg['H']; ys = [l[3] for l in pg['lines'] if (l[0] < 0.5 * W) == (col == 0) and l[3] < 0.955 * H]
        return int(max(ys) + 8) if ys else int(0.95 * H)
    def seg(pg, col, ya, yb):
        a, b = colbox(pg, col); return pg['im'].crop((a, max(int(ya), 0), b, min(int(yb), pg['H'])))
    def top_cont(pg, col, labs):
        H = pg['H']; first = [l for l in labs if l['col'] == col]; yb = first[0]['y0'] - 6 if first else body_bottom(pg, col); top = 0.055 * H
        return seg(pg, col, top, yb) if yb - top > 0.035 * H else None
    ok = 0; status = []; kept = {}
    def kept_labels(fn):
        if fn in kept: return kept[fn]
        npg = len(dumps[fn[:-4]]['pages']); allL = []
        for p in range(1, npg + 1):
            pg = page(fn, p)
            if not pg: continue
            for l in labels(pg, set(range(1, 200))): allL.append((p, l['col'], l['y0'], l['n']))
        allL.sort(); out = []; last = 0
        for p, col, y0, n in allL:
            if last < n <= last + 3 or (not out and n <= 3): out.append((p, col, y0, n)); last = n
        kept[fn] = {x[3]: x for x in out}; return kept[fn]
    DRE = re.compile(r'^\(?[dD]\)?[\s.):]')
    for t in miss:
        fn = t['file']; n = t['number']; res = {'id': t['id'], 'status': 'label_not_found'}
        if fn[:-4] not in dumps: status.append({'id': t['id'], 'status': 'no dump'}); continue
        KL = kept_labels(fn); a = KL.get(n - 1); b = KL.get(n + 1)
        if not a or not b: res['status'] = 'neighbours not located'; status.append(res); continue
        key = lambda p, col, y: (p, col, y)
        ka = key(a[0], a[1], a[2]); kb = key(b[0], b[1], b[2]); span = []
        for p in range(a[0], b[0] + 1):
            pg = page(fn, p)
            if not pg: continue
            for x0, y0, x1, y1, tx in pg['lines']:
                if y0 < 0.05 * pg['H'] or y1 > 0.95 * pg['H'] or len(tx.strip()) < 2: continue
                col = 0 if x0 < 0.5 * pg['W'] else 1
                if ka < key(p, col, y0) < kb: span.append((p, col, y0, y1, x0, tx))
        span.sort()
        di = next((k for k, l in enumerate(span) if DRE.match(l[5])), None)
        if di is None: res['status'] = 'no option d'; status.append(res); continue
        st = di + 1
        while st < len(span) and span[st][4] > span[di][4] + 0.03 * page(fn, span[di][0])['W'] and span[st][1] == span[di][1] and span[st][0] == span[di][0]: st += 1
        lines = span[st:]
        if len(lines) < 3: res['status'] = 'too short'; status.append(res); continue
        groups = []
        for l in lines:
            if groups and groups[-1][0] == (l[0], l[1]): groups[-1][1].append(l)
            else: groups.append([(l[0], l[1]), [l]])
        segs = []
        for (p, col), ls in groups:
            pg = page(fn, p); segs.append(seg(pg, col, min(x[2] for x in ls) - 8, max(x[3] for x in ls) + 8))
        w = max(sg.width for sg in segs); im = Image.new('RGB', (w, sum(sg.height for sg in segs) + 8 * (len(segs) - 1)), 'white'); y = 0
        for sg in segs: im.paste(sg, (0, y)); y += sg.height + 8
        if im.width > 1500: im = im.resize((1500, int(im.height * 1500 / im.width)))
        if im.height > 1100: res['status'] = 'too tall'; status.append(res); continue
        im.save(OUT + 'img/' + t['id'] + '.jpg', quality=88); res = {'id': t['id'], 'status': 'cut', 'h': im.height}; ok += 1; status.append(res)
    with open(OUT + 'recut_stage1_0.jsonl', 'w') as f: f.write('\n'.join(json.dumps(s) for s in status))
    with open(OUT + 'questions.jsonl', 'w') as f: f.write('\n'.join(json.dumps({'id': s['id'], 'number': int(s['id'][-3:])}) for s in status if s['status'] == 'cut'))
    print('cut', ok, 'of', len(miss), flush=True)
    import shutil; shutil.copy(OUT + 'recut_stage1_0.jsonl', '/kaggle/working/recut_stage1_0.jsonl')


if len(sys.argv) > 1 and sys.argv[1] == 'worker':
    worker(int(sys.argv[2]), sys.argv[3]); sys.exit()
subprocess.run('pip install -q pymupdf 2>&1 | tail -1', shell=True)
stage_cut()
subprocess.run('pip install -q vllm 2>&1 | tail -2', shell=True)
ok = subprocess.run([sys.executable, '-c', 'import vllm, torch; assert torch.cuda.is_available(); print(vllm.__version__)']).returncode == 0
mode = 'vllm' if ok else 'hf'
if mode == 'hf': subprocess.run('pip install -q -U bitsandbytes accelerate transformers 2>&1 | tail -2', shell=True)
print('MODE', mode, flush=True)
ps = [subprocess.Popen([sys.executable, __file__, 'worker', str(s), mode]) for s in range(NSHARD)]
for p in ps: p.wait()
print('ALL DONE', [p.returncode for p in ps])
