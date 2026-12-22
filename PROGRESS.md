# PROGRESS.md

## Status
- [x] Workspace inspected
- [x] Phase 1: Download and verify (44 PDFs; 37 OK, 7 flagged for unreadable cover year / cover misprint)
- [x] Phase 2: Build syllabus tree (approved)
- [x] Phase 3: Pilot (2026 + one scanned pre-2010; re-running with fixed crop logic)
- [ ] Phase 4: Extract all papers
- [ ] Phase 5: Classify (concept lexicon initialized)
- [ ] Phase 6: Check
- [ ] Phase 7: Answer keys (UPSC official where available; record source + verified flag per answer)
- [ ] Phase 8: Human review of [UNCLEAR]/low-confidence questions (side-by-side with crop image)
- [ ] Phase 9: Supabase-ready export (CSV/SQL seed: questions, taxonomy, tags, image paths)
- [ ] Phase 10: Practice app (private GitHub repo, Supabase, Vercel): adaptive practice, spaced repetition, analytics
- [ ] Phase 11: AI layer (explanations grounded on verified keys, similar-question search via pgvector, weakness diagnosis, mains answer grading)

## Notes
- Started: 2026-12-22 (session)
- Working rules: save progress after every paper; commit after each phase.
- Official syllabus source: `https://upsc.gov.in/uploads/2026/09/Notif-ESEP-2027-Engl-160926.pdf`
  (the `sites/default/files` form returns 404). Local copy: `ESE_ME_Papers/Notif-ESEP-2027-Engl-160926.pdf`.
- Source PDFs and large generated PNGs are kept on disk but excluded from git via `.gitignore`; all source URLs are in `question_bank/manifest.csv`.

## Phase 1 log
- 44 expected objective/prelims PDFs present: 2000–2016 Paper I/II, 2017–2026 Prelims Paper II.
- Sources: CareerIndia (2017–2026), NewtonDesk Drive IDs (2000–2013), prepp.in (2014–2016 P1/P2 except 2016 P2), official UPSC PDF via web.archive.org for 2016 P2 (SHA-256 identical to NewtonDesk copy).
- Every cover was OCRed; 300 dpi + enhanced preprocessing resolved most low-confidence reads.
- 2016 P1/P2 verified distinct by first-page content (P1 Fluid/Thermodynamics, P2 Mechanisms/Machines).
- 7 flagged covers (kept `NEEDS_REVIEW` rather than guessed):
  - 2005 P1: cover prints PAPER-II, but Q1–Q4 are Fluid Mechanics/Thermodynamics (Paper I).
  - 2009 P1/P2, 2010 P2, 2011 P1/P2, 2013 P2: year line is faded/unreadable even after 300 dpi enhancement; branch, objective type, paper number and paired T.B.C. codes are legible.
- No papers are missing or from the wrong branch/type.

## Phase 2 log
- Official ESE 2027 notification, Mechanical Engineering syllabus on pages 45–46.
- `question_bank/syllabus.json`: 2 papers, 12 subjects, 110 topics, 504 subtopic leaves (357 marked `added`).
- All official subject/topic phrases matched the PDF text layer. Full tree: `question_bank/syllabus_tree.md`.
- Approved by user.

## Phase 3 log
- 2000 P1 pilot: 120/120 after fixing gutter detection (x-coverage gap instead of centre histogram). Left as is per user.
- 2026 P2 pilot: first run 136/150 (14 missing, 23 without 4 options); re-run with gutter fix in progress.

## App plan (decided)
- Private GitHub repo, personal use only; PDFs stay out of git.
- Every question keeps its whole-question crop image (crops/) and figure crops (figures/); the app must show the crop beside the text because stems may depend on figures/diagrams. Images go to Supabase Storage.
- Answers are never guessed: AI explanations only use verified keys.

## Phase 4 log
- (pending)

## Phase 5 log
- (pending)

## Phase 6 log
- (pending)

