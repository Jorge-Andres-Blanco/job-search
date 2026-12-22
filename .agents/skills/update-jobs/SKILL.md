---
name: update-jobs
description: >-
  Run the recurring job-search refresh whenever the user says "update jobs":
  search LinkedIn and watched direct company career portals
  ($DATA_DIR/config/portals.md) for matching opportunities, save strong LinkedIn
  roles, inspect job-description PDFs (deleting non-matches), sync recurring
  skill gaps into $DATA_DIR/profile/skills-to-learn.md, rank all opportunities
  by priority, and check Gmail for rejections on LinkedIn Applied
  jobs—updating LinkedIn's "Did you hear back?" stage to "Not moving forward"
  for any confirmed rejection.
---

# Update Jobs Skill

Trigger this skill whenever the user says **"update jobs"** (or asks to refresh LinkedIn opportunities, check direct company career portals, re-rank saved jobs, and sync email rejections).

## Safety & Operating Rules
- **Never apply:** Never click **Apply** or **Easy Apply** on any posting. Only click **Save** on verified high-fit new LinkedIn jobs and update *"Did you hear back?"* → **Not moving forward** on confirmed rejections.
- **Direct company portals (read-only + PDF inspection):** Never click Apply, create accounts, upload CVs, or fill out external registration/application forms. Downloading official **job-description PDFs** is allowed solely to inspect requirements; **immediately delete any downloaded PDF whose position is not a strong match** using `python3 tracker/cleanup_portal_pdf.py <pdf_path>` and retain only strong-match PDFs. If a company portal requires login or presents a CAPTCHA/anti-bot check, stop on that site and report it—never attempt to bypass it.
- **Do not unsave** existing saved LinkedIn jobs unless the user explicitly asks to prune them.
- **Honesty & verification first:** Always read `$DATA_DIR/config/candidate-rules.md`, `$DATA_DIR/profile/master-facts.md`, and `$DATA_DIR/profile/skill-levels.md` before filtering or ranking so traps are caught from actual job descriptions.
- **Confirm rejections before mutating:** Always read the full email body (`gmail readonly get <ID>`) to confirm a rejection before updating any LinkedIn application stage.

> **Cloud / Mobile Caveat:** `gmail`, `gdrive`, and public direct portals work natively in cloud containers once authenticated. **LinkedIn browser automation requires an active LinkedIn login session**—if a fresh cloud container starts logged out, pause and ask the user to sign in interactively (or run LinkedIn steps via Remote Control on a persistent machine).

## Steps

### 1. Load Profile, Watchlist & Local Tracker Context
- Resolve `$DATA_DIR` with `python3 scripts/data_paths.py`. If `$DATA_DIR/config/candidate-rules.md` is missing locally (cloud/mobile session), run `python3 scripts/sync_drive.py pull`.
- Read `$DATA_DIR/config/candidate-rules.md` (target locations, tracks, traps, and EN/ES rejection phrases), `$DATA_DIR/config/portals.md` (watched direct company career portals), `$DATA_DIR/profile/master-facts.md`, `$DATA_DIR/profile/skill-levels.md`, `$DATA_DIR/profile/skills-to-learn.md`, and `$DATA_DIR/tracker/applications.csv`.
- Check connected accounts with `list_plugin_accounts` and read the `gmail` skill if needed.

### 2. Run LinkedIn Refresh, Direct Company Portals & Gmail Rejection Scan in Parallel

#### A. LinkedIn Browser Subagent (`TypeName: "browser"`, `Model: "flash"`)
Instruct the browser subagent to:
1. **List all Applied jobs:** Visit `https://www.linkedin.com/jobs-tracker/?stage=applied` across all pages and list every job (title, company, location, URL, applied date, open vs. "No longer accepting applications").
2. **Search & save new high-fit opportunities** using the target locations, career tracks, and trap filters from `$DATA_DIR/config/candidate-rules.md`:
   - Inspect full job descriptions of the strongest NEW candidates (excluding jobs already Saved, Applied, or in `$DATA_DIR/tracker/applications.csv`) to verify they are open and realistic fits, then click **Save** (never Apply) on ~5–10 genuinely strong roles.
   - Record title, company, location/work mode, URL, posted time, applicant/click count, experience required, must-have/nice-to-have skills, and any gaps for each newly saved job.
3. **List all currently Saved jobs:** After saving, visit `https://www.linkedin.com/jobs-tracker/?stage=saved` across all pages and return the full current saved list (title, company, location/work mode, URL, posted time, connections, Apply vs. Easy Apply).

