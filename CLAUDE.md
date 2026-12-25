# Notes for Claude

- This repo is a public site (GitHub Pages, from `main`). Always `git pull` before working: other sessions also push here.
- For the weekly update of scores and late filers, follow `WEEKLY.md` exactly.
- `README.md` documents the method and the history of every batch.
- `entities.json` and `data/FY2025_Fiscal_Health_Scores.xlsx` must always agree. Do not edit one without the other.
- Report links come only from `report_links.json`, which `scripts/links.py` writes. They use the view-only OneDrive share of `General Purpose` (Marc approved this December 25, 2026). Do not link to any other folder, and do not upload the PDFs. If the share changes, edit `SHARE` in `scripts/links.py` and run it again.
- `links.py` reads `General Purpose` file names, so moving or renaming files there breaks links until it is run again.