## PAUSED 2026-12-22 16:21 (user paused all local processing; moving OCR to Google Colab)
- Local jobs suspended (not killed): run_range_b.py (2026 P2 in progress), a test of the 2010 P2 column-split fix (labelled year 1998; delete papers/1998_P2.jsonl, crops/ESE-1998-*, figures/ESE-1998-* after reading result).
- Saved question counts: 2000_P1=120, 2000_P2=120, 2001_P1=120, 2001_P2=119, 2002_P1=120, 2002_P2=119, 2003_P1=119, 2003_P2=119, 2004_P1=120, 2004_P2=119, 2005_P1=120, 2005_P2=120, 2006_P1=120, 2006_P2=120, 2007_P1=120, 2007_P2=120, 2008_P1=120, 2008_P2=119, 2009_P1=120, 2010_P1=81, 2010_P2=12, 2011_P1=9, 2011_P2=92, 2026_P2=138
- Complete & trusted: 2000-2008 (some 119/120), 2009 P1. Needs redo with new code: 2009 P2, 2010 P1/P2, 2011 P1/P2 (old two-column scan bug), 2026 P2.
- Code fixes made this session in src/extract_paper.py: gutter detection by x-coverage; skip cover/instruction pages; infer missed question numbers after option D; per-column OCR split at the vertical rule (find_gutter) for tight-gutter scans.
- src/run_all.py = batch+report+classify (ascending), src/run_range_b.py = 2017-2026 descending, src/status.py = status report.
- Colab: .mcp.json written (colab-mcp via uvx); uv install was pending; user must restart Claude Code, open a Colab notebook with GPU, then say 'colab ready'.

## Colab status (2026-12-22 evening)
- Colab T4 run worked (~3.6 min/paper, 2010 P2: 109/120 vs 12 before column fix) but the Colab runtime was reset (idle/reconnect) and the batch was lost. Nothing from it reached the laptop.
- Recovery kit: colab_kit/ (extract_paper.py with GPU patch, jobs.json = 24 scanned papers, RUN_IN_COLAB.py = one cell). Upload the two files to /content, paste the cell, keep the tab open. Zips land in Downloads every 5 min.
- Laptop watcher: python src/merge_colab.py merges colab_part_*.zip into question_bank/ and runs classify at ALL DONE.
- Local OCR is paused by user instruction (only restart if user says so).
- Remaining known quality issue: scanned papers still lose ~10-20% of questions (e.g. 2009 P2 95/120, 2010 P2 109/120); diagnose after the bulk run.

---
# PLATFORM PLAN (v2) — personal ESE 2028 Mechanical prep app
Owner: single user (private). Target exam: **UPSC ESE 2028** (prelims expected ~early 2028; verify on upsc.gov.in when the 2028 notification is out). Syllabus source for now: ESE 2027 notification (same structure expected; re-diff on release).

## 0. Exam facts the app is built around (verify each against the notification)
- Stages: Prelims 500 marks → Mains 600 (conventional/descriptive) → Interview/Personality Test 200. Final rank = Mains + Interview; Prelims only qualifies.
- Prelims = Paper I (General Studies & Engineering Aptitude) + Paper II (Mechanical, objective). Negative marking applies in objective papers (confirm exact penalty in the notification before coding the mock-test scorer).
- Our question bank covers **Paper II (Mechanical) objective** 2000–2026 (+ older Paper I/II ME objective). **Not covered yet:** GS & Engineering Aptitude (Paper I), Mains conventional papers, interview material. These are separate data tasks (Phase 12–14).

## 1. Learning-science principles to follow (design rules)
1. Retrieval practice beats re-reading: default mode is answering questions, not reading notes.
2. Spaced repetition with a modern scheduler: use **FSRS** (open source; `py-fsrs`, `ts-fsrs`, `fsrs-rs`; target retention is a setting, tune ~0.85–0.90 for exam prep, higher near exam) instead of fixed-interval schemes.
3. Interleaving: mix topics in practice sets once a topic reaches a baseline; blocked practice only for first exposure.
4. Error log + root-cause tagging: every wrong answer gets a cause (concept gap / formula recall / calculation slip / misread / guess / time) — drives targeted remediation.
5. Calibration: record confidence (sure/unsure/guess) per attempt; track overconfidence; guesses must be tracked because of negative marking.
6. Timed practice mirrors the real exam (time per question, negative marking), increasing in realism toward the exam.
7. Previous-year questions (PYQ) are the highest-yield asset: weight topics by frequency and recency, and surface "same concept asked again" clusters.

