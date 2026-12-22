# Job Search Agent Workspace

Cloud-agnostic, drafts-only job-search framework built for **Antigravity** (Desktop, Remote Agents, and Mobile). It evaluates job fit, tailors ATS-friendly 1-page LaTeX CVs, tracks applications in CSV/Excel, and refreshes job boards—without auto-submitting applications.

## Public vs. Private Split

No personal data is stored in this repository. All candidate data lives in `$JOB_SEARCH_DATA_DIR` (defaults to gitignored `./private/` and syncs with private Google Drive).

| Layer | Location | Contents |
| :--- | :--- | :--- |
| **Public repo** | Git | `AGENTS.md`, 9 generic `.agents/skills/`, `scripts/`, `templates/`, `tracker/*.py`, and sanitized `examples/` |
| **Private storage** | `$JOB_SEARCH_DATA_DIR` *(Drive-backed)* | `config/` (`candidate.json`, `candidate-rules.md`, `portals.md`), `profile/`, `tracker/`, `applications/`, `archive/` |

## Workflow & Skills

| Skill | Purpose |
| :--- | :--- |
| `job-fit-evaluator` | Evaluates realistic fit using `$DATA_DIR/profile/`, company site, and employee reviews; recommends `new-application`, `quick-application`, or `skip`. |
| `posting-analysis` | Structures posting metadata, keywords, requirements, and culture cues into `posting.md` (reuses `job-fit-evaluator` research). |
| `new-application` | Priority workflow: asks grouped intake questions before drafting and compiling a tailored 1-page CV, then updates the tracker. |
| `quick-application` | High-volume workflow: drafts and compiles the 1-page CV first from `master-facts.md`, updates the tracker, then asks follow-up gap questions. |
| `cv-tailoring` | Maps requirements to verified evidence, builds `cv.json`, and compiles/validates the PDF with `templates/build_cv.py`. |
| `cover-letter` | Opt-in ~100-word "Three Reasons" (`Fit → Interest → Growth`) letter compiled to a matching 1-page PDF. |
| `tracker-update` | Upserts rows and statuses in `applications.csv` and formatted `applications.xlsx` using a 0–10 fit rubric. |
| `update-jobs` | Refreshes LinkedIn, watched direct portals (`config/portals.md`), and Gmail rejections; syncs skill gaps into `profile/skills-to-learn.md`. |
| `qa-project-analysis` | Read-only audit for rule drift, script/doc mismatches, unwired files, performance bottlenecks, and PII leaks. |

## Quick Start

**1. Test with dummy schemas (`examples/`):**
```bash
python3 templates/build_cv.py examples/applications/2026-01_Acme-Corp_Data-Analyst/cv.example.json /tmp/sample_cv.pdf
python3 templates/build_cover_letter.py examples/applications/2026-01_Acme-Corp_Data-Analyst/cover-letter.example.md /tmp/sample_cl.pdf --config examples/config/candidate.example.json
python3 tracker/update_tracker.py --data-dir /tmp/sample-data --add-json examples/applications/2026-01_Acme-Corp_Data-Analyst/tracker-entry.example.json
```

**2. Configure private data:**
Copy `.env.example` to `.env`, populate `./private/` following `examples/`, or pull from Google Drive:
```bash
python3 scripts/data_paths.py
python3 scripts/sync_drive.py status
python3 scripts/sync_drive.py pull
```
*(Note: `sync_drive.py` wraps Antigravity's `gdrive` plugin CLI, which is injected only into the agent's `PATH`—ask the Antigravity agent to run it, or use `rclone` / Drive web UI from a regular shell.)*

**3. Common commands:**
```bash
# Compile CV + render preview PNG + run automated layout QA
python3 templates/build_cv.py <cv.json> <output.pdf>

# Compile cover letter (uses $DATA_DIR/config/candidate.json)
python3 templates/build_cover_letter.py <cover-letter.md> <output.pdf>

# Add/update tracker entry or rebuild XLSX
python3 tracker/update_tracker.py --add-json <tracker-entry.json>
python3 tracker/update_tracker.py --update-status "Acme Corp" "Data Analyst" --status "Interview"
python3 tracker/update_tracker.py --rebuild

# Safely remove non-matching downloaded portal PDFs
python3 tracker/cleanup_portal_pdf.py <path.pdf>
```

## Requirements

- **Python 3.10+** (standard library only; zero `pip` dependencies)
- **TeX Live** (`pdflatex`) for CV and cover-letter PDF compilation
- **Poppler** (`pdftoppm`, `pdftotext`) for preview rendering and automated layout QA
- **Optional Antigravity plugins:** `gdrive` (cloud sync) and `gmail` (rejection scanning in `update-jobs`)

## Cloud & Mobile Migration

See [MIGRATION.md](./MIGRATION.md) for Google Drive upload, GitHub publishing, Remote Agents/mobile usage, and `rclone` VM setup.
