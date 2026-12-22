# Job Search Agent Workspace

This public workspace provides generic, reusable skills, LaTeX PDF builders, tracker tooling, and Google Drive sync scripts for a drafts-only job search. **All personal data, candidate-specific rules, base CVs, and portal watchlists live outside Git in `$DATA_DIR`** (resolved via `JOB_SEARCH_DATA_DIR`, defaulting to `./private/`).

## Private Data Layout & Cloud / Phone Sync (`$DATA_DIR`)

Resolve the active data directory anytime with `python3 scripts/data_paths.py`. Expected layout inside `$DATA_DIR` (backed by a private Google Drive folder such as `job-search-private`):

- `$DATA_DIR/config/candidate.json` — Candidate name, filename prefix, location, timezone, contact bar items, and languages.
- `$DATA_DIR/config/candidate-rules.md` — Candidate-specific career tracks, factual depth boundaries, summary reference paths, style preferences, and search filters/traps.
- `$DATA_DIR/config/portals.md` — Direct company career portal watchlist for `update-jobs`.
- `$DATA_DIR/profile/` — `master-facts.md`, `skill-levels.md`, `transcripts.md`, `skills-to-learn.md`, and base CV tracks (`cv-track-*.md`).
- `$DATA_DIR/tracker/` — `applications.csv` and `applications.xlsx`.
- `$DATA_DIR/applications/` — Per-role folders (`<YYYY-MM>_<Company>_<Role>/`).
- `$DATA_DIR/archive/` — Historical files (never read unless explicitly asked).

**Cloud / Remote Agent sync rule:**
1. At the start of any task, if `$DATA_DIR/config/candidate-rules.md` is missing locally (e.g., inside a fresh cloud or mobile Remote Agent container), run `python3 scripts/sync_drive.py pull` first (pulls `config,profile,tracker` via the `gdrive` plugin without downloading `archive/` or old application PDFs).
2. Always read `$DATA_DIR/config/candidate-rules.md` and `$DATA_DIR/config/candidate.json` before evaluating fit or drafting documents.
3. After updating `$DATA_DIR/profile/skills-to-learn.md`, `$DATA_DIR/tracker/`, or creating/updating `$DATA_DIR/applications/<folder>/`, push changes back to Drive with `python3 scripts/sync_drive.py push` (or `--app <folder>` / `--file <relpath>`).

## Core Operating Rules

- **Drafts only (with narrow `update-jobs` exception):** Prepare tailored CV drafts, compiled 1-page PDFs, optional cover letters, and tracker updates. Never submit applications, send emails, or fill out external application forms. The sole permitted external UI actions live inside `update-jobs`: clicking **Save** on verified high-fit LinkedIn jobs, updating LinkedIn's *"Did you hear back?"* stage to **Not moving forward** only after reading the full rejection email in Gmail, and downloading official job-description PDFs on watched portals solely to verify fit (immediately deleting any PDF that is not a strong match via `python3 tracker/cleanup_portal_pdf.py`).
- **Ask whenever context helps:** Never guess or settle for a generic draft. In `new-application`, ask grouped intake questions **before** drafting. In `quick-application`, draft and compile the CV **first**, then ask gap/context follow-up questions **after** presenting the CV.
- **Language:** Interaction, CVs, and cover letters are in English unless the candidate config states otherwise.
- **Context discipline:** Read `$DATA_DIR/profile/` files on demand when evaluating or drafting. Never read `$DATA_DIR/archive/` unless explicitly asked.

## Honesty & No-Invention Rules

1. **Never invent or inflate:** Every skill, tool, metric, date, or accomplishment must come from `$DATA_DIR/profile/master-facts.md`, `$DATA_DIR/profile/skill-levels.md`, or explicit confirmation by the user in the current conversation.
2. **Leave out unbacked keywords:** If a job posting asks for a skill with no verified evidence, omit it or ask the user—never fabricate it.
3. **Clean phrasing with strict factual boundaries:** Write skills cleanly for readability and ATS clarity (no rigid parenthetical qualification mandate or ban), while strictly honoring every factual depth boundary and no-claim item defined in `$DATA_DIR/config/candidate-rules.md` and `$DATA_DIR/profile/skill-levels.md`.
4. **Respect project & credential boundaries:** Keep personal/course projects under `PROJECTS` (never under `PROFESSIONAL EXPERIENCE` with job-like dates), never mislabel tools or certificates, and only list techniques the candidate has a concrete interview example for.
5. **Be critical:** Explicitly flag missing hard requirements, weak spots, and interview risks rather than validating blindly.

## CV Format & Quality Rules