## 2. Feature catalogue (tiers)
### Tier A — MVP (must have)
- Browse/search PYQs by year, paper, subject, topic, subtopic; every question shows **text + its original crop image** (diagrams/tables/equations never lost); report-bad-OCR button.
- Practice engine: topic drill, mixed set, random, "my weak topics", "unattempted", "bookmarked".
- Attempt tracking: chosen option, time taken, confidence, correct/incorrect (after answer keys exist), notes.
- Answer keys with provenance (official UPSC key / coaching key / self-verified) and a `verified` flag. **No answer is shown as authoritative unless verified.**
- Dashboards: accuracy by subject/topic/subtopic, time per question, trend over weeks, weak-topic heatmap.
- Spaced-repetition queue (FSRS) for missed/flagged questions and formula cards.
### Tier B — Exam-focused
- **Mock test engine**: timed 120/150-question papers built from PYQs by real blueprint, negative-marking scorer, section-wise analysis, review mode, per-question time bands, "guess strategy" analytics (when attempting a guess was +/- EV).
- **Topic weightage analytics**: question count per topic/subtopic per year (2000–2026), trend lines, "high-yield / frequently repeated / recently rising" lists, and a **priority score** = frequency × recency × your weakness.
- **Repeat-concept clustering** (embeddings): group near-duplicate/variant questions across years; "you have seen this 4 times".
- **Study planner** to Feb 2028: backward-planned weekly targets from syllabus size × your measured pace; auto-reschedules missed days; revision cycles (1st pass → 2nd → 3rd revision → mock phase).
- Rank/cutoff estimator: map mock scores to historical prelims cutoffs once the user supplies/collects official cutoff data (do not invent numbers).
### Tier C — AI tutor (Claude + Gemini)
- **Grounded explanation per question** (Claude): step-by-step, uses the verified answer key, states assumptions, cites related PYQs; cached in DB so each question is paid for once.
- **Numerical verification**: for calculation questions, generate and run Python/SymPy check and store the checked result; flag disagreement with the key instead of hiding it.
- **Ask-AI doubt box**: RAG over (a) question bank, (b) your notes, (c) formula sheets; answers cite their sources; refuses to invent facts not in sources and says "not sure".
- **Socratic mode**: hint ladder (nudge → formula → first step → full solution) so you attempt before seeing the answer.
- **Distractor analysis**: why each wrong option is tempting (common mistakes), added to the error log.
- **Concept notes + formula cards auto-generated per subtopic** from PYQ coverage (only concepts that were actually asked), reviewed by you before entering SRS.
### Tier D — Gemini audio (user will add a Gemini API key)
- **Audio explanations** via Gemini text-to-speech (single/multi-speaker): per-question explanation, "2-minute revision" per subtopic, daily revision podcast of your weak topics; stored in Supabase Storage (private bucket) and cached.
- **Voice doubt-solving** via Gemini Live API (real-time voice in/out) for commute/walk revision; transcripts saved to the doubt log.
- Model IDs change often (preview vs GA): keep model names in config, check ai.google.dev docs at build time, never hard-code.
### Tier E — Mains and interview (later phases)
- Mains answer-writing practice: topic-wise conventional questions, timer, upload handwritten answer (photo) → OCR → rubric-based AI feedback (concept coverage, diagram/units, structure); stored model answers; improvement tracking. Needs conventional PYQs (separate data collection).
- GS & Engineering Aptitude (Paper I) module: syllabus tree + question bank (separate source).
- Interview prep: DAF-based question bank, mock interview via voice, current-affairs-for-engineers notes.
### Tier F — Quality of life
- PWA/offline mode for question sets; dark mode; keyboard-first practice; image zoom for diagrams; weekly auto-report (what to fix next week); export (CSV/Anki); daily streak kept low-key (no gimmicks).

