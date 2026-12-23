import json
import os
import re
import sys
from pathlib import Path

import pymupdf

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path("question_bank/other_exams")
RAW = ROOT / "raw"
OUT = ROOT / "parsed"
OUT.mkdir(parents=True, exist_ok=True)


def read_sidecar(pdf_path):
    p = Path(str(pdf_path) + ".url.txt")
    if not p.exists():
        return {"url": "", "title": ""}
    lines = p.read_text(encoding="utf-8").splitlines()
    url = lines[0].strip() if lines else ""
    title = ""
    for l in lines[1:]:
        if l.lower().startswith("title:"):
            title = l.split(":", 1)[1].strip()
    return {"url": url, "title": title}


def parse_isro_answer_key(pdf_path, exam_name, exam_date, series_default="A"):
    meta = read_sidecar(pdf_path)
    doc = pymupdf.open(pdf_path)
    text = "\n".join(p.get_text() for p in doc)
    doc.close()
    # normalize
    text = text.replace("\u2018", "'").replace("\u2019", "'").replace("\u2013", "-")
    rows = {}
    # pattern across lines: number, key, b,c,d,e
    # handle "71(*) Excluded..." and "82.(*) Excluded..."
    for m in re.finditer(r"(?m)^\s*(\d+)\.?\s*(?:\(\*\))?\s*(?:\(([a-dA-D])\)|Excluded[^\n]*)", text):
        q = int(m.group(1))
        ans = m.group(2).upper() if m.group(2) else "EXCLUDED"
        rows[q] = ans
    # also catch lines where Excluded appears on next line: look for "82.(*)"
    for m in re.finditer(r"(?m)^\s*(\d+)\.?\s*\(\*\)\s*$", text):
        q = int(m.group(1))
        rows.setdefault(q, "EXCLUDED")
    # build mapping table by scanning numeric clusters
    # More robust: parse line tokens
    tokens = []
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        tokens.append(s)
    # Try row parse: "1." "(b)" "40." "18." "9." "3."
    # sometimes split across lines; do a sliding parse over joined text
    flat = " ".join(tokens)
    # match patterns like: 1. (b) 40. 18. 9. 3.
    for m in re.finditer(r"\b(\d{1,2})\.\s*\(([a-dA-D])\)\s*(\d{1,2})\.?\s*(\d{1,2})\.?\s*(\d{1,2})\.?\s*(\d{1,2})\.?\b", flat):
        q = int(m.group(1)); ans=m.group(2).upper(); b,c,d,e = map(int,m.group(3,4,5,6))
        rows[q] = ans
        # store cross-series map inside special structure
    # second pass for excluded rows with 5 numbers
    for m in re.finditer(r"\b(\d{1,2})\.\s*(?:\(\*\))?\s*Excluded\s*for\s*evaluation\s*(\d{1,2})\.?\s*(\d{1,2})\.?\s*(\d{1,2})\.?\s*(\d{1,2})\.?", flat, re.I):
        q = int(m.group(1))
        rows[q] = "EXCLUDED"
    # reconstruct series maps
    series = {"A": {}, "B": {}, "C": {}, "D": {}, "E": {}}
    # Use robust line-based state machine
    # collect all entries as (qA, key, qB,qC,qD,qE)
    entries = []
    # split by rows using regex over flat
    row_re = re.compile(r"\b(\d{1,2})\.\s*(?:(?:\(\*\))?\s*Excluded\s*for\s*(?:evaluation)?|(?:\(([a-dA-D])\)))\s*(\d{1,2})\.?\s*(\d{1,2})\.?\s*(\d{1,2})\.?\s*(\d{1,2})\.?", re.I)
    for m in row_re.finditer(flat):
        qA=int(m.group(1)); ans=(m.group(2).upper() if m.group(2) else "EXCLUDED"); qB,qC,qD,qE=map(int,m.group(3,4,5,6))
        entries.append({"A":qA,"B":qB,"C":qC,"D":qD,"E":qE,"answer":ans})
    # fallback: line-oriented
    if len(entries) < 80:
        entries = []
        # parse by looking at lines in sequence
        lines=[l.strip() for l in text.splitlines() if l.strip()]
        i=0
        while i < len(lines):
            mnum=re.match(r'^(\d{1,2})\.$', lines[i])
            if mnum:
                qA=int(mnum.group(1))
                # next tokens
                rest=[]
                j=i+1
                while j < len(lines) and len(rest) < 10:
                    rest.append(lines[j]); j+=1
                # rest may be: '(b)', '40.', '18.', '9.', '3.' OR 'Excluded','for','35.'...
                blob=' '.join(rest[:8])
                mrow=re.match(r'^(?:\(\*\))?\s*(?:\(([a-dA-D])\)|Excluded\s+for\s+evaluation)\s+(\d{1,2})\.?\s+(\d{1,2})\.?\s+(\d{1,2})\.?\s+(\d{1,2})\.?', blob, re.I)
                if mrow:
                    ans=(mrow.group(1).upper() if mrow.group(1) else 'EXCLUDED')
                    qB,qC,qD,qE=map(int,mrow.group(2,3,4,5))
                    entries.append({"A":qA,"B":qB,"C":qC,"D":qD,"E":qE,"answer":ans})
                    i=j; continue
            i+=1
    for e in entries:
        for s in "ABCDE":
            series[s][str(e[s])] = e["answer"]
    return {
        "exam": exam_name,
        "exam_date": exam_date,
        "source_pdf": str(pdf_path).replace("\\","/"),
        "source_url": meta["url"],
        "source_title": meta["title"],
        "source_type": "official_answer_key_pdf",
        "series": series,
        "entry_count": len(entries),
    }


