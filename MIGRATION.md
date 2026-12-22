# Cloud & Mobile Migration Guide

Follow these steps to publish the generic framework to a **public GitHub repository** while keeping all personal templates, profile data, applications, and tracker spreadsheets private in **Google Drive**.

---

## Step 1 — Upload `./private/` to Private Google Drive

1. Open Google Drive and create a **private** top-level folder named `job-search-private` (do **not** share it publicly).
2. Upload the contents of your local `./private/` directory into `job-search-private/`:
   ```text
   job-search-private/
   ├── config/          # candidate.json, candidate-rules.md, portals.md
   ├── profile/         # master-facts.md, skill-levels.md, transcripts.md, skills-to-learn.md, cv-track-*.md
   ├── tracker/         # applications.csv, applications.xlsx
   ├── applications/    # All existing application folders (uploaded once for backup)
   └── archive/         # Historical archive (never pulled automatically)
   ```
   *(Optional: keep `archive/` offline if it is large—`sync_drive.py pull` defaults to `config,profile,tracker` so cloud/phone runs stay fast.)*

---

## Step 2 — Connect the Google Drive Plugin & Verify Sync

1. In Antigravity, open **Plugins Manager** and sign in to the **Google Drive (`gdrive`)** plugin (and verify **Gmail (`gmail`)** is signed in if using `update-jobs`).
2. *(Optional)* Copy `.env.example` to `.env` and fill in `GDRIVE_ROOT_FOLDER_ID` with the folder ID from your Drive URL (`https://drive.google.com/drive/folders/<ID>`) to skip folder-name lookup.
3. Verify sync (read-only check first — ask the **Antigravity agent** to run `sync_drive.py`, because the `gdrive` plugin CLI is injected only into the agent's `PATH`, not a regular OS terminal):
   ```bash
   python3 scripts/data_paths.py
   python3 scripts/sync_drive.py status
   python3 scripts/sync_drive.py pull --dry-run
   ```

---

## Step 3 — Verify Zero PII & Push to Public GitHub

Before creating the first commit and pushing, confirm **zero** personal files are tracked and **zero** personal terms remain in public files:

```bash
# 1. Confirm private/, .env, and portfolio-site/ do NOT appear
git status

# 2. Scan public files for your own name, email, phone, employers, cities, and schools
grep -rnE "<YOUR_NAME>|<YOUR_EMAIL>|<YOUR_PHONE>|<YOUR_CITY>|<PAST_EMPLOYER>" \
  AGENTS.md README.md MIGRATION.md .env.example .gitignore .agents scripts templates tracker examples

# 3. Create initial commit and push
git add -A
git commit -m "feat: generic cloud-ready job-search agent workspace"
git remote add origin https://github.com/<your-username>/<your-repo>.git
git branch -M main
git push -u origin main
```

---

## Step 4 — Running From Your Phone (Antigravity App)

1. **Remote Agents (Cloud — no laptop needed):**
   - Connect your GitHub repo inside Antigravity.
   - When you start a task from your phone (e.g., *"Evaluate this posting"*, *"Quick-apply to this role"*, *"Run update-jobs"*), the fresh cloud container clones this repo, runs `python3 scripts/sync_drive.py pull` using your connected `gdrive` account, generates drafts/tracker updates, and pushes changes back with `python3 scripts/sync_drive.py push`.
2. **Important LinkedIn caveat in ephemeral cloud runs:**
   - **Gmail (`gmail`), Google Drive (`gdrive`), and public direct company career portals** work in cloud containers with zero manual browser login.
   - **LinkedIn browser automation requires an active LinkedIn login session.** In a brand-new ephemeral cloud container, LinkedIn starts logged out—you can either sign in when prompted or use **Antigravity Remote Control** paired to an always-on VM/desktop where your browser session persists.

---

## Step 5 — Optional Always-On VM / `rclone` Mount

If you later deploy on a Linux VM or Cloud IDE:
- Either use `scripts/sync_drive.py pull` / `push` with Antigravity's `gdrive` CLI, **or**
- Mount `job-search-private/` with `rclone mount` and set `JOB_SEARCH_DATA_DIR=/mnt/job-search-private` in your `.env` (or environment). All scripts (`data_paths.py`, `build_cover_letter.py`, `update_tracker.py`, `cleanup_portal_pdf.py`) honor `JOB_SEARCH_DATA_DIR` automatically.
