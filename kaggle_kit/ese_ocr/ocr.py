"""GPU re-OCR of scanned GATE ME papers -> /kaggle/working/eseocr/<name>.json (same format as question_bank/gate/ocr*)."""
import os, sys, json, io, subprocess
from pathlib import Path
OUT = Path('/kaggle/working/eseocr'); NS = 2
def run(shard):
    import fitz, numpy as np
    from PIL import Image, ImageOps
    import onnxruntime as ort
    _o = ort.InferenceSession.__init__
    def _p(self, path, sess_options=None, providers=None, provider_options=None, **kw):
        _o(self, path, sess_options=sess_options, providers=[("CUDAExecutionProvider", {"cudnn_conv_algo_search": "DEFAULT"}), "CPUExecutionProvider"], **kw)
    ort.InferenceSession.__init__ = _p
    from rapidocr import RapidOCR, LangRec, ModelType, OCRVersion
    ocr = RapidOCR(params={"Det.ocr_version": OCRVersion.PPOCRV5, "Det.model_type": ModelType.SERVER, "Rec.lang_type": LangRec.LATIN, "Rec.ocr_version": OCRVersion.PPOCRV5, "Rec.model_type": ModelType.MOBILE})
    OUT.mkdir(parents=True, exist_ok=True)
    need = set(x['file'] for x in json.load(open(next(Path('/kaggle/input').rglob('missing.json')))))
    files = sorted(f for f in Path('/kaggle/input').rglob('*.pdf') if f.name in need)[shard::NS]
    for f in files:
        d = fitz.open(f); pages = []; DPI = 300; k = 72 / DPI
        for i, pg in enumerate(d):
            pix = pg.get_pixmap(dpi=DPI); im = Image.open(io.BytesIO(pix.tobytes('png'))).convert('L'); im = ImageOps.autocontrast(im, cutoff=1).convert('RGB')
            res = ocr(np.array(im)); words = []
            if res.boxes is not None:
                for b, t, s in zip(res.boxes, res.txts, res.scores):
                    xs = [float(q[0]) for q in b]; ys = [float(q[1]) for q in b]
                    words.append([min(xs) * k, min(ys) * k, max(xs) * k, max(ys) * k, str(t), float(s)])
            pages.append({'page': i + 1, 'w': pg.rect.width, 'h': pg.rect.height, 'src': 'ocr', 'words': words})
            print(f'[{shard}] {f.stem} p{i + 1}/{len(d)} {len(words)}', flush=True)
        json.dump({'name': f.stem, 'pages': pages}, open(OUT / f'{f.stem}.json', 'w'), ensure_ascii=False)
if len(sys.argv) > 1 and sys.argv[1] == 'w':
    os.environ.setdefault('CUDA_VISIBLE_DEVICES', sys.argv[2]); run(int(sys.argv[2])); sys.exit()
subprocess.run('pip install -q rapidocr onnxruntime-gpu pymupdf 2>&1 | tail -2; pip uninstall -y onnxruntime 2>&1 | tail -1; pip install -q --no-deps --force-reinstall onnxruntime-gpu 2>&1 | tail -1', shell=True)
ps = [subprocess.Popen([sys.executable, __file__, 'w', str(i)]) for i in range(NS)]
rc = [p.wait() for p in ps]; print('rc', rc, flush=True)
for i, r in enumerate(rc):
    if r:
        e = dict(os.environ); e['CUDA_VISIBLE_DEVICES'] = '0'; print('retry', i, subprocess.run([sys.executable, __file__, 'w', str(i)], env=e).returncode, flush=True)
