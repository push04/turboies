"""Concept-based classification of extracted ESE Mechanical questions.

Assigns one primary syllabus leaf (subject/topic/subtopic), optional secondary
topic tags, question type and a 0-1 confidence. Scoring is driven by the
engineering concepts a question requires (TOPIC_LEXICON) plus the official
subtopic phrases, never by answer keys or guessed text.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from concept_lexicon import TOPIC_LEXICON
except ImportError:  # pragma: no cover - lexicon is generated in Phase 3
    TOPIC_LEXICON = {}

QB = Path("question_bank")
SYLLABUS = json.loads((QB / "syllabus.json").read_text(encoding="utf-8"))

TOPIC_INFO = {}
SUBTOPIC_INFO = {}
PAPER_OF_SUBJECT = {}
for _p in SYLLABUS["papers"]:
    for _s in _p["subjects"]:
        PAPER_OF_SUBJECT[_s["id"]] = _p["id"]
        for _t in _s["topics"]:
            TOPIC_INFO[_t["id"]] = {
                "paper": _p["id"], "subject": _s["id"], "subject_name": _s["name"],
                "topic": _t["id"], "topic_name": _t["name"], "topic_source": _t.get("source"),
            }
            for _st in _t["subtopics"]:
                SUBTOPIC_INFO[_st["id"]] = {
                    **TOPIC_INFO[_t["id"]], "subtopic": _st["id"],
                    "subtopic_name": _st["name"], "subtopic_source": _st.get("source"),
                }
OUT_ID = SYLLABUS["special"][0]["id"]

# Phrases that occur in many topics are weak signals.
PHRASE_DF = {}
for _tid, _phrases in TOPIC_LEXICON.items():
    for _ph in set(_phrases):
        PHRASE_DF[_ph.lower()] = PHRASE_DF.get(_ph.lower(), 0) + 1
N_TOPICS = max(1, len(TOPIC_INFO))


def norm(s: str) -> str:
    s = s.lower().replace("’", "'").replace("‘", "'")
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def compact(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", norm(s))


def leaf_phrases(leaf):
    """Derive concept phrases from an official/added subtopic name."""
    raw = leaf["subtopic_name"]
    parts = re.split(r"[,;/()\-–]|such as|and their| with ", raw)
    out = [raw]
    for p in parts:
        p = p.strip(" .:-")
        if len(p) >= 4:
            out.append(p)
    return [x for x in dict.fromkeys(out) if len(x) >= 4]


SUBTOPIC_PHRASES = {lid: leaf_phrases(info) for lid, info in SUBTOPIC_INFO.items()}
TOPIC_PHRASES = {}
for tid, info in TOPIC_INFO.items():
    ph = list(TOPIC_LEXICON.get(tid, [])) + [info["topic_name"]]
    TOPIC_PHRASES[tid] = [x for x in dict.fromkeys(p.lower().strip() for p in ph) if len(x) >= 3]

# Precompute compact forms once.
TOPIC_COMPACT = {tid: [(p, compact(p)) for p in ph] for tid, ph in TOPIC_PHRASES.items()}
SUB_COMPACT = {lid: [(p, compact(p)) for p in ph] for lid, ph in SUBTOPIC_PHRASES.items()}


def phrase_weight(phrase: str) -> float:
    df = PHRASE_DF.get(phrase.lower(), 1)
    # Specific single-topic phrases carry the most information.
    w = 1.0 + 2.0 / (1.0 + df)
    words = phrase.split()
    if len(words) >= 2:
        w += 0.35 * min(len(words), 4)
    return w


def score_phrases(text_c: str, phrases_compact):
    score = 0.0
    hits = []
    for phrase, pc in phrases_compact:
        if not pc or len(pc) < 3:
            continue
        if pc in text_c:
            w = phrase_weight(phrase)
            score += w
            hits.append(phrase)
    return score, hits


def question_type(stem: str, options: dict) -> str:
    t = norm(stem)
    tc = compact(stem)
    if any(k in t for k in (
        "assertion", "assertion a", "reason r", "both the assertion",
        "assertion and reason", "assertion :", "reason :",
    )) or ("statement i" in t and "statement ii" in t and any(
        k in t for k in ("correct", "true", "false", "both", "neither", "either")
    )):
        return "assertion-reason"
    if any(k in t for k in (
        "match the following", "match list", "match the list", "correct match",
        "match column", "column i", "list i", "list- i", "list-i",
    )):
        return "match"
    # Numerical: computation request plus numeric values in stem/options.
    opt_vals = [compact(v) for v in options.values()]
    num_opts = sum(1 for v in opt_vals if re.search(r"\d", v))
    compute = bool(re.search(
        r"\b(calculate|compute|determine|find|evaluate|obtain|what is the value|"
        r"the value of|how much|how many|ratio of|percentage|per cent|efficiency|"
        r"in mm|in m/s|in kpa|in mpa|in kw|in kg|in rpm|in n|in s|in cm|in kj)\b",
        t,
    ))
    stem_num = bool(re.search(r"\d", t))
    if (compute and stem_num) or (num_opts >= 2 and stem_num and any(
        k in t for k in ("value", "is equal to", "will be", "equals", "amount", "magnitude")
    )):
        return "numerical"
    return "conceptual"


def classify(rec: dict) -> dict:
    stem = rec.get("stem", "")
    opts = rec.get("options", {}) or {}
    full = stem + " " + " ".join(f"{k} {v}" for k, v in opts.items())
    tc = compact(full)
    stem_c = compact(stem)

    topic_scores = {}
    for tid, phrases in TOPIC_COMPACT.items():
        sc, _ = score_phrases(tc, phrases)
        # A stem concept match is stronger than a match only inside options.
        sc_stem, _ = score_phrases(stem_c, phrases)
        topic_scores[tid] = sc + 0.45 * sc_stem

    # Paper prior is a tiny tie-breaker only (older papers have paper-specific subjects).
    paper = rec.get("paper")
    if paper in (1, 2):
        pfx = f"P{paper}-"
        for tid in topic_scores:
            if tid.startswith(pfx):
                topic_scores[tid] += 0.18

    ranked = sorted(topic_scores.items(), key=lambda kv: -kv[1])
    best_tid, best_sc = ranked[0]
    runner_sc = ranked[1][1] if len(ranked) > 1 else 0.0

    # Choose the best subtopic leaf within the winning topic.
    leaves = [lid for lid, info in SUBTOPIC_INFO.items() if info["topic"] == best_tid]
    
    # If no leaf is found (should not happen with good syllabus), fallback
    if not leaves:
        best_leaf = OUT_ID
    else:
        leaf_scores = {}
        for lid in leaves:
            sc, _ = score_phrases(stem_c + " " + tc, SUB_COMPACT[lid])
            # Prefer the official first leaf on ties (stable ID).
            leaf_scores[lid] = sc + (0.03 if SUBTOPIC_INFO[lid]["subtopic_source"] == "official" else 0.0)
        best_leaf = max(leaves, key=lambda lid: (leaf_scores[lid], -int(lid[-2:])))

    secondary = [tid for tid, sc in ranked[1:] if sc >= max(1.2, 0.40 * best_sc)][:3]

    unclear = bool(rec.get("unclear"))
    ext_conf = float(rec.get("extraction_confidence", 0.9))
    margin = best_sc - runner_sc
    # Concept confidence: evidence strength + separation from runner-up.
    conf = 0.52 + 0.055 * min(best_sc, 7.0) + 0.05 * min(margin, 2.0)
    if unclear:
        conf -= 0.16
    conf *= min(1.0, 0.55 + 0.5 * ext_conf)
    conf = max(0.0, min(0.99, round(conf, 3)))

    out_of_syllabus = best_sc < 0.9 or best_leaf == OUT_ID
    if out_of_syllabus:
        best_leaf = OUT_ID
        secondary = []
        conf = min(conf, 0.45)
        reason = "No current ESE 2027 syllabus concept matched; likely old/out-of-syllabus topic"
    else:
        reason = ""
        if conf < 0.75:
            parts = []
            if unclear:
                parts.append("unreadable text flagged [UNCLEAR]")
            if ext_conf < 0.8:
                parts.append(f"low OCR confidence ({ext_conf:.2f})")
            if margin < 0.9:
                parts.append(f"close competing topics ({TOPIC_INFO[best_tid]['topic_name']} vs {TOPIC_INFO[ranked[1][0]]['topic_name']})")
            if best_sc < 2.0:
                parts.append("weak concept evidence")
            reason = "; ".join(parts) or "low classification confidence"

    qtype = question_type(stem, opts)
    
    # Safely get subject/topic ID
    sub_info = SUBTOPIC_INFO.get(best_leaf, {})
    return {
        "primary_subject_id": sub_info.get("subject", "OO"),
        "primary_topic_id": sub_info.get("topic", "OO-S01-T01"),
        "primary_subtopic_id": best_leaf,
        "secondary_tags": secondary,
        "question_type": qtype,
        "classification_confidence": conf,
        "needs_review": conf < 0.75,
        "review_reason": reason,
        "concept_hits": sorted(set(
            p for p, pc in TOPIC_COMPACT[best_tid] if pc in tc
        ))[:12],
    }


def main():
    files = sorted((QB / "papers").glob("*_P*.jsonl"))
    if len(sys.argv) > 1:
        files = [Path(a) for a in sys.argv[1:]]
    for fp in files:
        out = []
        for line in fp.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            rec["tags"] = classify(rec)
            out.append(rec)
        fp.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in out) + "\n", encoding="utf-8")
        rev = sum(1 for r in out if r["tags"]["needs_review"])
        print(f"{fp.name}: {len(out)} questions, {rev} flagged for review")


if __name__ == "__main__":
    main()
