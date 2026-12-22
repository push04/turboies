"""Phase 1: verify all 44 downloaded PDF covers and write question_bank/manifest.csv."""
import csv
import json
import re
from pathlib import Path
import pymupdf

BASE = Path("ESE_ME_Papers")
OUT = Path("question_bank/manifest.csv")
OCR_JSON = Path("question_bank/cover_ocr.json")

CI = "https://www.careerindia.com/upsc/"
S = "engineering-services-ies-preliminary-mechanical-engineering-question-paper-"
T = "engineering-service-ies-preliminary-mechanical-engineering-paper-ii-question-paper-"

# Source URLs of the actual downloaded files (all official UPSC question papers;
# redistributed by the named host where upsc.gov.in no longer serves the old file).
SOURCES = {}

NEWTONDEN = {
    2000: ("13DXdYwxjZa-Tr3Zp85EgbNSIWbUEU-mS", "1ibYKyTDB_Cpl-xmJBYwz1rARUMATeLGP"),
    2001: ("1n4B7gXeWKrdXMyC6mrWJ7BrQER-QDi0G", "142VQAXsdcn77xy4jasSAbc3jamlQhuAF"),
    2002: ("1so3or6nPPgbcuzoFPx_wt2_sHCt3czY9", "1YuBBWpg2cYWkqSMNbSF53xMgxrhIN7-m"),
    2003: ("1Z5kwGSm625RSi3eCVhe-Z3ag4ML8cEWw", "1LuW8Ed6T5y2rIf-h4kPvzYvQfXXRCWNQ"),
    2004: ("1UnnsvVIsVnFHrX5htCMYwLYUBrQPy6xR", "10h59cQLK4J2CoOy0wkmqpBw9ZgGXnVS4"),
    2005: ("15RGRkedtMexGN-7rT58sPj_3R56v_pV4", "1PIc09ht_wow37K3xrLCNKBwbMU4UBg7N"),
    2006: ("1po8uY2ls-ymiVBj6hf7xvGXgt7VxtElr", "1gdf7UNwChACc61Eg1o3hyafHnLiPMw3L"),
    2007: ("17It37_O_yuzlzFwlGVzVRFwLlWJNH30Z", "1aa2iMIIJRG7F_q941QXgblgSvx90hgjU"),
    2008: ("1fkAO64Yk7H26A7amP1wOOT1sTj1ODCif", "1bch5jMBGmzCsL0Go6q4x-lMxyPIoL01-"),
    2009: ("16EGslx3BvzcRouPwoGg5POmLqNBVMAeo", "10tznbATr-G9capA74UbUQxFyha-gTaTc"),
    2010: ("1MVTcpZonk_taivHXvT3d5_gEoDGXD60S", "1nBQ1CkKaouUtbVHpmRD50eZQ2wscxVW7"),
    2011: ("1f9XUPKDThHEU7Xz8l08uGpWuoSK6Q6tk", "1ovvmtj8R7nyOUX_5bzhtdmutS4aoSzWE"),
    2012: ("1JBzxeevLIluF1WFgcXjJEdbyt20sc5Rj", "1hxUakkCjqLCucvN7IU1jgqgvL6QxCI3A"),
    2013: ("1gPHGW3A6BfpC_CBuv8HR7z5mftvQDHLF", "1p0qdnADZd23MnIrjcGvk67Vd8diQHUM2"),
}
for yr, (id1, id2) in NEWTONDEN.items():
    SOURCES[(yr, 1)] = f"https://drive.google.com/uc?export=download&id={id1} (newtondesk.com listing)"
    SOURCES[(yr, 2)] = f"https://drive.google.com/uc?export=download&id={id2} (newtondesk.com listing)"

SOURCES.update({
    (2014, 1): "https://cdn-images.prepp.in/public/image/ESE_Mechanical_2014_Paper_1_English_07a9c27ecd09872168b15afc0d5c5c7c.pdf",
    (2014, 2): "https://cdn-images.prepp.in/public/image/ESE_Mechanical_2014_Paper_2_English_d870d3bf052130dbee18106fb21d52de.pdf",
    (2015, 1): "https://cdn-images.prepp.in/public/image/ESE_Mechanical_2015_Paper_1_English_c3b6e4cd61091af1fce9b56de8b9be2c.pdf",
    (2015, 2): "https://cdn-images.prepp.in/public/image/ESE_Mechanical_2015_Paper_2_English_982ae5ad425a4102ce4f0e02bd73ceeb.pdf",
    (2016, 1): "https://cdn-images.prepp.in/public/image/ESE_Mechanical_2016_Paper_1_English_dd728280f60bdaa3a8a22efcab570848.pdf",
    (2016, 2): "https://web.archive.org/web/20160910110541id_/http://www.upsc.gov.in/sites/default/files/MECH%20ENGG%20%20PAPER-2A.pdf (official UPSC PDF, saved copy)",
})

