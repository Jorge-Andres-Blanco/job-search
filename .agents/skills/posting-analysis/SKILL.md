---
name: posting-analysis
description: >-
  Structure a job posting, optional inside advice, and company culture findings
  from job-fit-evaluator into $DATA_DIR/applications/<folder>/posting.md,
  extracting top keywords, hard vs. nice-to-have requirements, likely audience,
  and initial gaps (without re-running web research).
---

# Posting Analysis Skill

## Inputs
- Job description text and URL
- Any inside advice from contacts (treat inside advice as a top-priority signal)
- Company culture & CV tuning findings from `job-fit-evaluator` *(do not re-run company webpage or employee-review web searches here)*

## Steps
1. Read the full job posting carefully alongside the `job-fit-evaluator` output (if `job-fit-evaluator` has not been run yet, flag that it should be run first rather than duplicating web research inside application skills).
2. Read `$DATA_DIR/config/candidate-rules.md` (career tracks), `$DATA_DIR/profile/master-facts.md`, and `$DATA_DIR/profile/skill-levels.md`.
3. Extract and structure the following into `$DATA_DIR/applications/<YYYY-MM>_<Company>_<Role>/posting.md`:
   - **Role Metadata:** Company, title, location, work mode (onsite/hybrid/remote), link, date found, source.
   - **Recommended Track:** Match one of the tracks defined in `$DATA_DIR/config/candidate-rules.md` and its base CV file (`$DATA_DIR/profile/cv-track-*.md`).
   - **Top 8–12 Keywords & Requirements:** Exact terms used in the posting.
   - **Hard Requirements vs. Plus Items:** Separate mandatory qualifications from preferred ones.
   - **Likely Audience:** HR/recruiter, technical hiring manager, business stakeholder, or ATS screening.
   - **Company Values & Culture Signals:** Official webpage values + employee-review insights carried over from `job-fit-evaluator` (with sources).
   - **CV & Cover-Letter Tuning Recommendations:** Concrete ways to emphasize verified traits from `$DATA_DIR/profile/master-facts.md` matching those culture signals.
   - **Initial Gap Check:** Compare against `$DATA_DIR/profile/master-facts.md` and `$DATA_DIR/profile/skill-levels.md` to spot gaps or unverified claims.
4. Present a concise summary to the user.
