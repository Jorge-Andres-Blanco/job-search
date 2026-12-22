---
name: quick-application
description: >-
  Run the streamlined high-volume application workflow after job-fit-evaluator:
  structure posting.md (reusing job-fit-evaluator research), draft and compile
  the 1-page CV PDF first using $DATA_DIR/profile/master-facts.md, update
  $DATA_DIR/tracker/applications.xlsx, and then ask gap/context follow-up
  questions after the CV is made. Skips cover letters unless requested.
---

# Quick Application Workflow (High Volume)

Use this skill for standard weekly applications **after `job-fit-evaluator` has already run** where `$DATA_DIR/profile/master-facts.md` already covers most of the evidence. Do **not** re-run company webpage or employee-review web searches inside this workflow. **Do not block on intake questions before compiling v1, and do not draft a cover letter unless the user explicitly asks for one.**

## Steps
1. **Ensure private data is loaded:** Resolve `$DATA_DIR` (`python3 scripts/data_paths.py`). In a fresh cloud session where `$DATA_DIR/config/candidate-rules.md` is missing locally, run `python3 scripts/sync_drive.py pull`. Read `$DATA_DIR/config/candidate.json` for `filename_prefix`.
2. **Create application folder:** `$DATA_DIR/applications/<YYYY-MM>_<Company>_<Role>/`.
3. **Posting analysis (no web re-research):** Follow `.agents/skills/posting-analysis/SKILL.md` to save `posting.md`, carrying over the company values, employee-review signals, and CV tuning cues from `job-fit-evaluator`.
4. **Tailor CV & compile PDF first (no pre-draft pause):** Follow `.agents/skills/cv-tailoring/SKILL.md` using `$DATA_DIR/profile/master-facts.md` + the matching base track, compile `<filename_prefix>_CV_<Role>.pdf` (with integrated preview + QA checks via `templates/build_cv.py`), visually inspect the rendered preview, and tune layout/aesthetics for a clean 1-page fit.
5. **Cover letter (opt-in only):** Skip by default. Only if the user explicitly asks for a cover letter, ask for their **Interest reason (`2. Interest` — Reason 2)** and follow `.agents/skills/cover-letter/SKILL.md` (~100 words, `Dear <Company> Hiring Team,`), save `cover-letter.md`, and compile `<filename_prefix>_Cover_Letter_<Company>.pdf`.
6. **Update tracker:** Follow `.agents/skills/tracker-update/SKILL.md` to add the row to `$DATA_DIR/tracker/applications.xlsx`.
7. **Sync to Drive (cloud/mobile sessions):** If using Google Drive sync, run `python3 scripts/sync_drive.py push --scope tracker --app <YYYY-MM>_<Company>_<Role>`.
8. **Review handoff & post-draft gap questions (drafts only):** Share the PDF path, brief gap summary, culture tuning notes, and fit scores (plus cover letter only if requested). **Then** ask concise questions about any genuine evidence gaps or extra context that could strengthen a revised CV before submitting.
