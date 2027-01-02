# Weekly update

The weekly update reads annual reports newly added to the archive, scores the governments whose figures check out, and takes them off the Suspected Late Filers page.

These instructions are for Claude Code running on Marc's Windows laptop, after the download and renaming job has finished. They can also be followed by a person.

## Needs

- Python 3.9 or later with `openpyxl` (`pip install openpyxl`).
- `pdftotext` from Poppler. On Marc's laptop it is at `C:\poppler\poppler-26.09.0\Library\bin\pdftotext.exe`, and the script looks there first. Elsewhere, set `PDFTOTEXT` to its full path. Do not use the copy that comes with Git for Windows: it is a different program (Xpdf), it shifts the columns, and the readers then reject nearly every report or pick wrong figures.
- LibreOffice is optional. With it, the script recalculates the workbook and checks that every workbook score equals the map score. Without it, the workbook calculates when it is opened in Excel, and that check is skipped.
- Internet access to `api.bls.gov` for county employment not already in `data/county_jobs.csv`.

## Fiscal years

The commands below work on fiscal year 2025. For another year add `--year 2026` right after the script's name and give that year's archive, for example `python scripts/weekly.py --year 2026 "C:\Users\joffe\OneDrive\ACFR_2026" --save`. Files of other years carry the year in their names (`report_links_2026.json`, `weekly_report_2026.md`). Every save rebuilds `entities.json` with each government's newest scored year. After scoring a later year, run `python scripts/compare.py --year 2026` and read the large changes by hand. The report button for a year works only after its General Purpose folder is shared and the link is added to `SHARES` in `scripts/links.py`. The reviewer page still works on the FY2025 records.

**Scores from 2024 and 2023 reports.** A government with no 2025 or 2026 score shows its score from a 2024 or 2023 report. `scripts/latest.py` takes 5 points off if its latest report is for 2024, or 10 if it is for 2023, but only if there is evidence that its 2025 report is past due: the government is on the late filers list, or it is in `data/past_due_2025.json`. That file lists governments whose state requires an audit, and whose 2025 audit was missing from the state's own site after the state's deadline. Add a government to it only after checking the state's page and the size limit in the law, and give the due date, the evidence and the address. Everyone else keeps the full score. A government whose 2025 report is in hand but not scored is listed in `data/waiting_2025.json` and loses no points. Once the 2025 report is scored or the government comes off the list it is on, the deduction goes away the next time anything is saved. Never put a deduction in the yearly files: they hold the financial scores.

**States.** The 50 states have category "State" and their own button. `weekly.py` does not read their reports and ignores the files named like `AL State of Alabama 2025.pdf`. To add or replace a state score, read the figures, put them in a JSON file and run `python scripts/states.py FIGURES.json`, then calculate the workbook, run `verify.py` and `links.py` as usual. New York's report prints millions, so `links.py` cannot match it: its link is entered by hand in `data/link_check*.json`. A state loses points for a late report only through `data/past_due_2025.json`. When the 2025 report of Arizona, Nevada or Oklahoma is scored, the deduction ends by itself.

## Steps

1. Recheck the Federal Audit Clearinghouse and the state repositories for reports that arrived since last week. In PowerShell:

       cd C:\acfr_pipeline_v8
       .venv\Scripts\python.exe -X utf8 -m acfr_collector run --skip WEB

   It downloads only reports the archive does not have, names them and files them. `--skip WEB` leaves out the web search. It can take several hours, because a few state sites are slow; let it finish. Never run two at once. The report is `local_state\logs\<latest run>\report.html`. If a state failed, go on with the rest and name that state in the summary.
2. Get the latest version: `git checkout main`, then `git pull`. Stop and tell Marc if there are local changes you did not make.
   The history of `main` may be rewritten now and then to drop old versions of the workbook (the first time is planned for just after the January 2, 2027 update). If `git pull` then says the branches have diverged, never merge or push the old history. Check that `git status` is clean and that this copy has no commits of its own that were never pushed, then run `git fetch` and `git reset --hard origin/main`.
3. Look first, changing nothing:

       python scripts/weekly.py "C:\Users\joffe\OneDrive\ACFR_2025"

   Read `weekly_report.md`. Stop and tell Marc, without saving, if any of these is true:
   - more than 200 governments would be scored in one week (the first run may pass this, so ask him about that one)
   - a name or score looks clearly wrong
   - more than 10 governments would come off the late filers list
