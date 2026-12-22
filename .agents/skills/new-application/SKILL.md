---
name: new-application
description: >-
  Run the full-intake application workflow for a priority job posting after
  job-fit-evaluator: structure posting.md (reusing job-fit-evaluator research),
  ask grouped intake questions, tailor and compile a 1-page CV PDF, and update
  the Excel tracker. Drafts only; cover letters are opt-in only.
---

# New Application Workflow (Full Intake — Priority Roles)

Use this skill for high-priority roles **after `job-fit-evaluator` has already run**. Do **not** re-run company webpage or employee-review web searches inside this workflow. **Cover letters are not part of this workflow by default**—only draft one if the user explicitly asks for it.

## Steps
1. **Ensure private data is loaded:** Resolve `$DATA_DIR` (`python3 scripts/data_paths.py`). In a fresh cloud session where `$DATA_DIR/config/candidate-rules.md` is missing locally, run `python3 scripts/sync_drive.py pull`. Read `$DATA_DIR/config/candidate.json` for `filename_prefix`.
2. **Create application folder:** `$DATA_DIR/applications/<YYYY-MM>_<Company>_<Role>/`.
3. **Posting analysis (no web re-research):** Follow `.agents/skills/posting-analysis/SKILL.md` to save `posting.md`, carrying over the company values, employee-review signals, and CV tuning cues from `job-fit-evaluator`.
4. **Grouped intake questions:**
   - In a single concise message, ask grouped CV intake questions (evidence for posting-specific skills, quantified outcomes, relevant domain context, facts to verify, and **any other context needed to make a strong application**), plus optional salary expectation.
   - Wait for the user's answers before drafting. Ask quick follow-up questions later if anything still needs clarification.
5. **Tailor CV & compile PDF:** Follow `.agents/skills/cv-tailoring/SKILL.md` to create `cv.json`, map requirements to evidence, compile `<filename_prefix>_CV_<Role>.pdf` (with integrated preview + QA checks via `templates/build_cv.py`), visually verify 1-page aesthetics, and tune layout as needed.
6. **Update tracker:** Follow `.agents/skills/tracker-update/SKILL.md` to log the application, cited salary estimate, and 0–10 fit scores into `$DATA_DIR/tracker/applications.xlsx` (set `Cover Letter Reasons` to `"Skipped (not requested)"` unless the user explicitly requests a cover letter via `.agents/skills/cover-letter/SKILL.md`).
7. **Sync to Drive (cloud/mobile sessions):** If using Google Drive sync, push updated tracker and the new folder via `python3 scripts/sync_drive.py push --scope tracker --app <YYYY-MM>_<Company>_<Role>`.
8. **Review handoff (drafts only):** Present links to the PDF, requirement-gap table, culture tuning notes, and pre-interview gap actions. Remind the user to review and submit manually (and offer to draft a cover letter only if needed).
