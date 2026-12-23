# Kaggle vision audit of the ESE question bank (2026-12-23)
Model Qwen2.5-VL-7B (AWQ) re-read every crop (5,375). Compared with stored text. Stored data was NOT changed.
Detail per question: `kaggle_vlm_mismatch.csv` (id, flags, stem similarity, what the model read). Raw output: `question_bank/_kaggle/out3/`.

| Check | Count |
|---|---|
| Crops read | 5,368 (7 unparsable) |
| With any flag | 1,950 |
| Number seen differs from stored number | 168 (all also "not found") |
| Question not found in crop | 433 |
| Other questions visible in the crop | 830 |
| Cut off | 181 |
| Illegible | 175 |
| Stem text differs a lot (similarity < 0.6) | 1,034 |
| Option count differs | about 600 |
| Crops with a figure | 300 |

Verified by eye (4 of 168 number mismatches): the crop really shows a different question than its ID (e.g. ESE-2012-P2-Q005 shows Q2 and Q3). So the 168 are confirmed misaligned crops and the 433 "not found" are the first thing to fix.
"Stem differs" and "options" flags are weaker signals (equations and OCR noise cause many); use them to prioritise review, not as proof.