4. Save: the same command with `--save`. It updates `entities.json`, the workbook, the counts in `index.html` and `README.md`, `late-filers.json` and `data/reports_seen.csv`. If it prints STOPPED, or fails, undo with `git checkout -- .` and tell Marc.
   Then run `python scripts/employment.py` and `python scripts/employment.py apply --save`, so that new governments covered by BLS use their own employment instead of the county's. BLS allows few requests a day; if it refuses, finish the update and run both again the next day.
5. Read the reports marked LATE FILER in the review list by hand, then the largest others, up to about 15 a week. See the next section.
6. Update the links to the reports:

       python scripts/links.py "C:\Users\joffe\OneDrive\ACFR_2025"

   This finds the file for each new government, drops links to files that were moved or renamed, and writes `report_links.json`, `data/link_check.json` and `data/reports_needed.csv`, the list of scored governments whose report still has to be found or replaced. A file is linked only if at least two of the government's figures appear in it. It takes a few minutes; `tesseract` and `pdftoppm` are optional and only help with scanned reports. If a file was replaced under the same name, use `--again` once to recheck everything (30 minutes or more). Tell Marc if the number linked falls by more than 50.
   Do not move or rename files in `General Purpose` after this step, because the links use the file names.
7. Check the numbers, after step 6, because the checks skip a report that has no link yet. Set `REPORT_OCR` to `C:\acfr_pipeline_v8\ocr_cache;C:\acfr_pipeline_v8\ocrb_cache;C:\acfr_pipeline_v8\patch_cache;C:\acfr_pipeline_v8\text_cache` before step 6, so that scanned reports can be linked. The text folders are `text_cache`, `patch_cache`, `ocr_cache`, `ocrb_cache` and `patchb_cache` in `C:\acfr_pipeline_v8`, in that order.
   - `python scripts/savetext.py ARCHIVE TEXT_FOLDERS` saves the text of the new reports. Run it first; the others can then run at the same time.
   - `python scripts/columns.py TEXT_FOLDERS` and `python scripts/activities.py TEXT_FOLDERS`. On December 26, 2026 they listed 20 and 30 governments, all known. Look up any new name in its report and correct or remove it before publishing.
   - `python scripts/opinions.py ARCHIVE --save --jobs 4` finds reports without an audit opinion. Read the ones it lists as "look".
   - `powershell -File scripts\recalc.ps1 IN.xlsx OUT.xlsx` calculates the workbook in Excel, and `python scripts/verify.py OUT.xlsx` compares every score. It must report no differences. Then copy OUT.xlsx over `data\FY2025_Fiscal_Health_Scores.xlsx`.

   Then check the page: run `python -m http.server 8000`, open http://localhost:8000 and http://localhost:8000/late-filers.html, and confirm that the map loads and the new governments can be found by search and show a "View the financial report" button.
8. Commit everything, including `weekly_report.md`, and push to `main`. If the push is refused because someone else pushed first, do not merge data files by hand: run `git fetch` and `git reset --hard origin/main`, then start again at step 3.
9. Give Marc a short summary: how many were scored, who came off the late list, and which late filers still need a look.
10. Clean up the history, **starting January 9, 2027** (a separate session does the first cleanup on January 2). Marc approved this as a weekly step on December 31, 2026. Do it only if the update is finished and confirmed: the push in step 8 went through, the GitHub Pages deploy succeeded, and the live site shows this week's changes. Skip it, and say so, if the update was stopped, or if another session is still pushing or has an open pull request.

        pip install git-filter-repo
        python scripts/purge.py
        python scripts/purge.py --go

    The first `purge.py` only says what it would do. It drops old workbook versions, keeping the current one and the last of each week, and deletes branches already merged into `main`, after making a backup beside the repository. If it prints STOPPED, change nothing by hand and tell Marc. It never deletes a branch whose work is not in `main`: name such a branch to Marc and ask. Afterward check that the live site still loads, and add the size before and after to the summary.

Never change files in the archive as part of this update. The claude.ai copy of the map is not updated by this process; Marc can ask Claude to sync it. The picture shown when the site is shared (`social-card.png`) is not redrawn either, so its count can lag.

The first run reads about 3,000 reports that are in the archive but not on the map, and may take half an hour or more. Later runs read only new files.

## Reading a report by hand

`weekly_review.json` lists each report the script would not score, with the reason and any figures it did tie out. Late filers come first, then the largest governments.

First confirm that the file is the complete audited 2025 report of that government. Watch for a single audit report without the financial statements, a different government with the same name, and an older year.

If it is a valid 2025 report but cannot be scored, take the government off the late list:

    python scripts/weekly.py --filed "MO|Greene County" --save