#### B. Gmail Rejection Check (`gmail` CLI — strictly `readonly`)
1. Search recent emails (past 30–45 days, excluding `-from:jobalerts-noreply@linkedin.com`) for the rejection phrases listed in `$DATA_DIR/config/candidate-rules.md`.
2. Once the LinkedIn Applied list returns, run a targeted company-name search across all LinkedIn Applied companies (plus `from:jobs-noreply@linkedin.com`) to ensure no rejection with unusual wording was missed.
3. Read the full body of every potential rejection with `gmail readonly get <MESSAGE_ID>` to confirm 100%.

#### C. Direct Company Portals Browser Subagent (`TypeName: "browser"`, `Model: "flash"`, `Role: "Company Portals Scanner"`)
Launch in parallel with A and B. Pass the exact watchlist table from `$DATA_DIR/config/portals.md` and target tracks/traps from `$DATA_DIR/config/candidate-rules.md`. Instruct the subagent to:
1. Visit every active organization in `$DATA_DIR/config/portals.md` (using fallback URLs/notes as specified; skip any bot-blocked root explicitly flagged there).
2. Search/filter using the track-appropriate keywords from `$DATA_DIR/config/portals.md` and `$DATA_DIR/config/candidate-rules.md`, skipping traps and roles already in `$DATA_DIR/tracker/applications.csv`.
3. Open and read full job descriptions of promising open matches (downloading official job-description PDFs is permitted solely to verify requirements via `read_file`), returning: organization, title, location/work mode, direct URL, posted date and **closing date** (if listed), experience required, must-have/nice-to-have skills, honest gap notes, and the **exact local file path(s)** of any downloaded PDF(s).
4. **Post-scan PDF cleanup:** Immediately after the subagent returns, delete every downloaded PDF whose position is **not a strong match** by running `python3 tracker/cleanup_portal_pdf.py <pdf_path>`. Keep only strong-match PDFs.
5. Clearly report for every watched organization whether it had matching openings, **no current matching openings**, only a general talent pool, or was **blocked by login / CAPTCHA / unreachable URL**.

### 3. Update LinkedIn Stages for Confirmed Rejections
- For each LinkedIn Applied job with a **confirmed rejection email** in Gmail, message the LinkedIn browser subagent to go to `https://www.linkedin.com/jobs-tracker/?stage=applied`, locate the exact job, select *"Did you hear back?"* → **Yes** → **Not moving forward** → **Save**, and verify it moved to **Archived**.
- Do not modify any Applied job that has no rejection email.

### 4. Sync Recurring Skill Gaps (`$DATA_DIR/profile/skills-to-learn.md`)
- Compare `$DATA_DIR/tracker/applications.csv` rows, newly inspected/saved LinkedIn job descriptions, and newly inspected **Direct Company Portal** job descriptions from this run against **Evaluated Postings Log** in `$DATA_DIR/profile/skills-to-learn.md` so no posting is double-counted.
- For each unlogged posting, tally its missing or under-level skills into **Priority Backlog** (increment `Count`, append the role to `Seen In`, or add new recurring gaps), re-sort by `Count` / `Priority`, refresh **Top Quick Wins Right Now** if priorities shifted, and append each tallied role to **Evaluated Postings Log**.
- In cloud/mobile sessions using Google Drive sync, push the updated file with `python3 scripts/sync_drive.py push --file profile/skills-to-learn.md`.

### 5. Rank All Opportunities by Priority & Deliver Report
Present a concise, structured report covering:
1. **Email Rejection Check & LinkedIn Stage Updates:** Confirmed rejections updated to **Not moving forward** (plus other confirmed rejections/cancellations; offer to sync `$DATA_DIR/tracker/applications.xlsx` via `tracker-update`).
2. **Newly Saved LinkedIn Opportunities:** Grouped by track with links and 1-line fit notes.
3. **Direct Company Portal Openings (Off-LinkedIn):** One row/subsection per watched organization from `$DATA_DIR/config/portals.md` listing matching roles, direct links, closing dates, 1-line fit notes, kept strong-match PDFs, and confirmation that non-matching PDFs were deleted—or no matches / talent pool / blocked status.
4. **Gap Tracker Sync:** Count of newly tallied postings and top recurring gaps.
5. **Unified Priority Ranking (LinkedIn Saved + Direct Portals):** Tag every entry `[Direct Portal]` or `[LinkedIn Saved]`, highlight urgent closing dates, and group into **Tier 1 — Apply Next**, **Tier 2 — Solid Backups & Selective Stretches**, and **Tier 3 — Low-Fit / Skip**.
6. **Next Step:** Ask which Tier 1 role to evaluate with `job-fit-evaluator` next.
