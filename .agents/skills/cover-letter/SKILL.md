---
name: cover-letter
description: >-
  Draft a concise ~100-word "Three Reasons" cover letter (Fit, Interest, Growth)
  that prioritizes the recruiter/company's benefit in a plain, direct style
  without repeating CV bullets verbatim. Always asks the user for their Interest
  reason before drafting. Use whenever writing a cover letter for an application.
---

# "Three Reasons" Cover-Letter Skill

## Non-Negotiable Rules
1. **Target length:** **~100 words** (90–120 words total body text).
2. **Salutation:** Always use `Dear <Company> Hiring Team,`.
3. **Always ask for the user's Interest reason:** Never invent enthusiasm or guess the user's Interest reason without asking. You may suggest 2–3 specific hooks from the job posting or company page, but always ask the user for their actual reason before finalizing the letter.
4. **Prioritize the recruiter/company's benefit — Fixed 3-part structure (`Fit → Interest → Growth`):**
   - **Opening line:** `I am applying for the <Role> role for three reasons:` *(When a company portal requires one unified letter across multiple open roles, name all target roles in the opening line and align all three reasons across them.)*
   - **1. Fit (Lead — why the company should select the candidate):** Open with the strongest value to the employer. Keep it clear and high-level rather than tied to one narrow method—highlight perspective, multidisciplinary teamwork, and independent problem-solving. Do **not** repeat CV bullets verbatim or unnecessarily re-name details already on the CV.
   - **2. Interest (Company-aligned, less emphasis than Fit):** State the candidate's genuine motivation for this company/role (from their answer) while tying it to how they will contribute to the team or clients, rather than framing it purely around personal benefit.
   - **3. Growth (Mutual / employer-focused, less emphasis than Fit):** Honestly state the transition/learning direction while centering how the candidate will apply their background to the company's challenges as they learn the domain.
   - **Closing:** One sentence (`I would welcome the chance to discuss how this fits your team's needs.`) + `Sincerely,\n\n<Candidate Name>` (from `$DATA_DIR/config/candidate.json`).
5. **Plain, clear, concise style — no literary devices or filler:**
   - Write in direct, straightforward English. Avoid analogies, metaphors, literary flourishes, or generic adjective lists (`adaptable`, `eager`, `passionate`). No redundant closing paragraphs.
6. **Save, PDF & track:** Whenever a cover letter is requested or drafted, **always** save `$DATA_DIR/applications/<folder>/cover-letter.md` **and** compile a matching 1-page Helvetica PDF via:
   ```bash
   python3 templates/build_cover_letter.py "$DATA_DIR/applications/<folder>/cover-letter.md" "$DATA_DIR/applications/<folder>/<filename_prefix>_Cover_Letter_<Company>.pdf"
   ```
   (`templates/build_cover_letter.py` reads name & contact links from `$DATA_DIR/config/candidate.json`; pass `--no-location` only when omitting location for international/remote roles.) Also pass the three reasons summary to `tracker-update` for the `Cover Letter Reasons` column.

## Example (~105 body words, dummy placeholder)
```text
Dear Northstar Analytics Hiring Team,

I am applying for the Data Analyst role for three reasons:

1. Fit: My quantitative background and experience building automated reporting pipelines help teams turn messy operational data into reliable decisions. I collaborate across multidisciplinary teams and learn unfamiliar tools independently.
2. Interest: Speaking with a former colleague about your product-focused analytics culture convinced me I want to join your team and contribute directly to customer impact.
3. Growth: Moving from research analytics into commercial operations, I want to apply my data modeling skills to your pricing challenges while deepening my production BI experience.

I would welcome the chance to discuss how this fits your team's needs.

Sincerely,

Alex Rivera
```
