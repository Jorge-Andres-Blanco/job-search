---
name: qa-project-analysis
description: >-
  Audit this workspace's active rules, workflows, skills, scripts, example
  schemas, and optional $DATA_DIR config/profile files for contradictions, rule
  drift, PII leaks in public Git files, schema mismatches, unwired artifacts,
  and performance bottlenecks. Read-only by default.
---

# QA Project Analysis Skill

Run this audit periodically to verify that the public framework (`AGENTS.md`, `.agents/skills/`, `scripts/`, `templates/`, `tracker/*.py`, `examples/`) and private data (`$DATA_DIR/config/`, `$DATA_DIR/profile/`) stay aligned, sanitized, deduplicated, and fast.

## Guardrails
- **Strictly read-only by default:** Never edit workspace files, `$DATA_DIR/applications/`, or `$DATA_DIR/tracker/applications.*` during the audit—only apply fixes after the user approves them.
- **Never read `$DATA_DIR/archive/`** unless explicitly asked.
- **Never read or edit `~/.gemini/config/config.json`:** Report noisy global plugins using what is already loaded in context and surface clickable `customization://<dir>` links.

## Steps

### 1. Discover Active Customizations & Auto-Load Status
- Resolve `$DATA_DIR` with `python3 scripts/data_paths.py`.
- Inventory public repo files (rules: `AGENTS.md`, `GEMINI.md`, any `.agents/rules/*.md`; skills: `.agents/skills/*/SKILL.md`; scripts: `scripts/*.py`, `templates/*.py`, `tracker/*.py`; dummy schemas: `examples/`).
- Inventory private data files present under `$DATA_DIR/config/` and `$DATA_DIR/profile/` (skip `$DATA_DIR/archive/`).
- Check `wc -c AGENTS.md` against Antigravity's `24,000`-byte per-file auto-load cap, verify auto-load status, and note any unrelated global/plugin rules or skills inflating context.

### 2. Read Files in Parallel
Read `AGENTS.md`, `README.md`, `MIGRATION.md`, `.gitignore`, `.env.example`, every `.agents/skills/*/SKILL.md`, `scripts/*.py`, `templates/*.py`, `tracker/*.py`, and (when present) `$DATA_DIR/config/*.{json,md}` and `$DATA_DIR/profile/*.md` in parallel.

### 3. Run Cross-File Consistency, Hygiene & Drift Checks
1. **Zero-PII leak check (public Git repo):** Using terms drawn from `$DATA_DIR/config/candidate.json` (when present) plus `git status --short`, verify zero personal names, emails, phones, addresses, employers, URLs, or `private/` files are exposed in Git-tracked or untracked public files.
2. **Safety & carve-out alignment:** Verify `AGENTS.md` drafts-only rules match every permitted external action across skills (e.g., `update-jobs` LinkedIn **Save**, Gmail **Not moving forward**, and PDF download + `cleanup_portal_pdf.py`).
3. **Single source of truth (no rule duplication):** Confirm generic honesty and CV-format rules live in `AGENTS.md` and candidate-specific rules live in `$DATA_DIR/config/candidate-rules.md`—not duplicated inside `$DATA_DIR/profile/` or skills.
4. **Workflow & prerequisite alignment:** Verify web research is not duplicated between `job-fit-evaluator` and downstream application skills. Confirm intake timing (`new-application` before CV vs. `quick-application` after CV) and opt-in cover-letter behavior match across `AGENTS.md`, `README.md`, and skills.
5. **Track, contact & template parity:** Confirm career tracks, base CV files (`$DATA_DIR/profile/cv-track-*.md`), short contact bar (`candidate.json`), summary framing, and `Professional Strengths` stay aligned across config, base tracks, and templates.
6. **Cover-letter ordering & examples:** Confirm all skills and examples match `1. Fit → 2. Interest → 3. Growth` and employer-focused plain English.
7. **Script-vs-doc parity:**
   - Check `tracker-update/SKILL.md` columns/keys/flags against `tracker/update_tracker.py`.
   - Check `cv-tailoring`, `cover-letter`, `update-jobs`, and `AGENTS.md` paths/CLI flags against `scripts/*.py`, `templates/*.py`, and `tracker/cleanup_portal_pdf.py`.
   - Run syntax check: `python3 -m py_compile scripts/*.py templates/*.py tracker/*.py`.
8. **Unwired or stale artifacts:**
   - Compare row count/latest entries in `$DATA_DIR/tracker/applications.csv` vs. `Evaluated Postings Log` in `$DATA_DIR/profile/skills-to-learn.md`.
   - Confirm every directory under `.agents/skills/` is listed in `AGENTS.md` under `## Available Skills`, and check for broken file references.

### 4. Assess Performance & Efficiency Bottlenecks
Look for duplicated searches or reads, unnecessary user-input pauses, bloated prompt/context overhead (`AGENTS.md` byte growth), oversized Drive sync scopes, or noisy external plugins.

### 5. Deliver Structured Audit Report
Present a concise report using clickable `file://` links:
1. **Active Inventory** (rules + `AGENTS.md` byte count, skills, scripts, `$DATA_DIR` status)
2. **Zero-PII & Git Hygiene Status**
3. **Summary of Core Constraints**
4. **Contradictions, Drift & Bugs (Severity-Ranked)** with exact file/line citations
5. **Performance Recommendations**
6. **Next Step:** Ask which findings to fix before making any edits.
