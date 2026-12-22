# PROGRESS.md

## Status
- [x] Workspace inspected
- [x] Phase 1: Download and verify (44 PDFs; 37 OK, 7 flagged for unreadable cover year / cover misprint)
- [x] Phase 2: Build syllabus tree (approved)
- [ ] Phase 3: Pilot (2026 + one scanned pre-2010)
- [ ] Phase 4: Extract all papers
- [ ] Phase 5: Classify
- [ ] Phase 6: Check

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
- (pending)

## Phase 4 log
- (pending)

## Phase 5 log
- (pending)

## Phase 6 log
- (pending)
