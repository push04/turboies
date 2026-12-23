# Audit & Answer Keys Log

Branch: `audit-answers` (do not merge to master, do not push).
Backup before bulk writes: `question_bank/papers_backup_222549`.

## Capabilities verified (22 Dec 2026)
- Web search (`websearch`), page fetch (`webfetch` + `requests`), PDF download (`requests` -> upsc.gov.in returned HTTP 200).
- Image reading: local RapidOCR and Gemini 2.5 Flash (`gemini-2.5-flash`, ~5.7 s/crop) via git-ignored `.env` `GEMINI_API_KEY`. `gemini-2.5-flash-lite` returns 404 (retired); probing `gemini-3.5-flash-lite`.

## Task A: audit
- [ ] Deterministic triage script
- [ ] Vision verification (flagged + 10% unflagged sample per paper)
- [ ] Safe fixes with `text_before` / `fixed_by`
- [ ] `audit.jsonl`, `audit_summary.md`, `needs_human.csv`

## Task B: official answer keys
- [ ] Find set codes for all 44 booklets
- [ ] Find official UPSC answer keys by year/set
- [ ] Parse, spot-check 5 questions/paper, attach with source/set/status
- [ ] Coverage report

## Runs / failures / notes
- 22:25 Created branch, backed up `question_bank/papers`, created `question_bank/audit/` and `question_bank/answer_keys/raw/`.
