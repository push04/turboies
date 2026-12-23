"""Switch OCR to PP-OCRv5 (English) via the new `rapidocr` package, GPU-forced (idempotent). usage: python patch_engine.py <path>"""
import re, sys
p = sys.argv[1]; s = open(p, encoding="utf-8").read()
if "_is_v5" in s: print("already patched"); sys.exit()
i = s.index("def get_ocr():"); j = s.index("\ndef ", i + 5)
new = '''def get_ocr():
    global OCR
    if OCR is None:
        import os
        if os.environ.get("OCR_CUDA") == "1":
            import onnxruntime as ort
            _orig = ort.InferenceSession.__init__

            def _init(self, path, sess_options=None, providers=None, provider_options=None, **kw):
                return _orig(self, path, sess_options=sess_options,
                             providers=["CUDAExecutionProvider", "CPUExecutionProvider"],
                             provider_options=[{"cudnn_conv_algo_search": "DEFAULT"}, {}], **kw)
            ort.InferenceSession.__init__ = _init
        if os.environ.get("OCR_ENGINE", "v5") == "v5":
            from rapidocr import RapidOCR as R2, LangRec, ModelType, OCRVersion
            OCR = R2(params={"Det.ocr_version": OCRVersion.PPOCRV5, "Det.model_type": ModelType.SERVER,
                             "Rec.lang_type": LangRec.LATIN, "Rec.ocr_version": OCRVersion.PPOCRV5,
                             "Rec.model_type": ModelType.MOBILE})
            OCR._is_v5 = True
        else:
            OCR = RapidOCR()
    return OCR

'''
s = s[:i] + new + s[j:]
a = "    result, _ = get_ocr()(np.ascontiguousarray(img))\n    out = []\n    for item in (result or []):\n        box, txt, score = item[0], item[1], float(item[2])\n"
assert s.count(a) == 1
b = '''    eng = get_ocr()
    res = eng(np.ascontiguousarray(img))
    if getattr(eng, "_is_v5", False):
        items = [] if res.boxes is None else [(bx, t, sc) for bx, t, sc in zip(res.boxes, res.txts, res.scores)]
    else:
        items = [(it[0], it[1], float(it[2])) for it in (res[0] or [])]
    out = []
    for box, txt, score in items:
        score = float(score)
'''
s = s.replace(a, b)
open(p, "w", encoding="utf-8").write(s); print("patched", p)
