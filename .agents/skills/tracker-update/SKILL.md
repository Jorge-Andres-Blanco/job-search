---
name: tracker-update
description: >-
  Add or update a job application row in $DATA_DIR/tracker/applications.xlsx
  (and its CSV mirror $DATA_DIR/tracker/applications.csv) using the
  standardized 0-10 fit scoring rubric and cited salary estimates. Use after
  drafting an application or when updating application status.
---

# Tracker Update Skill

## Files Managed
- `$DATA_DIR/tracker/applications.xlsx` (primary Excel workbook with formatted columns and rubric sheet; default `./private/tracker/applications.xlsx`)
- `$DATA_DIR/tracker/applications.csv` (UTF-8 CSV mirror for clean diffs)
- Script: `tracker/update_tracker.py` (resolves `$DATA_DIR` automatically via `JOB_SEARCH_DATA_DIR`, or accepts `--data-dir <path>`)

## Columns
1. **Identity:** `Date`, `Company`, `Role`, `Location`, `Work Mode`, `Link`, `Source`, `Status`, `Follow-up Date`
2. **Fit Analysis:** `Skills Demanded`, `Skills Emphasized in CV`, `CV Track & Version`, `Cover Letter Reasons`
3. **Salary:** `My Expectation`, `Estimated Market Range`, `Salary Estimate Source` *(always mark as estimate and cite source, e.g., Glassdoor / Levels.fyi / posting)*
4. **Fit Scores (0–10):** `Skills Fit (0-10)`, `Education Fit (0-10)`, `Salary Fit (0-10)`, `Location/Mode Fit (0-10)`, `Growth Fit (0-10)`, `Overall Fit (avg)` (average of the 5 scores — use these exact JSON keys; `tracker/update_tracker.py` also accepts short aliases like `Skills Fit` and warns on unknown keys).

## Fixed 0–10 Scoring Rubric (Keep Consistent Across All Applications)
- **9–10:** Exceptional match (meets all hard reqs + most pluses; ideal mode/location/growth).
- **7–8:** Strong match (meets core hard reqs; minor learnable gaps).
- **5–6:** Moderate/stretch match (meets ~60–70% of core reqs; noticeable gap to address).
- **3–4:** Weak match (missing multiple hard requirements or poor location/salary alignment).
- **0–2:** Poor match (fundamentally misaligned).

## How to Update
Run the helper script with a JSON record:
```bash
python3 tracker/update_tracker.py --add-json "$DATA_DIR/applications/<folder>/tracker-entry.json"
```
To update an existing application's status or follow-up date:
```bash
python3 tracker/update_tracker.py --update-status "<Company>" "<Role>" --status "Interview" --follow-up "2026-12-05"
```
Always verify the script succeeds and inspect the updated row summary. In cloud/mobile sessions using Google Drive sync, push the updated tracker with `python3 scripts/sync_drive.py push --scope tracker`.
