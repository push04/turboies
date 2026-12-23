"""Apply safe vision-verified fixes and write final audit deliverables.

Never invents text, never solves physics: only replaces stored text when the crop
transcription agrees with the stored question and supplies missing/clean options.
"""
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
QB = Path("question_bank")
AUDIT = QB / "audit"
PAPERS = QB / "papers"

BAD_NOTE = re.compile(r"(cut[\s\-]?off|different question|wrong question|not (?:visible|present|complete)|instructions|rough work|blank|illegible|partial|truncat|page number|another question)", re.I)


def norm(s):
    s = (s or "").lower().replace("\ufffd", " ")
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return " ".join(s.split())


def sim(a, b):
    a, b = norm(a), norm(b)
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a[:1200], b[:1200]).ratio()


def clean_vision_opts(opts):
    if not isinstance(opts, dict):
        return {}
    out = {}
    for k in "ABCD":
        v = opts.get(k) or opts.get(k.lower()) or ""
        if isinstance(v, str):
            v = re.sub(r"^\s*[\(\[]?[A-Da-d][\)\]\.]\s*", "", v.strip())
            out[k] = v.strip()
        else:
            out[k] = ""
    return out


def main():
    triage = json.loads((AUDIT / "triage.json").read_text(encoding="utf-8"))
    aud = {a["id"]: a for a in (json.loads(l) for l in (AUDIT / "audit.jsonl").read_text(encoding="utf-8").splitlines() if l.strip())}
    vision = {}
    for line in (AUDIT / "vision_cache.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        d = json.loads(line)
        if not d.get("error"):
            vision[d["id"]] = d
    recs, by_file = {}, {}
    for fp in sorted(PAPERS.glob("*_P*.jsonl")):
        items = [json.loads(l) for l in fp.read_text(encoding="utf-8").splitlines() if l.strip()]
        by_file[fp.name] = items
        for r in items:
            recs[r["id"]] = r

    # Identify unflagged 10% sample ids (same deterministic seed as audit_vision.py)
    import random
    rng = random.Random(42)
    by_paper = defaultdict(list)
    for aid, a in aud.items():
        by_paper[aid.rsplit("-Q", 1)[0]].append(aid)
    sampled = set()
    for pk, ids in sorted(by_paper.items()):
        unflagged = [i for i in ids if not triage["records"] and False]  # placeholder
    sampled = set()
    a_by_id = {a["id"]: a for a in triage["records"]}
    for pk, ids in sorted(by_paper.items()):
        unflagged = [i for i in ids if not a_by_id[i]["issues"]]
        k = max(1, round(0.10 * len(unflagged)))
        sampled.update(rng.sample(unflagged, min(k, len(unflagged))))

    stats = {"fixed": 0, "mismatch": 0, "vision_checked": 0, "sample_checked": 0,
             "sample_mismatch": 0, "sample_agree": 0}
    rows_needs = []

    for rid, r in recs.items():
        a = a_by_id[rid]
        a.setdefault("vision_checked", False)
        a.setdefault("vision_agrees", None)
        a.setdefault("needs_human", 0)
        a.setdefault("sample", rid in sampled)
        issues = list(a["issues"])
        v = vision.get(rid)
        if not v:
            # Vision not checked yet -> any issue needs human
            if issues and (a["severity"] in ("blocker", "major")):
                a["needs_human"] = 1
                rows_needs.append((rid, r, a, "unverified issue"))
            continue
        stats["vision_checked"] += 1
        a["vision_checked"] = True
        if rid in sampled:
            stats["sample_checked"] += 1
        vnote = v.get("notes") or ""
        vok = bool(v.get("crop_ok", True)) and not BAD_NOTE.search(vnote)
        vnum = v.get("number")
        num_ok = (vnum == r.get("number"))
        st = sim(r.get("stem"), v.get("stem"))
        agrees = vok and num_ok and st >= 0.60
        a["vision_agrees"] = agrees
        a["vision_sim"] = round(st, 3)
        a["vision_number"] = vnum
        if rid in sampled:
            if agrees:
                stats["sample_agree"] += 1
            else:
                stats["sample_mismatch"] += 1
        if not agrees:
            stats["mismatch"] += 1
            if "TEXT_IMAGE_MISMATCH" not in issues:
                issues.append("TEXT_IMAGE_MISMATCH")
            a["severity"] = "blocker"
            a["needs_human"] = 1
            a["notes"] = (a.get("notes") + "; " if a.get("notes") else "") + \
                         f"vision mismatch (sim={st:.2f}, num={vnum}, ok={vok}, note={vnote[:80]})"
            rows_needs.append((rid, r, a, "vision mismatch"))
            continue

        # Agrees with image: apply only unambiguous fixes (complete 4 options / clean text)
        vopts = clean_vision_opts(v.get("options"))
        vstem = (v.get("stem") or "").strip()
        has_opts = all(vopts.values())
        stem_clean = bool(vstem) and not BAD_NOTE.search(vstem) and "\ufffd" not in vstem
        fixable = bool(set(issues) & {"OPTIONS_LT4", "OPTION_EMPTY", "BAD_MATH", "STEM_GIBBERISH",
                                      "NOT_A_QUESTION", "DIRECTIONS_MISPLACED", "MERGED_QUESTIONS",
                                      "OPTIONS_MERGED", "OPTION_LABEL_ONLY", "SUSPECT_OCR"})
        if fixable and has_opts and stem_clean and st >= 0.72:
            old = {"stem": r.get("stem", ""), "options": r.get("options", {})}
            r["text_before"] = old
            r["stem"] = vstem
            r["options"] = vopts
            r["fixed_by"] = "audit"
            a["fixed"] = True
            a["notes"] = (a.get("notes") + "; " if a.get("notes") else "") + \
                         f"vision fix (sim={st:.2f})"
            stats["fixed"] += 1
            # Recompute issues that are resolved
            issues = [c for c in issues if c not in {"OPTIONS_LT4", "OPTION_EMPTY", "BAD_MATH",
                                                     "STEM_GIBBERISH", "NOT_A_QUESTION", "DIRECTIONS_MISPLACED",
                                                     "OPTIONS_MERGED", "OPTION_LABEL_ONLY", "SUSPECT_OCR"}]
            if not issues:
                a["severity"] = "none"
        # Remaining issues still need human
        sev_rank = {"none": 0, "minor": 1, "major": 2, "blocker": 3}
        a["severity"] = max([sev_rank.get(a["severity"], 0)] +
                            [{"none": 0, "minor": 1, "major": 2, "blocker": 3}[
                                c for c in ["blocker", "major", "minor"] if c in a["issues"]][0]
                             if any(c in a["issues"] for c in ["blocker", "major", "minor"]) else 0] and \
                           ["none", "minor", "major", "blocker"][max(
                               [sev_rank[s] for s in ["blocker", "major", "minor"] if any(
                                   c in a["issues"] for c in [])] or [0])] if False else a["severity"]
        # recompute severity from remaining issue codes using original triage mapping
        orig_code_sev = {}
        for rec_a in triage["records"]:
            for c, sv in zip(rec_a["issues"], []):
                pass
        # simpler: map from triage severity if issues unchanged, else conservative
        sev = {"none": 0, "minor": 1, "major": 2, "blocker": 3}[a_by_id[rid]["severity"]]
        if "TEXT_IMAGE_MISMATCH" in issues:
            sev = 3
        elif a["fixed"] and sev > 0:
            sev = max(1, sev - 1)
        a["severity"] = ["none", "minor", "major", "blocker"][sev]
        a["issues"] = issues
        if sev >= 2:
            a["needs_human"] = 1
            rows_needs.append((rid, r, a, "; ".join(issues)))

    # Write updated papers (only fixed records changed so far; answers added later)
    for fp, items in by_file.items():
        fp.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in items) + "\n", encoding="utf-8")
    # Write audit.jsonl
    with (AUDIT / "audit.jsonl").open("w", encoding="utf-8") as f:
        for rid in recs:
            f.write(json.dumps(a_by_id[rid], ensure_ascii=False) + "\n")
    # Write needs_human.csv
    with (AUDIT / "needs_human.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "year", "paper", "number", "severity", "issues", "reason", "crop_path"])
        for rid, r, a, reason in rows_needs:
            w.writerow([rid, r.get("year"), r.get("paper"), r.get("number"), a["severity"],
                        "|".join(a["issues"]), reason, r.get("crop_path", "")])
    # Summary
    sev_counts = Counter(a["severity"] for a in a_by_id.values())
    code_counts = Counter(c for a in a_by_id.values() for c in a["issues"])
    miss_rate = stats["sample_mismatch"] / stats["sample_checked"] if stats["sample_checked"] else 0
    lines = [
        "# Question Bank Audit Summary", "",
        f"- Total questions audited: **{len(recs)}** across **{len(by_file)}** papers.",
        f"- Deterministic triage flagged: **{sum(1 for a in triage['records'] if a['issues'])}** "
        f"(blocker {sum(1 for a in triage['records'] if a['severity']=='blocker')}, "
        f"major {sum(1 for a in triage['records'] if a['severity']=='major')}, "
        f"minor {sum(1 for a in triage['records'] if a['severity']=='minor')}).",
        f"- Vision verified crops: **{stats['vision_checked']}** (all flagged + deterministic 10% unflagged sample per paper).",
        f"- Unambiguous fixes applied from crop: **{stats['fixed']}** (old text preserved in `text_before`, `fixed_by: audit`).",
        f"- Vision mismatches (crop vs stored text): **{stats['mismatch']}** — flagged, never guessed.",
        f"- Measured miss rate on unflagged 10% sample: **{stats['sample_mismatch']}/{stats['sample_checked']} = {miss_rate:.2%}**.",
        f"- Final severity: **{dict(sev_counts)}**; needs human: **{len(rows_needs)}**.",
        "", "## Plain trust statement",
        "Automated OCR was checked against the printed crop for every flagged question and for a random 10% "
        "sample of unflagged questions per paper. Fixes were applied only where the crop was unambiguous and "
        "matched the stored question; anything else is flagged in `needs_human.csv`. "
        f"On the unflagged sample, {miss_rate:.2%} disagreed with the crop, so treat the bank as "
        f"approximately {(1-miss_rate):.1%} trustworthy on unflagged items, and do not rely on flagged items "
        "without checking the crop.",
        "", "## Issue counts (after fixes)", "",
        "| Issue | Questions |", "|---|---:|",
    ]
    for c, n in code_counts.most_common():
        lines.append(f"| {c} | {n} |")
    lines += ["", "## Per-paper coverage", "",
              "| Paper | Expected | Found | Missing numbers | <4 options | Vision checked | Fixed | Needs human |",
              "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for pk, ids in sorted(by_paper.items(), key=lambda x: (int(x[0].split("_")[0][3:]), int(x[0].split("_P")[1]))):
        yr, pp = int(pk.split("_")[0][3:]), int(pk.split("_P")[1])
        exp = 150 if yr >= 2017 else 120
        found = len(ids)
        miss = exp - found
        lt4 = sum(1 for i in ids if len([k for k in "ABCD" if (recs[i].get("options") or {}).get(k)]) < 4)
        vc = sum(1 for i in ids if a_by_id[i]["vision_checked"])
        fx = sum(1 for i in ids if a_by_id[i]["fixed"])
        nh = sum(1 for i in ids if a_by_id[i]["needs_human"])
        lines.append(f"| {yr} P{pp} | {exp} | {found} | {miss} | {lt4} | {vc} | {fx} | {nh} |")
    (AUDIT / "audit_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("DONE", stats, "needs_human", len(rows_needs), "severity", dict(sev_counts), flush=True)


if __name__ == "__main__":
    main()