NEW = {
    2017: S + "2017-1070", 2018: S + "2018-1084", 2019: S + "2019-1339",
    2020: "engineering-service-ies-preliminary-mechanical-engineering-paper-ii-question-paper-2020-1524",
    2021: S + "2021-1721", 2022: S + "2022-1855", 2023: S + "2023-2170",
    2024: T + "2024-2386", 2025: T + "2025-2621",
    2026: "engineering-service-ies-preliminary-mechanical-engineering-paper-ii-question-paper-2026-2866",
}
for yr, slug in NEW.items():
    SOURCES[(yr, 2)] = CI + slug + ".pdf"

# Manually verified at 300 dpi with src/verify_cover_anomalies.py.
VERIFIED = {
    "ESE_2015_ME_Objective_Paper1.pdf": {
        "year": True,
        "note": "cover OCR at 180 dpi read 2018; 300 dpi read EXAMNATION-201S (=2015) and T.B.C. B-GTD-O-NDA pairs with 2015 P2 B-GTD-O-NDB",
    },
    "ESE_2014_ME_Objective_Paper2.pdf": {
        "paper": True,
        "note": "cover OCR at 180 dpi read Paper--1; 300 dpi read Paper--I1 (=Paper II); T.B.C. B-DMHH-N-NFB differs from P1 NFA",
    },
    "ESE_2009_ME_Objective_Paper2.pdf": {
        "paper": True,
        "note": "300 dpi reads Paper--I1 (=Paper II); T.B.C. O-FTF-J-NFB pairs with 2009 P1 NFA",
    },
    "ESE_2012_ME_Objective_Paper1.pdf": {
        "year": True,
        "note": "enhanced 300 dpi reads 'Eng. Sex. Exam-201a' (=2012); T.B.C. R-FTF-M-NFA",
    },
    "ESE_2012_ME_Objective_Paper2.pdf": {
        "year": True,
        "paper": True,
        "note": "enhanced 300 dpi reads '201a' (=2012) and Paper II; T.B.C. R-FTF-M-NFB",
    },
    "ESE_2016_ME_Objective_Paper2.pdf": {
        "paper": True,
        "note": "180 dpi misread Paper-II as Paper-I; 300 dpi reads Paper-II and Q1 starts with Mechanisms and Machines (distinct from P1)",
    },
    "ESE_2025_ME_Prelims.pdf": {
        "paper": True,
        "note": "official-format Mechanical Prelims booklet, 300 marks/150 items; cover omits explicit Paper-II line",
    },
    "ESE_2005_ME_Objective_Paper1.pdf": {
        "note": "UNRESOLVED: cover reads PAPER-II at 300 dpi (same as P2), but Q1-Q4 are Fluid Mechanics/Thermodynamics (Paper I subjects)",
    },
}


def expected_list():
    rows = []
    for yr in range(2000, 2017):
        for paper in (1, 2):
            rows.append((yr, paper, f"ESE_{yr}_ME_Objective_Paper{paper}.pdf"))
    for yr in range(2017, 2027):
        rows.append((yr, 2, f"ESE_{yr}_ME_Prelims.pdf"))
    return rows