1. **Strict 1-page limit & adaptive aesthetics:** Every tailored CV must fit cleanly on a single page with no big blank spaces (aim for ~90–95% vertical fill, comfortable margins, no single-word trailing orphan lines, and single-line contact bar and role title+dates headers). Vary font size and spacing per CV via `"layout"` in `cv.json`: start from a clean readable baseline (e.g., `10pt` `normalsize`, `helvet_scale` `0.95`–`1.0`), inspect the rendered preview image, and adjust for readability and visual balance.
2. **ATS-friendly selectable PDF:** Compile via `python3 templates/build_cv.py <cv.json> <output.pdf>` (clean sans-serif Helvetica layout, standard section headings with horizontal rules, right-aligned dates, selectable text, no parsing-breaking tables or images).
3. **Standard section order & contact line:**
   - Header: Name and short clickable contact bar loaded from `$DATA_DIR/config/candidate.json` (location, email, phone, and short labels such as `LinkedIn | GitHub`), plus a tailored subtitle.
   - `PROFESSIONAL SUMMARY`
   - `PROFESSIONAL EXPERIENCE`
   - `PROJECTS` (verified, shareable projects only; omit when `PROFESSIONAL EXPERIENCE` covers the role sufficiently)
   - `EDUCATION` (merge credentials/honors per `$DATA_DIR/config/candidate-rules.md`; omit GPA/grades unless explicitly requested)
   - `SKILLS` (keep a concise `Professional Strengths` line)
   - `LANGUAGES`
4. **Professional Summary = 2–3 line career-context & transition bridge:**
   - **Length:** **2–3 rendered PDF lines** (~35–48 words, ~240–340 characters, 2 concise sentences).
   - **Structure:** Follow the candidate's reference transition paths in `$DATA_DIR/config/candidate-rules.md` — concise credentials/setting, 2–3 capability pillars complementing (not echoing verbatim) the subtitle, and an explicit industry transition bridge.
   - **Guardrails:** Never mention the target company name or repeat bullet metrics/low-level internals. Use implied first-person throughout (no `"I"`, `"My"`, `"I am looking to..."`). Ban cliché filler (`"motivated by..."`, `"understanding complex systems"`, `"learning unfamiliar tools quickly"`, `"presenting results clearly"`, `"Proactive and adaptable"`, `"methodical"`). Keep institutional locations unambiguous.
5. **Crisp phrasing, relevance & proofing:**
   - Minimize cross-section redundancy across `EXPERIENCE`, `EDUCATION`, and `SKILLS`.
   - Consult `$DATA_DIR/profile/transcripts.md` and select **only** role-relevant coursework; trim unrelated tools aggressively from `SKILLS`.
   - Keep proportional technical depth (save low-level internals for interviews unless required by the posting).
   - Use natural phrasing, direct action verbs, consistent hyphenation, abbreviations spelled out on first use, and clean filenames (`<filename_prefix>_CV_<Role>.pdf` using `filename_prefix` from `$DATA_DIR/config/candidate.json`).
   - When a company portal restricts candidates to one active CV across multiple open roles, build one unified CV targeting their intersection.

## Available Skills

Activate the appropriate skill in `.agents/skills/` as needed:
- `job-fit-evaluator` — Evaluate realistic chances + research company webpage & employee reviews to decide between `new-application`, `quick-application`, or `skip`.
- `new-application` — Full-intake workflow for priority roles (run **after** `job-fit-evaluator`, reusing its research; asks grouped intake questions before drafting; **no cover letter step** unless explicitly requested).
- `quick-application` — High-volume workflow (run **after** `job-fit-evaluator`, reusing its research): drafts & compiles the 1-page CV PDF first from `$DATA_DIR/profile/master-facts.md`, updates the tracker, then asks gap/context follow-up questions after the CV is made (no cover letter unless explicitly requested).
- `posting-analysis` — Structure a job posting and `job-fit-evaluator` culture cues into `$DATA_DIR/applications/<folder>/posting.md` (no web re-research).
- `cv-tailoring` — 8-step CV tailoring, requirement mapping, adaptive layout tuning, and all-in-one PDF compile + preview + QA via `templates/build_cv.py`.
- `cover-letter` — Opt-in ~100-word "Three Reasons" (`1. Fit → 2. Interest → 3. Growth`) cover letter prioritizing company benefit in plain, direct English.
- `tracker-update` — Update `$DATA_DIR/tracker/applications.xlsx` using the fixed 0–10 fit rubric.
- `update-jobs` — Recurring LinkedIn, watched direct company portal (`$DATA_DIR/config/portals.md`), & Gmail refresh ("update jobs"): search and save matching opportunities, inspect job-description PDFs (deleting non-matches), update confirmed LinkedIn rejections, sync recurring skill gaps into `$DATA_DIR/profile/skills-to-learn.md`, and rank opportunities by priority.
- `qa-project-analysis` — Read-only workspace audit: inspect rules, skills, scripts, `$DATA_DIR` parity, zero-PII hygiene, and performance bottlenecks.