## 3. Architecture and best practices
- **Stack:** Supabase (Postgres + Auth + Storage + Edge Functions), Next.js/React on Vercel, Python scripts for pipelines.
- **Auth/RLS:** RLS enabled on every table; question bank read-only to authenticated user; attempts/notes/doubts/SRS rows scoped by `auth.uid()`. Policies cost per access, so index the user_id columns. Complex logic stays in server code, not RLS. Never expose the `service_role` key to the browser.
- **Storage:** private buckets; crops/figures/audio served by **signed URLs** minted server-side; user-id path prefixes. Public buckets bypass policies, so avoid them.
- **Vectors:** pgvector for similar-question search; hybrid search = full-text + vector merged with Reciprocal Rank Fusion; consider `halfvec` to cut storage; embeddings computed once in a batch script.
- **AI keys & cost control:** all LLM/Gemini calls server-side (Edge Functions); cache every explanation/audio by `(question_id, model, prompt_version)`; batch jobs offline; per-day spend cap; log tokens.
- **Data model (draft):** `papers`, `questions`(id, year, paper, number, stem, options, crop_path, figure_paths, answer, answer_source, verified, confidence, unclear), `taxonomy`(subject/topic/subtopic), `question_tags`, `attempts`, `srs_cards`, `error_log`, `notes`, `doubts`, `mock_tests`, `mock_items`, `explanations`, `audio_assets`, `clusters`.
- **Quality gates:** nothing enters the app unreviewed if `unclear`, low OCR confidence, missing options, or unverified answer; show crop image as source of truth; user-facing "report issue" feeds a fix queue.
- **Legal/ethics:** UPSC papers are public documents but copies came from third-party sites; keep repo and Supabase project **private/personal**; no redistribution; scraped answer keys stay marked with their source.
- **Repo hygiene:** private GitHub repo; PDFs, crops, audio, `.env` in .gitignore; secrets only in env vars/Supabase secrets.

## 4. Roadmap (today = 2026-12-22; exam ≈ early 2028)
| Phase | What | Target |
|---|---|---|
| 4 | Finish extraction (Colab GPU running) + gap-fix pass | Dec 2026 |
| 5 | Classify all questions to subject/topic/subtopic; **measure accuracy on a hand-checked sample** | Dec 2026 |
| 6 | QA report: counts, missing, unclear, duplicates | Dec 2026 |
| 7 | Answer keys (official UPSC keys first; provenance + verified flag) | Jan 2027 |
| 8 | Human review queue for unclear/low-confidence | Jan 2027 |
| 9 | Supabase schema + seed export + embeddings | Jan 2027 |
| 10 | App MVP (Tier A) and daily use begins | Feb 2027 |
| 11 | AI layer: explanations, numeric verification, doubt box, FSRS tuning (Tier C) | Mar 2027 |
| 12 | Mock engine + weightage analytics + planner (Tier B) | Apr 2027 |
| 13 | Gemini audio + voice (Tier D) | May 2027 |
| 14 | Mains module + GS Paper I + interview (Tier E) | Jun–Sep 2027 |
| 15 | Full-length mock phase; weak-area sprints; ESE 2028 notification diff | Oct 2027–Feb 2028 |

## 5. Risks and open decisions
- Extraction still loses ~10–25% of questions on scanned papers; gap-fix pass is required before analytics are trusted.
- Classifier accuracy is unmeasured: do not rely on topic weightage until a hand-checked sample is scored.
- Official answer keys exist for recent years only; older ones need careful sourcing and may stay "unverified".
- Gemini model names/preview status change; Live API pricing/limits must be checked at build time.
- Decide later: Next.js vs a simpler Python/Streamlit prototype for the first month (faster to use, lower token cost).

## 6. Sources consulted (2026-12-22)
- Exam structure/dates (secondary sources, verify on upsc.gov.in): Testbook ESE notification; PW ESE selection process; Careers360 ESE 2027; Organiser ESE 2027 pattern.
- FSRS implementations: github.com/open-spaced-repetition (py-fsrs, ts-fsrs, fsrs-rs).
- Gemini speech/Live API: ai.google.dev/gemini-api/docs/speech-generation; Vertex AI Live API docs.
- Supabase RLS, RAG with permissions, storage signed URLs: supabase.com/docs/guides/database/row-level-security, supabase.com/docs/guides/ai/rag-with-permissions.

