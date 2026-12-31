# Notes for Claude

- This repo is a public site (GitHub Pages, from `main`). Always `git pull` before working: other sessions also push here.
- For the weekly update of scores and late filers, follow `WEEKLY.md` exactly.
- `README.md` documents the method and the history of every batch.
- Each fiscal year has its own records and workbook: `data/fy2025.json` and `data/FY2025_Fiscal_Health_Scores.xlsx`, `data/fy2026.json` and `data/FY2026_Fiscal_Health_Scores.xlsx`. The two for a year must always agree. Do not edit one without the other.
- `entities.json` is what the site shows. `scripts/latest.py` builds it from the yearly records, using each government's newest scored year. Never edit it directly.
- Every script works on fiscal year 2025 unless it is given `--year 2026`.
- Report links come only from `report_links.json`, which `scripts/links.py` writes. They use the view-only OneDrive share of `General Purpose` (Marc approved this December 25, 2026). Do not link to any other folder, and do not upload the PDFs. If the share changes, edit `SHARE` in `scripts/links.py` and run it again.
- `links.py` reads `General Purpose` file names, so moving or renaming files there breaks links until it is run again.
- Marc wants the workbook always in step with the site (December 31, 2026): commit the workbook together with every score change, however small. Do not hold it for a weekly save.
- Old workbook versions are purged from the history from time to time. After a purge, a copy made earlier must be reset to `origin/main` (see step 2 of `WEEKLY.md`). Never merge or push the old history back.
