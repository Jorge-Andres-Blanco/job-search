# Direct Company Career Portals Watchlist — Example Template

> Copy this file to `$DATA_DIR/config/portals.md` inside your private folder and replace with your own target employers.

| Organization | Target Tracks | Primary Career Portal URL (Fallback) | Search Focus & Notes |
| :--- | :--- | :--- | :--- |
| **Acme Corp** *(Example)* | Data Analysis / BI | `https://careers.acme.example.com/jobs` | Keywords: Data Analyst, BI, Analytics (0–3 yrs). |
| **Northstar Labs** *(Example)* | Applied ML / Automation | `https://jobs.northstar.example.com/` | Keywords: Junior ML, Automation, Python; note closing dates. |

## Portal Access Notes
- **Job-description PDFs:** Allowed solely to verify requirements; delete any downloaded PDF that is not a strong match via `python3 tracker/cleanup_portal_pdf.py <pdf_path>`.
- **Bot-blocked portals:** Record any root URLs that trigger bot protection so future runs skip directly to a working fallback listing page.