## 7. Brand name and optional public launch / SEO (added 2026-12-22)

**Default: the app stays PRIVATE** (user decision). Nothing below is built until the user opts in.

### Name
- Shortlist (all: no web-search hit for the exact word, no DNS record for the .online name; RDAP was blocked, so availability is NOT confirmed):
  - **cogrise.online** (recommended: a cog rises = a mechanical engineer climbing the rank list; coined word, so it should rank #1 for its own name fastest)
  - ductix.online (coined from "ductile"), proofload.online (real engineering term, so more competition)
  - Rejected: eserank (eRank clash), esepeak (eSpeak), torquelift (TorkLift trademark), helixapex (Helix & Apex Pharma), vernier (Vernier Software brand).
- Before buying: confirm free at a registrar, Google the exact name, check the IP India trademark search.
- Rule learned: a coined word ranks #1 for its own name; dictionary words lose to existing brands.

### If the user later makes it public (Phase 16, optional)
1. Keep the full question bank private (copyright risk of republishing 5,580 questions). Publish only original content: topic notes, worked solutions, explanations, formula sheets.
2. Next.js SSR/SSG pages with clean URLs, e.g. /ese/mechanical/thermodynamics/<topic>; sitemap.xml, robots.txt, canonical tags, structured data, fast Core Web Vitals.
3. Register with Google Search Console and Bing Webmaster Tools; submit the sitemap.
4. Target queries students use ("ESE mechanical PYQ with solutions", "ESE 2028 strategy"); original explanations per topic.
5. Backlinks via prep forums, YouTube, Telegram; slow (months), done by the user.
6. Keep the practice app, answers and AI features behind login (noindex).
- No tool can guarantee a top Google rank; only the brand-name query is realistically winnable.

## 8. Problematic papers (live list; updated 2026-12-22 13:48 Colab time)
Re-extract or gap-fix these after the Colab batch ends. Cause is a guess until diagnosed.
| Paper | Have / expected | Issue |
|---|---|---|
| 2019 P2 | 25 / 150 | Severe: numbers only up to 38, so questions probably merged. Diagnose pages, then re-run. |
| 2020 P2 | none | Run lost: runner wrapper was killed mid-paper (my mistake), output never written. Re-run queued. |
| 2015 P2 | 55 / 120 | About half missing (numbers beyond ~67). |
| 2013 P2 | 87 / 120 | 33 missing |
| 2009 P2, 2010 P1 | 95 / 120 | 25 missing each, mostly 105-120 |
| 2011 P1 / P2 | 92 / 94 of 120 | 28 / 26 missing |
| 2012 P2 | 99 / 120 | 21 missing |
| 2026 P2 | 122-138 / 150 | 12-28 missing (Colab run gave 122; local old run 138, merge keeps the union) |
| 2015 P1 | 100 / 120 | 20 missing |
| 2012 P1, 2013 P1, 2014 P1/P2, 2010 P2, 2016 P1 | 100-112 / 120 | 8-20 missing each |
Process notes: 4 parallel runners on a 2-core Colab gave only about 1.3x speedup (CPU-bound; GPU idle at 3-20%). Do not kill a runner's wrapper while its paper runs. Speed patches applied on Colab copy only: rec_batch_num=32, PNG compress_level=1 (copy into colab_kit/extract_paper.py after verifying).

### Name decision (2026-12-22)
**CHOSEN: turboies** (domain turboies.online; styled turboIES). Meaning: turbocharger + IES = "IES, boosted".
Checks done: web search for the exact word found nothing; no DNS record. NOT yet confirmed: registrar availability, Google search, IP India trademark search. Caution: "IES" is a trademark word in unrelated fields and can look official; fine for a private app, revisit before any public launch. Backups: cogrise, cogwright, detent.
