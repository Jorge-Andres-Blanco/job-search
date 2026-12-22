---
name: cv-tailoring
description: >-
  Tailor a 1-page ATS-friendly CV for a specific job posting using verified
  facts from $DATA_DIR/profile/ and company-culture signals from posting.md,
  map requirements to evidence, and compile the final PDF with
  templates/build_cv.py.
---

# CV Tailoring Skill (8-Step Workflow)

Always read `$DATA_DIR/config/candidate.json`, `$DATA_DIR/config/candidate-rules.md`, `$DATA_DIR/profile/master-facts.md`, `$DATA_DIR/profile/skill-levels.md`, `$DATA_DIR/profile/transcripts.md`, and the matching base track (`$DATA_DIR/profile/cv-track-*.md`) before drafting. Generic CV format, summary, and honesty rules live in `AGENTS.md`; candidate-specific boundaries and summary paths live in `$DATA_DIR/config/candidate-rules.md`.

## Steps

1. **Collect inputs:** Ensure `$DATA_DIR/applications/<folder>/posting.md` exists (run `posting-analysis` first if not, reusing company/culture cues from `job-fit-evaluator`). Note any inside advice as a priority signal.
2. **Review requirements & culture cues:** Identify which posting keywords and company-valued traits are backed by verified evidence, and which are gaps.
3. **Intake timing (by workflow mode):**
   - *Full mode (`new-application`):* Ask grouped intake questions **before** drafting and wait for answers.
   - *Quick mode (`quick-application`):* **Do not pause before drafting.** Compile v1 directly from `$DATA_DIR/profile/master-facts.md` and the base track, then ask concise gap/context follow-up questions **after** presenting the compiled CV.
4. **Draft tailored CV data (`cv.json`):**
   - Populate `name`, `contact`, and `languages` from `$DATA_DIR/config/candidate.json`.
   - Follow `AGENTS.md` and `$DATA_DIR/config/candidate-rules.md` for section order, 2–3 line `PROFESSIONAL SUMMARY`, merged `EDUCATION`, lean `SKILLS`, phrasing, and honesty rules.
   - Mirror posting keywords strictly backed by verified evidence using direct action verbs.
   - Include `PROJECTS` only when verified, shareable projects meaningfully strengthen the match.
5. **Requirement-by-requirement review:**
   - Output a clear table mapping `Posting Requirement -> CV Evidence (or Gap)`.
   - Explicitly flag any missing hard requirements or risks.
6. **Compile, run QA checks, visually inspect, and tune layout (all in one command):**
   - Run `python3 templates/build_cv.py "$DATA_DIR/applications/<folder>/cv.json" "$DATA_DIR/applications/<folder>/<filename_prefix>_CV_<Role>.pdf"` — this compiles the PDF, checks exact 1-page count, prints automated QA diagnostics (vertical fill %, bottom margin, contact line wrap, summary line count, role-header wraps, orphan-line check, overfull hboxes), and renders `/tmp/cv_preview.png`.
   - Inspect `/tmp/cv_preview.png` with `read_file` to verify readability and visual balance, and adjust `"layout"` in `cv.json` (`doc_font_pt`, `helvet_scale`, `body_size`, `contact_size`, `margin_x`/`margin_y`, spacing) as needed. Re-run `templates/build_cv.py` and re-inspect after adjustments.
   - Delete `/tmp/cv_preview.png` once confirmed.
   - If content overflows onto page 2, tighten spacing moderately or trim in order: (1) redundant soft-skill phrasing, (2) last summary clause, (3) minor phrasing/details. Never cut the most relevant project or strongest experience bullets.
7. **Final checks:** Confirm target-role coursework selection from `$DATA_DIR/profile/transcripts.md`, working links, spelling/hyphenation/abbreviations per `AGENTS.md`, and clean QA diagnostics.
8. **Pre-interview gap plan:**
   - List 1–3 concrete actions to close gaps before an interview, plus honest talking points for known weak spots.