def parse_isro_question_paper(pdf_path, exam_name, exam_date, series="A"):
    meta = read_sidecar(pdf_path)
    doc = pymupdf.open(pdf_path)
    pages = [p.get_text() for p in doc]
    doc.close()
    full = "\n".join(pages)
    # This ISRO paper is bilingual (Hindi + English) and has formatting noise.
    # We'll extract English question blocks heuristically.
    questions = []
    # split on question numbers like "\n12." or "\n12.\n" at line start
    # Use a tolerant pattern: line starting with number then space and text
    # find all question starts
    # Better: use regex over full text
    # pattern: <num>. <english/hindi text> (a) ... (b) ... (c) ... (d) ...
    # We'll capture blocks starting at newline + number + dot/space
    blocks = re.split(r"\n(?=\d{1,2}\.\s)", full)
    qre = re.compile(r"^(\d{1,2})\.\s*(.*)", re.S)
    optre = re.compile(r"\(([a-d])\)\s*([^\n]+)")
    for b in blocks:
        m = qre.match(b.strip())
        if not m:
            continue
        qn = int(m.group(1))
        if qn < 1 or qn > 100:
            continue
        body = b.strip()
        # extract options (last 4 a-d occurrences)
        opts = {}
        for om in re.finditer(r"(?m)^\(([a-d])\)\s*(.+?)\s*$", body):
            opts[om.group(1).upper()] = om.group(2).strip()
        # also handle options inline
        if len(opts) < 4:
            for om in re.finditer(r"\(([a-d])\)\s*([^\(\n]{1,200})", body):
                k=om.group(1).upper(); v=om.group(2).strip()
                if k not in opts and len(v) > 0:
                    opts[k]=v
        # stem: remove option lines
        stem_lines=[]
        for line in body.splitlines():
            ls=line.strip()
            if re.match(r"^\([a-d]\)\s*", ls):
                continue
            stem_lines.append(ls)
        stem = " ".join(stem_lines)
        stem = re.sub(r"^\d{1,2}\.\s*", "", stem).strip()
        stem = re.sub(r"\s+", " ", stem)
        questions.append({
            "id": f"ISRO-SC-ME-2025-A-Q{qn:02d}",
            "exam": exam_name,
            "exam_date": exam_date,
            "paper": "Written Test",
            "series": series,
            "number": qn,
            "stem": stem[:4000],
            "options": {k: opts.get(k, "") for k in ["A","B","C","D"]},
            "answer": "",
            "answer_source": meta["url"],
            "answer_status": "unverified",
            "source_pdf": str(pdf_path).replace("\\","/"),
            "source_url": meta["url"],
            "source_title": meta["title"],
            "source_type": "official_question_paper_pdf",
            "extraction_method": "pymupdf_text_heuristic_bilingual",
            "needs_review": True,
        })
    # dedupe by number keep longest
    byn={}
    for q in questions:
        n=q["number"]
        if n not in byn or len(q["stem"]) > len(byn[n]["stem"]):
            byn[n]=q
    return [byn[k] for k in sorted(byn)]


def parse_rrb_qmaths(pdf_path):
    meta = read_sidecar(pdf_path)
    doc = pymupdf.open(pdf_path)
    text = "\n".join(p.get_text() for p in doc)
    doc.close()
    # questions like Q.1 ... Ans A. ... B. ... C. ... D. ...
    # correct option marked by green tick in original; in extracted text tick may be lost.
    # But qmaths "official answer key" version may encode answer differently. Let's inspect.
    # fallback: split by Q.<n>
    parts = re.split(r"\n(?=Q\.\d+\s)", text)
    qs=[]
    for part in parts:
        m=re.match(r"Q\.(\d+)\s+(.*)", part, re.S)
        if not m: continue
        qn=int(m.group(1))
        body=m.group(2).strip()
        # split options
        # find Ans marker
        ans=None
        # options A-D
        opts={}
        # patterns like 'A. ...' on lines
        for om in re.finditer(r"(?m)^([A-D])\.\s*(.+)$", body):
            opts[om.group(1)] = om.group(2).strip()
        # answer: sometimes "Ans A. ..." where A is the answer line; in qmaths key PDF the correct option may be indicated by a checkmark char or by being first after Ans. 
        # We'll look for 'Ans' line
        am=re.search(r"(?m)^Ans\s*([A-D])?\s*\.?\s*(.*)$", body)
        if am:
            if am.group(1): ans=am.group(1)
        # stem = body before Ans/options block start
        stem = re.split(r"(?m)^Ans\b", body)[0].strip()
        # clean option fragments from stem
        stem = re.sub(r"(?m)^[A-D]\.\s+.*$", "", stem).strip()
        stem = re.sub(r"\s+", " ", stem)
        qs.append({
            "id": f"RRB-JE-2025-CBT2-ME-EN-Q{qn:03d}",
            "exam": "RRB JE CBT-2 Mechanical Engineering (CEN 05/2025)",
            "exam_date": "2026-07-02",
            "paper": "CBT-2 Shift 1 (09:00-11:00)",
            "series": None,
            "number": qn,
            "stem": stem[:4000],
            "options": {k: opts.get(k,"") for k in ["A","B","C","D"]},
            "answer": ans or "",
            "answer_source": meta["url"],
            "answer_status": "secondary_compiled_from_official_key" if ans else "unverified",
            "source_pdf": str(pdf_path).replace("\\","/"),
            "source_url": meta["url"],
            "source_title": meta["title"],
            "source_type": "compiled_answer_key_pdf_secondary",
            "extraction_method": "pymupdf_text_regex",
            "needs_review": True,
        })
    return qs


