---
name: job-fit-evaluator
description: >-
  Evaluate a candidate's realistic chances of landing a role before drafting
  anything, combining requirement verification against $DATA_DIR/profile/ with
  web research on the company's official webpage and employee reviews.
  Recommends whether to run new-application (priority), quick-application, or
  skip, plus CV tuning cues.
---

# Job Fit & Chances Evaluator Skill

Use this skill **before** starting an application whenever the user wants to know realistic chances and whether to invest in `new-application` (full intake), `quick-application`, or skip the role.

## Steps

1. **Read verified profile & rules:**
   - Resolve `$DATA_DIR` (`python3 scripts/data_paths.py`; default `./private`). If `$DATA_DIR/config/candidate-rules.md` is missing locally in a cloud session, run `python3 scripts/sync_drive.py pull` first.
   - Load `$DATA_DIR/config/candidate-rules.md`, `$DATA_DIR/profile/master-facts.md`, and `$DATA_DIR/profile/skill-levels.md`.
2. **Research the company & culture (web search):**
   - Check the **company's official webpage** (mission, core values, products/tech stack, and target-site operations).
   - Search **past and current employee reviews** (e.g., Glassdoor, Indeed, Comparably, Reddit/Blind) to see what profiles and traits the company actually rewards or expects (e.g., cross-cultural teamwork, proactivity, fast-paced/demanding environment, rigor vs. pragmatism, autonomy vs. process adherence) and note recurring pros/cons.
   - Clearly distinguish *official stated values* from *employee-reported reality*, and cite sources.
   - Downstream application skills (`posting-analysis`, `new-application`, `quick-application`) reuse these findings directly without re-running web research.
   - *(Tip: You may delegate this web + profile lookup to a `research` subagent via `invoke_subagent` so the main chat stays concise.)*
3. **Verify requirements honestly (no sugarcoating):**
   - Compare the posting's hard requirements and preferred ("plus") items against `$DATA_DIR/profile/master-facts.md`, `$DATA_DIR/profile/skill-levels.md`, and `$DATA_DIR/config/candidate-rules.md`.
   - Flag deal-breaker gaps (e.g., senior YOE gates, mandatory unverified tools, missing domain requirements) vs. bridgeable gaps.
4. **Score & estimate realistic chances:**
   - Score each dimension (0–10 rubric scale): `Skills Fit`, `Education Fit`, `Location/Mode Fit`, `Growth Fit`, and `Culture/Profile Alignment`. *(Note: `$DATA_DIR/tracker/applications.xlsx` records `Salary Fit (0-10)` instead of `Culture/Profile Alignment`.)*
   - Give an honest **Estimated Interview Chance**: `High`, `Medium`, `Low`, or `Very Low`, explaining the 2–3 main factors driving the estimate.
5. **Recommend the workflow:**
   - **`new-application` (Full intake):** High or strong Medium chance + strong career/growth value (priority role worth deeper tailoring).
   - **`quick-application`:** Solid Medium chance or reasonable stretch role where `$DATA_DIR/profile/master-facts.md` covers most needs and speed matters.
   - **`skip`:** Missing multiple non-negotiable hard requirements or poor alignment (explain clearly why).
6. **Provide Culture-Driven CV Tuning Cues:**
   - Give 3–5 concrete recommendations on how to tune the CV and optional cover letter based on the company webpage and employee reviews, using only verified evidence from `$DATA_DIR/profile/master-facts.md`.
7. **Ask clarifying questions if needed:**
   - If any unverified background detail could meaningfully change the verdict or strengthen the fit, ask concise, focused questions before proceeding.
