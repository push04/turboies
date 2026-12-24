"""Kaggle GPU: label every ESE question crop with topic, subtopic, difficulty, type and concepts (Qwen2.5-VL-7B AWQ via vLLM, one process per GPU).
Writes /kaggle/working/cls_<shard>.jsonl. Nothing is edited here; the labels are merged locally."""
import os, sys, json, re, time, subprocess
from pathlib import Path
DATA = next(q.parent for q in Path('/kaggle/input').rglob('questions.jsonl') if (q.parent / 'taxonomy.json').exists())
OUT = Path('/kaggle/working'); NSHARD = 2; MODEL = 'Qwen/Qwen2.5-VL-7B-Instruct-AWQ'
TAX = json.load(open(DATA / 'taxonomy.json', encoding='utf-8'))
TOP = {t['id']: t for s in TAX for t in s['topics']}
TOPLIST = '\n'.join(f"{s['id']} {s['name']}\n" + '\n'.join(f"  {t['id']} {t['name']}" for t in s['topics']) for s in TAX)
P1 = ("This image is one multiple-choice question from the UPSC Engineering Services (Mechanical) exam. Classify it. Reply with ONE JSON object only, keys: "
      '"topic" (the id of the single best topic from the list below), '
      '"difficulty" (1 very easy recall, 2 easy, 3 medium, 4 hard multi-step, 5 very hard; judge by steps and concepts needed for a prepared student), '
      '"type" (one of: conceptual, numerical, statement, match, assertion, figure), '
      '"steps" (integer, number of calculation or reasoning steps), '
      '"concepts" (list of 1 to 4 short concept names, lower case). Do not solve it.\n\nTopics:\n' + TOPLIST)
def P2(t):
    return ('Same question. Pick the best subtopic of topic "%s" and reply with ONE JSON object only: {"subtopic": id}. Subtopics:\n' % t['name'] + '\n'.join(f"{x['id']} {x['name']}" for x in t['subtopics']))
def js(txt):
    m = re.search(r'\{[\s\S]*\}', txt or '')
    try: return json.loads(m.group(0)) if m else None
    except Exception: return None
def worker(shard):
    os.environ['CUDA_VISIBLE_DEVICES'] = str(shard)
    from PIL import Image
    from vllm import LLM, SamplingParams
    rows = [json.loads(l) for l in open(DATA / 'questions.jsonl', encoding='utf-8') if l.strip()]
    rows = [r for i, r in enumerate(rows) if i % NSHARD == shard]
    outf = OUT / f'cls_{shard}.jsonl'
    done = {json.loads(l)['id'] for l in open(outf, encoding='utf-8')} if outf.exists() else set()
    rows = [r for r in rows if r['id'] not in done]
    print(f'[shard {shard}] {len(rows)} to do', flush=True)
    llm = LLM(model=MODEL, dtype='half', max_model_len=8192, gpu_memory_utilization=0.90, enable_prefix_caching=True, limit_mm_per_prompt={'image': 1}, mm_processor_kwargs={'max_pixels': 1000000})
    sp = SamplingParams(temperature=0.0, max_tokens=300)
    tmpl = '<|im_start|>system\nYou are a mechanical engineering examiner.<|im_end|>\n<|im_start|>user\n<|vision_start|><|image_pad|><|vision_end|>{t}<|im_end|>\n<|im_start|>assistant\n'
    img = lambda r: Image.open(DATA / 'img' / (r['id'] + '.jpg')).convert('RGB')
    def gen(items):
        return [o.outputs[0].text for o in llm.generate([{'prompt': tmpl.format(t=t), 'multi_modal_data': {'image': img(r)}} for r, t in items], sp, use_tqdm=False)]
    B = 48; t0 = time.time()
    with open(outf, 'a', encoding='utf-8') as f:
        for i in range(0, len(rows), B):
            ch = rows[i:i + B]; a = [js(x) or {} for x in gen([(r, P1) for r in ch])]
            tops = [x.get('topic') if x.get('topic') in TOP else None for x in a]
            idx = [k for k, t in enumerate(tops) if t and TOP[t].get('subtopics')]
            b = {}
            if idx:
                for k, x in zip(idx, gen([(ch[k], P2(TOP[tops[k]])) for k in idx])): b[k] = (js(x) or {}).get('subtopic')
            for k, r in enumerate(ch):
                st = b.get(k); ok = tops[k] and st and str(st).startswith(tops[k])
                f.write(json.dumps({'id': r['id'], 'topic': tops[k], 'subtopic': st if ok else None, 'difficulty': a[k].get('difficulty'), 'type': a[k].get('type'), 'steps': a[k].get('steps'), 'concepts': a[k].get('concepts')}, ensure_ascii=False) + '\n')
            f.flush(); print(f'[shard {shard}] {i + len(ch)}/{len(rows)} {time.time() - t0:.0f}s', flush=True)
if __name__ == '__main__':
    if len(sys.argv) > 1: worker(int(sys.argv[1])); sys.exit()
    try: import vllm  # noqa
    except Exception: subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'vllm'], check=False)
    ps = [subprocess.Popen([sys.executable, __file__, str(s)]) for s in range(NSHARD)]
    [p.wait() for p in ps]
