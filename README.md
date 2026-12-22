# Job Search Agent Workspace

Cloud-agnostic, drafts-only job-search automation framework designed for **Antigravity** (Desktop, Cloud/Remote Agents, and Mobile App).

## Privacy Architecture

This repository intentionally contains **zero personal data**:

| Layer | Location | Contents |
| :--- | :--- | :--- |
| **Public Repo (GitHub)** | This repo | Generic `AGENTS.md`, 9 reusable `.agents/skills/`, LaTeX PDF builders (`templates/`), tracker & cleanup scripts (`tracker/`), Google Drive sync (`scripts/`), and dummy `examples/`. |
| **Private Data (Google Drive)** | `$JOB_SEARCH_DATA_DIR` *(default `./private/`, gitignored)* | `config/` (`candidate.json`, `candidate-rules.md`, `portals.md`), `profile/`, `tracker/`, `applications/`, and `archive/`. |

## Quick Start

1. **Try with dummy schemas (`examples/`):**
   ```bash
   python3 templates/build_cv.py examples/applications/2026-01_Acme-Corp_Data-Analyst/cv.example.json /tmp/sample_cv.pdf
   python3 templates/build_cover_letter.py examples/applications/2026-01_Acme-Corp_Data-Analyst/cover-letter.example.md /tmp/sample_cl.pdf --config examples/config/candidate.example.json
   python3 tracker/update_tracker.py --data-dir /tmp/sample-data --add-json examples/applications/2026-01_Acme-Corp_Data-Analyst/tracker-entry.example.json
   ```
2. **Set up your private data folder:**
   Copy `.env.example` to `.env`, populate `./private/` (mirroring `examples/`) or sync from your private Google Drive folder:
   ```bash
   python3 scripts/data_paths.py
   python3 scripts/sync_drive.py status
   python3 scripts/sync_drive.py pull
   ```
3. **Recommended Antigravity flow:**
   - Run **`job-fit-evaluator`** on a posting (checks verified profile + researches company site and employee reviews).
   - Based on the verdict, run **`new-application`** (full intake for priority roles) or **`quick-application`** (compile v1 first, ask follow-ups after).
   - Run **`update jobs`** periodically to scan LinkedIn, watched direct career portals (`$DATA_DIR/config/portals.md`), and Gmail rejections, and sync skill gaps into `$DATA_DIR/profile/skills-to-learn.md`.
   - Run **`qa-project-analysis`** periodically to check rule drift, script parity, and zero-PII hygiene.

See [MIGRATION.md](./MIGRATION.md) for Google Drive upload, GitHub publishing, and mobile/cloud setup instructions.