def main():
    manifest = []
    # ISRO 2025 answer key
    isro25_key = parse_isro_answer_key(
        RAW/"isro/ISRO_SC_ME_2025_revised_answer_key.pdf",
        "ISRO Scientist/Engineer 'SC' (Mechanical) 2025 (ICRB, Post Code BE002)",
        "2025-10-26")
    (OUT/"isro_sc_me_2025_answer_key.json").write_text(json.dumps(isro25_key, indent=2, ensure_ascii=False), encoding="utf-8")
    print("isro25 key entries", isro25_key["entry_count"])

    # ISRO 2023/held 2024 answer key
    isro23_key = parse_isro_answer_key(
        RAW/"isro/ISRO_SC_ME_2023_held_2024-01-07_answer_key.pdf",
        "ISRO Scientist/Engineer 'SC' (Mechanical) 2023 (held 07.01.2024, Post Code BE002)",
        "2024-01-07")
    (OUT/"isro_sc_me_2023_held_2024_answer_key.json").write_text(json.dumps(isro23_key, indent=2, ensure_ascii=False), encoding="utf-8")
    print("isro23 key entries", isro23_key["entry_count"])

    # ISRO 2025 question paper (series A) + attach answers from series A
    isro25_q = parse_isro_question_paper(
        RAW/"isro/ISRO_SC_ME_2025_question_paper.pdf",
        "ISRO Scientist/Engineer 'SC' (Mechanical) 2025 (ICRB, Post Code BE002)",
        "2025-10-26", series="A")
    ansA = isro25_key["series"].get("A", {})
    for q in isro25_q:
        a = ansA.get(str(q["number"]))
        if a:
            q["answer"] = a
            q["answer_status"] = "official" if a != "EXCLUDED" else "excluded"
            q["needs_review"] = False if len(q["options"].get("A",""))>0 else True
    (OUT/"isro_sc_me_2025_questions.json").write_text(json.dumps(isro25_q, indent=2, ensure_ascii=False), encoding="utf-8")
    print("isro25 questions", len(isro25_q), "with answers", sum(1 for q in isro25_q if q['answer']))

    # RRB
    rrb = parse_rrb_qmaths(RAW/"rrb/RRB_JE_2025_CBT2_Mechanical_EN_Official_Answer_Key.pdf")
    (OUT/"rrb_je_2025_cbt2_mechanical_en_qmaths.json").write_text(json.dumps(rrb, indent=2, ensure_ascii=False), encoding="utf-8")
    print("rrb questions", len(rrb), "with ans", sum(1 for q in rrb if q['answer']))

    manifest = [
        {"exam":"ISRO Scientist/Engineer SC Mechanical 2025","date":"2025-10-26","kind":"question_paper+answer_key","files":["parsed/isro_sc_me_2025_questions.json","parsed/isro_sc_me_2025_answer_key.json"],"source":"https://www.isro.gov.in/ICRB_Recruitment13.html","official":True},
        {"exam":"ISRO Scientist/Engineer SC Mechanical 2023 (held 2024-01-07)","date":"2024-01-07","kind":"answer_key_only","files":["parsed/isro_sc_me_2023_held_2024_answer_key.json"],"source":"https://www.isro.gov.in/ICRB_Recruitment9.html","official":True},
        {"exam":"RRB JE CBT-2 Mechanical (CEN 05/2025)","date":"2026-07-02","kind":"question_paper+answer_key_compiled","files":["parsed/rrb_je_2025_cbt2_mechanical_en_qmaths.json"],"source":"https://cdn.qmaths.in/pdfs/rrb-je-2025-cbt2/official/v1/RRB-JE-2025-CBT2-Mechanical-EN-Official-Answer-Key.pdf","official":False,"note":"Compiled by qmaths from official RRB response sheet/answer key; verify before high-stakes use."},
    ]
    (ROOT/"manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print("manifest written")

if __name__ == "__main__":
    main()