If the report follows GAAP, take these figures from it and put them in a JSON file. Use whole dollars; multiply if the report is in thousands.

    [{"st":"MO", "name":"Greene County", "fye":"2025-12-31",
      "file":"MO Greene County 2025.pdf", "pages":"24, 25, 27, 29",
      "unp":0, "exp":0, "rev":0, "ltl":0, "gfx":0, "com":0, "asg":0, "una":0, "note":""}]

| Key | Figure |
|---|---|
| `unp` | Unrestricted net position, total primary government |
| `exp` | Total expenses, total primary government, Statement of Activities |
| `rev` | Expenses plus the change in net position, total primary government |
| `ltl` | Bonds, notes, loans, leases, subscriptions, compensated absences, net pension liability, OPEB, claims (self-insurance, workers' compensation, judgments), landfill closure and post-closure costs, asset retirement obligations and pollution cleanup (remediation), including the part due within one year. Bond anticipation notes count. |
| `gfx` | General Fund total expenditures, governmental funds statement |
| `com`, `asg`, `una` | General Fund committed, assigned and unassigned fund balance |

Leave out of `ltl`: money owed to vendors (some reports call it claims payable), deferred outflows for asset retirement (they are not a liability), deposits, retainage, unearned revenue, accrued interest, and short-term borrowing for cash flow such as tax anticipation notes. Take figures from the primary government column, never from component units or the prior year.

Before saving, confirm that total liabilities equal the sum of the liability lines, that opening net position plus the change (and any restatement) equals closing net position, and that the fund balance lines add to the General Fund total. If a figure does not tie, leave the government in review.

    python scripts/weekly.py --hand figures.json
    python scripts/weekly.py --hand figures.json --save

Reports on a cash or state-rules basis use a different scoring system. Outside Kansas and New Jersey, add them with `scripts/cashrows.py`, which takes debt, pension, retiree health and leave figures from the notes. The top of the script shows the format. A report that shows a pension plan but never gives the liability is not scored. The exception is a state whose retirement system publishes each employer's share, such as Kentucky: use that figure and put the schedule's name in `psrc`. For Kentucky counties, add the fiscal court's nonhazardous and hazardous shares from the CERS report linked on the workbook's `Sources` sheet.

    python scripts/cashrows.py rows.json
    python scripts/cashrows.py rows.json --save

For Kansas and New Jersey, use `scripts/altrows.py` in the same way; the top of the script shows the format. If Zillow has no usable home values for an Alaska government or its borough, use Zillow's statewide Alaska series (Marc approved this on January 1, 2027). Elsewhere, use the average of adjoining counties or towns, and say so in the note.

Figures that are complete but waiting for county employment or a home value are kept outside the repository, in the collector's `rescore` folder: `hand15.json` for `weekly.py --hand` and `cb16.json` for `cashrows.py`. Try both files each week; governments already on the map are skipped. Saving also updates the state counts in the README and on the page.

Leave other cash-basis reports in review, and take the government off the late list if its 2025 report is valid.

## Scores based on unaudited data

After adding or correcting governments, run `python scripts/columns.py TEXT_FOLDER`. It lists figures that may come from the wrong column (governmental activities only, or a component unit included) and General Fund balances stored as zero. Look at the page before changing anything. Then run `python scripts/activities.py TEXT_FOLDER`, which compares published expenses and revenues with the statement of activities.

Reports without an auditor's opinion are scored, not held back. After `links.py`, run `python scripts/opinions.py ARCHIVE --save`. It looks for the opinion in each newly linked report and marks governments whose report has none, so the site shows a note. Reports it lists under "look at by hand" have pages that are pictures or symbols: open them, then set the answer in `data/opinion_check.json` as the script's help text describes.

## Correcting or removing a government

`scripts/correct.py` changes a government that is already on the map, in `entities.json` and the workbook together, and records it on the `Corrections` sheet. The top of the script shows the format. Without `--save` it only shows what would change. Run `links.py` afterwards.

## How the script decides

- Two separate readers pull eight figures from the statements. A figure is used only if it ties to a statement total. The report goes to review if the two readers disagree on any figure, or if a ratio is far outside the usual range.
- The government must be identified from the report's own cover, not only from the file name.
- A report is held if its expenses seem to leave out business-type activities, or if the General Fund expenditures seem to come from a budget column.
- Where a town and a village or city share a name (common in New York), the cover decides which one it is.
- A government comes off the late list only when the file has an auditor's report, a 2025 fiscal year end, at least 25 pages and financial statements, and names that government on its cover.
- Files are remembered by state and size in `data/reports_seen.csv`, so a renamed file is not read again. Use `--again` to reread them.
- No figure is checked by a person.