def cover_checks(row, ocr_text):
    """Return (year_ok, branch_ok, type_ok, paper_ok, expected_count, notes)."""
    yr, paper, fn = row
    t = re.sub(r"\s+", " ", ocr_text).lower()
    t_nospace = re.sub(r"[\s\-\u2010-\u2015\uff0d]", "", t)
    notes = []

    # Year: accept direct year or known OCR misreads only if other evidence agrees
    year_ok = str(yr) in t
    if not year_ok:
        # Try common OCR digit confusions (5->8, 6->8, 0->8/6, 3->8)
        yr_re = re.compile(r"20[0-9]{2}")
        candidates = set(yr_re.findall(t))
        confusable = {"0": "08", "1": "17", "3": "8", "5": "8", "6": "8", "8": "0563", "9": "0"}
        fuzzy = any(
            all(ca == cb or cb in confusable.get(ca, "") for ca, cb in zip(str(yr), cand))
            for cand in candidates
        )
        if fuzzy:
            year_ok = True
            notes.append(f"year OCR fuzzy ({','.join(sorted(candidates))}) -> verify at 300 dpi")

    branch_ok = ("mechanical" in t_nospace) or ("mec hanical" in t) or ("mech" in t_nospace)
    # Objective/Prelims indicators ("OBJ" on old covers, "Test Booklet" on newer ones)
    type_ok = any(k in t_nospace for k in ["objective", "preliminary", "prelims", "testbooklet", "omranswersheet", "obj"])
    reject = any(k in t_nospace for k in ["conventional", "descriptive", "generalities", "generala"])

    # Paper number verified from cover
    if yr <= 2016:
        # Covers print "Paper I" / "Paper - I" / "Paper--II" / "Paper-1"
        paper_ok = bool(
            f"paper{paper}" in t_nospace
            or f"paper-{paper}" in t_nospace
            or f"paper--{paper}" in t_nospace
            or (paper == 1 and re.search(r"paper\s*[-–]*\s*i\b", t))
            or (paper == 2 and "paperii" in t_nospace)
        )
    else:
        # 2017-2026 Prelims Paper-II (Mechanical Engineering discipline paper)
        paper_ok = ("paperii" in t_nospace) or ("300" in t_nospace and "150" in t_nospace) or ("mechanical" in t_nospace and "150" in t_nospace)
        if paper_ok and "300" not in t_nospace and "150" not in t_nospace:
            notes.append("Prelims Paper-II inferred from Mechanical Engineering + 150 items")

    m = re.search(r"(\d{2,3})\s*(?:items|questions)", t)
    expected_count = int(m.group(1)) if m else (150 if yr >= 2017 else 120)
    if not m:
        notes.append("count not printed/OCR-unreadable on cover; inferred from exam pattern")
    if reject:
        notes.append("REJECT keyword (conventional/descriptive/GS) found on cover")

    v = VERIFIED.get(fn, {})
    if v.get("year"):
        year_ok = True
    if v.get("paper"):
        paper_ok = True
    if v.get("note"):
        notes.append("300 dpi: " + v["note"])
    return year_ok, branch_ok, type_ok and not reject, paper_ok, expected_count, "; ".join(notes)


def main():
    ocr = {r["file"]: r["cover_ocr"] for r in json.loads(OCR_JSON.read_text(encoding="utf-8"))}
    fields = ["year", "paper", "file", "source_url", "pages", "expected_question_count", "text_or_scanned", "status"]
    rows_out = []
    problems = []
    for row in expected_list():
        yr, paper, fn = row
        path = BASE / str(yr) / fn
        if not path.exists():
            rows_out.append(dict(zip(fields, [yr, paper, fn, SOURCES.get((yr, paper), ""), "", "", "", "MISSING"])))
            problems.append(f"MISSING {fn}")
            continue
        doc = pymupdf.open(str(path))
        pages = len(doc)
        total_chars = sum(len(doc[i].get_text("text").strip()) for i in range(min(pages, 5)))
        text_or_scanned = "text" if total_chars > 500 else "scanned"
        doc.close()
        t = ocr.get(fn, "")
        y_ok, b_ok, ty_ok, p_ok, cnt, notes = cover_checks(row, t)
        ok = y_ok and b_ok and ty_ok and p_ok
        status = "OK" if ok else "NEEDS_REVIEW"
        if notes:
            status += (" | " if ok else "; ") + notes
        rows_out.append(dict(zip(fields, [yr, paper, fn, SOURCES.get((yr, paper), ""), pages, cnt, text_or_scanned, status])))
        if not ok:
            problems.append(f"{fn}: year={y_ok} branch={b_ok} type={ty_ok} paper={p_ok} notes={notes}")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows_out)
    print(f"Wrote {OUT} with {len(rows_out)} rows")
    print(f"OK: {sum(1 for r in rows_out if r['status'].startswith('OK'))}")
    print(f"Flagged: {sum(1 for r in rows_out if r['status'].startswith('NEEDS_REVIEW') or r['status'] == 'MISSING')}")
    for p in problems:
        print(" ", p)


if __name__ == "__main__":
    main()
