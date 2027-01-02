# Fiscal Health Scores for US State and Local Governments

**Demonstration project.** Inputs have not been fully checked and should not be relied upon. Feedback: marc@publicsectorcredit.org

An interactive map of the latest available fiscal health scores for 12982 US states, cities, towns, villages, boroughs, counties, parishes and townships (50 States, 8789 Cities, Towns and Villages, 2285 Counties and 1858 Townships). Each government is a dot coloured by score (green 70+, yellow 50–69, red below 50). Filter by Cities, Towns & Villages, Counties or Townships (Michigan, Illinois and Pennsylvania-style civil townships, and New Jersey and Kansas townships; New England and New York towns, and Puerto Rico municipios, are listed as cities). Hover for the name and score; click for a detail page showing how the metrics add up and the financial and economic inputs behind them.

## Files

- `index.html` – the whole app (HTML, CSS and JavaScript; loads D3 7.8.5 and topojson 3.0.2 from cdnjs).
- `about.html` – About page, written by Marc Joffe and linked from the map.
- `late-filers.html` and `late-filers.json` – "Suspected Late Filers": cities and counties of 10,000 or more residents with no FY2025 audit found, first compiled on Dec. 24, 2026 (67 governments of 50,000 or more) and extended to smaller places on Dec. 31, 2026 (295 in all). `scripts/weekly.py` takes a government off the list when its 2025 report turns up.
- `scripts/weekly.py` – the weekly update: reads new reports in the archive, scores those whose figures all tie out, and updates the late filers list. See `WEEKLY.md`.
- `scripts/purge.py` – drops old workbook versions from the repository's history and deletes merged branches, after a backup. The last step of the weekly update.
- `data/local_jobs.json` – employment of the municipalities that BLS covers (about 25,000 people or more, and all New England towns), downloaded and applied by `scripts/employment.py`.
- `reviewer.html` – sign-in page where approved reviewers change scoring inputs and comment on them. Reviews are kept in Firebase, not in this repository, and `firestore.rules` is the copy of its access rules. An approver downloads the approved changes, and `scripts/correct.py` applies them.
- `data/reference_unscored.json.gz`, `data/county_jobs.csv` – home values, map positions, populations and county employment that `weekly.py` uses for governments not yet on the map.
- `data/fy2025.json`, `data/fy2026.json` – the records of each fiscal year, with `data/FY2026_Fiscal_Health_Scores.xlsx` as the FY2026 workbook. `scripts/latest.py` builds `entities.json` from them.
- `data/reference_all.json.gz` – names, positions, populations and monthly home values from January 2022, built by `scripts/reference.py`.
- `court-cases.json` – notes on large judgments, verdicts and settlements disclosed in FY2025 reports, shown on the government's page for that year. They never change a score.
- `history.json` – the older years of governments that have more than one.
- `entities.json` – one record per government, for its newest scored year: location, inputs, ratios, points, score and source notes.
- `states.json` – US state boundaries (us-atlas 3.0.1, `states-10m.json`).
- `data/FY2025_Fiscal_Health_Scores.xlsx` – the scoring workbook (`California`, `National Sample`, `Smaller Cities Sample`, `Additional Entities`, `LTL Extracted`, and `FY2025 New Entities` sheets, `Kansas Alt Method`, `New Jersey Alt Method` and `Other States Alt Method` for the different scoring system, plus `Alt Parameters`, `Parameters`, `Skipped` and `Sources`).
- `data/census_general_purpose_2026.csv.gz` – the General Purpose tab of the Census Bureau's 2026 Government Units file, used to decide which governments exist and which are duplicates.
- `scripts/extract/` – the scripts that read the annual reports (`statements.py`, `simple.py`, `liabilities.py`), match names to the Census list (`census.py`, `filenames.py`) and run over an archive (`run_archive.py`).
- `scripts/build_data.py` – rebuilds `entities.json` from the workbook, geocoding each government with the Census 2024 Gazetteer place, county subdivision and county files.

## Running locally

The page fetches its JSON files, so serve the folder rather than opening the file directly:

    python3 -m http.server 8000

then open http://localhost:8000. It also works on GitHub Pages as-is.

## Method

Five metrics, each scored linearly between a zero-point and a full-point value and capped (the Warning Signs method used by the Yankee Institute):

| Metric | Points | 0 points at | Full points at |
|---|---|---|---|
| Unrestricted net position / total expenses | 20 | −20% | 100% |
| Long-term liabilities / total revenues | 30 | 2.5× | 0.5× |
| General Fund committed + assigned + unassigned balance / GF expenditures | 30 | 2%, lower above 250,000 people | 32%, lower above 250,000 people |
| One-year change in Zillow Home Value Index | 10 | −7% | +3% |
| One-year change in BLS LAUS employment of the municipality, or of its county where BLS publishes no local figure | 10 | −10% | 0% |

The General Fund scale depends on population:

| Population | 0 points at | Half points at | Full points at |
|---|---|---|---|
| Up to 250,000 | 2.0% | 17.0% | 32.0% |
| 250,001 to 500,000 | 1.8% | 15.4% | 29.0% |
| 500,001 to 750,000 | 1.6% | 13.8% | 26.0% |
| 750,001 to 999,999 | 1.4% | 12.2% | 23.0% |
| 1,000,000 or more | 1.2% | 10.6% | 20.0% |

The Government Finance Officers Association recommends unrestricted reserves of at least two months of revenue or spending, about 17%, which is the middle of the first scale. A footnote adds that much less may be appropriate for states and the largest governments, without a figure, so the lower scales are a judgment. `TIERS` in `scripts/weekly.py`, `RT` in `index.html` and `reviewer.html`, and rows 15 to 19 of `Parameters` in each workbook hold the table and must agree. Cash-basis scores do not use it. Adopted December 31, 2026: 131 scores changed (128 for FY2025 and 3 for FY2026), all upward; the workbook sheet `Reserve scale Dec 31 2026` lists them.

Financial data come from each government's ACFR for a fiscal year ending in 2025 (California from a supplied extraction file; others extracted from reports posted at acfrs.reason.org or the `ACFR_2025/General Purpose` archive). The smaller-cities sample was extracted by script and spot-reviewed, a lighter check than the large-city sample. The 93 "CSV additions" (`Additional Entities`) use financial inputs as supplied in `fiscal-health-inputs.csv` (cities and counties with every required field, a reported long-term liability total and a fiscal year ending in 2025); where that file overlapped hand-extracted entities its figures matched, except that its long-term liabilities ran about 5 to 8 percent lower. A further 233 CSV entities lacked a long-term liability total; for those, the 2025 ACFR was pulled from the acfrs.reason.org archive and long-term liabilities were computed by script as Statement of Net Position total liabilities less short-term payables (sheet `LTL Extracted`).

**Long-term liabilities** are bonds, loans, leases, pensions, retiree health care (OPEB), unused employee leave, claims (self-insurance, workers' compensation and judgments), landfill closure and post-closure costs, asset retirement obligations and pollution cleanup, including the part due within a year. Tax and revenue anticipation notes, accounts payable, deposits and unearned revenue are left out.

**General Fund reserves** are the committed, assigned and unassigned balances. Nonspendable and restricted balances are left out.

### Governments that do not use GAAP: a different scoring system

Some states let local governments report on a cash or regulatory basis instead of GAAP. The statements in those reports leave out debts and pensions, so the five metrics above cannot be computed. 2,412 governments are scored on four indicators instead: 371 in Kansas, 155 in New Jersey and 1,886 in 25 other states (AR, IA, ID, IL, IN, KY, MO, MS, ND, NE, OH, OK, OR, PA, SD, VT, WA, WV, WY). The site shows them as hollow dots, tags them in the list, and explains the difference on each government's page. Governments in these states that report under GAAP keep the standard score.

| Indicator | Points | 0 points at | Full points at |
|---|---|---|---|
| Liabilities / revenue | 40 | 2.5× | 0.1× |
| Fund balance / spending | 40 | 2% | 40% |
| One-year Zillow home value change (in New Jersey instead: change in equalized property value, 2022 to 2025) | 10 | −7% (New Jersey −20%) | +3% (New Jersey +10%) |
| One-year employment change (municipality, or its county) | 10 | −10% | 0% |
| Total | 100 | | |

- **Kansas.** Liabilities are long-term debt, the share of the KPERS and KP&F net pension liability, and compensated absences where a figure was found. Revenue is total receipts of all funds, which includes transfers, debt proceeds and utility sales. Fund balance is General Fund unencumbered cash, compared with General Fund expenditures.
- **New Jersey.** Liabilities are statutory net debt, the net pension liability, the government's own OPEB liability and compensated absences. Revenue and spending leave out school, county and special district taxes, and revenue leaves out fund balance used in the budget. OPEB that the state pays is not counted.
- **Other states.** Liabilities are debt and the net pension liability, plus OPEB and compensated absences where a figure exists. Overfunded pension plans count as zero. Revenue is all funds, without transfers and borrowing where the report separates them. Fund balance is the committed, assigned and unassigned General Fund balance, or the whole balance where a state does not split it. Where a report omits the pension liability, the figure comes from the state retirement system's published schedules (Idaho, Indiana, Kentucky, Mississippi, North Dakota, and Oklahoma and most Nebraska counties); `psrc` is 1 in `entities.json` and the workbook's `Sources` sheet has the links. Indiana (241: Lake County, and otherwise cities and towns only), South Dakota (66), Washington (151), Arkansas (277), Iowa (115) and Ohio (26) cover nearly all the usable reports found. Illinois (681) has the most, but coverage there is not complete; the other 12 states are first scores, not full coverage. Arkansas and South Dakota reports come from the state audit agencies' websites as well as the archive. Indiana reports list annual lease payments but not lease debt, so one year of payments is counted. Indiana receipts labeled "other" mix transfers, borrowing and payroll clearing and are left out of revenue. Washington figures come from the C-4 statement and Schedule 09. Ohio village and township reports that do not disclose a pension liability are skipped.
- **Calibration.** Applied to the 6,643 governments scored under GAAP when it was set, this system averages 77.8, against 77.2 for the published scores. 88% get the same color, and none moves between green and red. The color cutoffs are the same.
- **Limits.** Kansas reports do not disclose retiree health liabilities, so Kansas scores may run high. New Jersey audits do disclose them, and they are often large, so New Jersey scores run low. Compare governments within a state first. The headline median covers the standard system only.
- **Checks.** In Kansas, beginning balance plus receipts less expenditures equals the ending balance for the General Fund and for the total, and nearly all debt totals were matched to the debt schedule a second time. In New Jersey, the fund balance ties out, apart from small deferred charges, and pension, OPEB and debt figures were matched to the audit text a second time. In the other states, report figures were matched to the report text a second time, and Washington liabilities tie to each Schedule 09 total. No figure was checked by a person.
- Reports that could not be read or lack a needed figure are listed at the end of the `Skipped` sheet.

In `entities.json` these records have an `alt` field (`KS`, `NJ` or `CB` for the other states), four values in `ratio` and `pts`, and their own keys in `inp`.

### FY2025 New Entities (Batches 1 to 3)

Sheet `FY2025 New Entities` adds 1,300 new GAAP cities and counties: 368 from Batch 1 (AZ, CO, GA, OH, WA, plus pilot entities across CA, TX, FL, NC, IL, MI, and IN) extracted by script from FY2025 ACFRs. Long-term liabilities are defined as primary government bonds, loans/notes, leases/SBITAs, net/total pension liability, OPEB, and compensated absences, including current portions (with component columns reported on the sheet; where the Statement of Net Position reports unsplit long-term liabilities and the footnote table did not recover at least 70% of that balance, SNP unsplit long-term liabilities plus SNP-reported pension/OPEB/debt lines are used). Zillow ZHVI and BLS LAUS county employment one-year changes are aligned to each entity's ACFR fiscal year-end month (2024 to 2025). Non-GAAP reports (cash, modified cash, regulatory/statutory), duplicates, non-city/county entities, and entities missing Zillow ZHVI series or required fields are logged on the `Skipped` sheet. See the workbook's `Sources` and `Skipped` sheets for details.

Batch 2 adds 932 more (TX, NC, KS, FL, TN, MA, CA), appended below the Batch 1 rows. Where a city or county had several files with identical extracted inputs, one file was kept and the copies are listed on `Skipped` as "duplicate file (identical)"; where the inputs differed, the entity would be skipped with every file listed as "duplicate files (conflicting)" (none occurred in Batch 2).

Batch 3 adds 475 more, appended below the Batch 2 rows: 423 from NY and IL, plus 52 CA and FL entities that had been skipped in Batch 2 and were recovered by re-extraction, OCR or manual reading of the statements. From Batch 3 on, a city, town or village with no Zillow ZHVI series of its own uses the ZHVI of the county containing it (the county with the largest population share if it spans several counties), aligned to the same fiscal-year-end month. The new column `Home value source` on `FY2025 New Entities` flags these rows as "County ZHVI fallback (<County name>)", and `scripts/build_data.py` adds the flag to the detail-page notes. Counties with no ZHVI series are still skipped. 36 Batch 3 rows use the fallback.

Batch 5 adds 658 more, appended below the Batch 4 rows: CT 91, SC 83, VA 74, LA 63, MT 60, AL 55, OR 54, MO 49, PA 45, IA 44, WV 40. The same rules apply (new cities and counties only, FY2025 GAAP reports, the long-term liabilities definition, fiscal-year-end-aligned Zillow and BLS changes, the county ZHVI fallback and the duplicate rules). 9 Batch 5 rows use the county ZHVI fallback. Government-wide expenses and revenues were recovered by script from the Statement of Activities for 38 reports whose statements are on one page or on facing pages. Deposit-type liabilities (performance, court and bond deposits) counted as bonds were removed in 37 rows, and a few other extraction errors were corrected; corrections are noted in `Home value source` and in the detail-page notes. `scripts/build_data.py` treats Louisiana parishes as counties and maps 'Saint' names to the Census 'St.' spelling.

### December 21, 2026 recheck

A second, independently written extractor reread the ACFRs for 3,263 of the then 3,752 governments and compared all seven financial inputs with the workbook. A figure was changed only when the new reading tied out to the statements (assets less liabilities equal net position; opening balance plus change equals closing balance; fund balance lines add to the total; liability lines add to total liabilities). 1234 figures were corrected for 1042 governments. The most common errors were long-term liabilities missing debt that the statements report on a single "due in more than one year" line, business-type activities left out of expenses and revenues, and, for Tennessee counties, the school district's change in net position used in place of the county's.

- `Corrections` sheet: every changed figure with its old value, new value, ACFR file, PDF page and basis.
- `Audit` sheet: each government's status (Confirmed, Corrected, Corrected in part, Partly confirmed, Not rechecked) and any figure that was not independently confirmed.

Later the same day a third check rebuilt long-term liabilities for each readable report by sorting every liability line on the Statement of Net Position into long-term or other and requiring the lines to add to total liabilities. It also tested that revenues less expenses equal the reported change in net position, reread 145 reports found only in the OneDrive archive, and compared the workbook with the current version of `fiscal-health-inputs.csv`. The corrections it produced are included in the counts above. One entry was removed: Fayette County, OH, whose figures came from the report of Fayette County, WV (now included under its own name).

The recheck was automated. No figure was checked by a person.

A review of the PDFs behind the scores below 50 then corrected three more rows on `FY2025 New Entities` (listed at the end of the `Corrections` sheet): Columbia County, OR long-term liabilities (long-term debt of $9,638,325 had been missed), Granger, TX General Fund unassigned (a negative $351,208, which OCR had read as 351), and Melrose, MA long-term liabilities (warrants payable and workers' compensation removed, per the long-term liabilities definition).

### December 21, 2026 additions

1,906 governments were added on December 21, 2026, from three places: reports skipped earlier because a figure could not be extracted, reports on acfrs.reason.org that were not in the OneDrive archive, and 32 cities and counties taken from the current version of `fiscal-health-inputs.csv` (marked in their notes; those figures were not reread here). Apart from those 32, each was added only when all seven financial inputs tied out to statement totals. Home values are each government's own Zillow ZHVI series, or its county's where Zillow has none (flagged in `Home value source`); employment is BLS LAUS county employment. The `Pending` sheet lists governments whose financials are extracted but that still need a Zillow or BLS figure.

Populations for these governments are 2024 Census estimates from the Census Bureau's 2026 Government Units list. A few map positions are approximate and are marked in the detail notes. `scripts/build_data.py` was not rerun for this update; `entities.json` was updated directly and reconciled with the workbook score by score.

### December 21, 2026: Census list, current portions and townships

- **Which governments count.** The General Purpose tab of the Census Bureau's 2026 Government Units file now decides whether two names are the same government. East Baton Rouge Parish and Baton Rouge are separate entries. The Census file itself lists a single city-parish unit, and the two issue one consolidated report, so their financial inputs are identical; population and home values differ.
- **Current portions.** Long-term liabilities include the portion due within one year for every government. This changed 408 governments, six of them by a point or more. Tax and revenue anticipation notes, which are short-term cash-flow borrowing, were taken out of six governments' totals.
- **New governments.** The `ACFR_2025/General Purpose` archive was checked file by file against the Census list. 983 governments were added: 696 townships, 102 counties and 185 cities, towns and villages, including San Francisco, Denver, San Antonio, Nashville, Louisville, Tucson, Miami-Dade County, Orange County (CA), Clark County (NV) and Montgomery County (MD). Reports on a cash, modified cash or regulatory basis were left out. Five more large counties were then read by hand: Prince George's (MD), Osceola (FL), Horry (SC), Brazoria (TX) and Utah (UT). Each was added when the statements tied out; for 16 governments, most of them large, whose layouts the scripts could not read, some figures were read directly from the statements and the debt note.
- **Townships.** Most of the townships are in Michigan. Townships often carry little or no debt and large balances, so their scores run high. In Illinois and Michigan a township can overlap cities that are also scored. Where a state has several townships with one name, the county is shown in parentheses. Townships use their county's home value and employment figures.
- **Not covered.** About 760 general purpose reports in the archive are scanned images (595 of them from Illinois and 132 from Kansas) and were not added in this pass. About 700 more could not be read with every figure tied out.

### December 22, 2026: explanations, colors and sorting

- Each of the five indicators has an information button that says in plain language what it measures, why it matters and how to read it. The financial terms have one-sentence definitions. The text is in `ABOUT` and `TERMS` in `index.html`.
- Indicator bars are colored by that indicator's own share of points (green 70% or more, yellow 50% to 69%, red below 50%). They used to take the color of the total score.
- Negative balances are shown in red with a minus sign. Each government's page names its strongest and weakest indicators.
- The list can be sorted by name, state, category or score.
- The figures for the 25 highest and 25 lowest scoring big cities were compared again with the statements in their FY2025 reports. The three General Fund figures, expenses, revenues and unrestricted net position matched for all 50. Long-term liabilities were adjusted for seven (Hayward, Houston, Laredo, Long Beach, Rancho Cucamonga, Thousand Oaks and Vancouver, WA) to take out items that are not long-term debt or employee benefits; only Laredo's score changed, from 26.9 to 27.4.
- Known inconsistency: the California, National, Smaller Cities, Additional and LTL Extracted sheets include claims and some other long-term obligations in long-term liabilities. The FY2025 New Entities sheet leaves them out where the report lists them separately.

### December 23, 2026: Puerto Rico

- **Added.** 57 municipios with FY2025 financial statements, scored with the standard GAAP method and appended to `FY2025 New Entities`. All 57 reports in the archive's PR folder that belong to a municipio are included; three municipal housing project reports are not.
- **Home prices.** Zillow has no Puerto Rico data, and the Federal Housing Finance Agency publishes only one index for the whole island. Every municipio uses that index (all-transactions, not seasonally adjusted: 228.64 in 2024 Q2, 257.96 in 2025 Q2). The 12.8% gain earns the full 10 points everywhere.
- **Pensions.** Cataño, Cayey, Guayama, Salinas, Toa Alta and Vega Baja leave out the pension liability because the retirement system had not supplied it. It is estimated at 14.5 times FY2024 PayGo benefit payments, the median ratio among 49 municipios that report the liability (most fall between 12 and 17). The estimate is added to long-term liabilities and subtracted from unrestricted net position. Many other auditors could not verify the pension figures; those pages say so.
- **Employment and population.** BLS LAUS by municipio, June 2024 to June 2025, and Census estimates for July 1, 2025.
- **Map.** Puerto Rico is drawn in an inset, enlarged and not to scale.

### December 24, 2026: townships (Batch 7)

- **Added.** 227 townships with FY2025 GAAP financial statements: 169 in Michigan, 53 in Illinois and 5 in Pennsylvania. They are appended to `FY2025 New Entities` and scored with the standard method. As for the townships already on the map, each uses its county's Zillow home value and county employment, with the one-year changes aligned to the report's fiscal-year-end month. The map now shows 8,000 governments, including 962 townships.
- **Names.** Where the Census list has more than one township with the same name in a state, the county is shown in parentheses. MI Homer Township (Midland County) also carries its county because the map already has a Homer Township in Calhoun County. The file named MI Millen Township is the report of Mitchell Township, Alcona County. IL Champaign Township 2025.pdf and IL Champaign City Township 2025.pdf are the same report of the Town of the City of Champaign, scored as Champaign City Township.
- **Not added yet.** Township reports on a cash, modified cash or regulatory basis (330 files) and scanned or image-only reports (436 files) are listed on the workbook's `Skipped` sheet and are kept for later review.

### Stockton, CA (Dec. 24, 2026)

Stockton's report for the year ended June 30, 2025 (dated Oct. 20, 2026) was found on the city's website and scored with the standard method. Its $93.8 million of claims payable is left out of long-term liabilities, as for other governments.

### December 24, 2026: non-GAAP and cash-basis reports (Batch 8)

- **Added.** 252 governments whose FY2025 reports are on a cash or modified cash basis, scored with the cash-basis method already used for the other states on `Other States Alt Method`: 215 Illinois townships, 24 Illinois cities and villages, 6 Vermont towns, 5 Wyoming towns, Scooba, Mississippi and Emerson, Nebraska. They are appended after the first 8,001 records with `alt` = `CB`. Townships use their county's Zillow home value and county employment, with the one-year changes aligned to each report's fiscal-year-end month; cities and towns use their own Zillow series where one exists, otherwise the county series, flagged in the notes. The map now shows 8,253 governments, including 1,177 townships.
- **Pension.** The net pension liability is taken from the report, and an overfunded plan counts as zero. A report that shows no pension plan counts as zero. A report that shows the government takes part in a pension plan but gives no net pension liability is skipped.
- **Names.** Hanover Township (Jo Daviess County) and Seward Township (Kendall County) carry their county because the map already has a township of that name in another county. Marion Township (Lee and Ogle counties) and Montgomery Township (Crawford and Woodford counties) are two townships each and carry their county.
- **Not added.** 226 files are listed in `batch8_skipped.csv` and on the workbook's `Skipped` sheet, mostly because the report shows pension participation but no net pension liability.

### Reports in the archive that had not been scored (Dec. 24, 2026)

- **Added.** 67 larger cities and counties (population of 50,000 or more) whose FY2025 reports were in the archive but could not be read automatically. They are appended to `FY2025 New Entities` and scored with the standard method. The map now shows 8,320 governments.
- **Checks.** The figures were read from the four main statements, by text recognition where the pages are images. Each one was then matched to the report text a second time, and the long-term lines on each Statement of Net Position were compared with the lines counted. That comparison added two missed lines, for Loveland, CO and Victoria, TX.
- **Not added.** 29 reports are not on a GAAP basis. Ten files are not a full annual report of the government they are named for: Santa Maria, CA; Yorba Linda, CA; Napa, CA; Carver County, MN; Lackawanna County, PA; Valencia County, NM; Pulaski and Sebastian Counties, AR; McLennan County, TX; and Schenectady, NY. San Buenaventura, CA was already on the map as Ventura.

### December 24, 2026: scanned reports, first subset (Batch 9)

- **Added.** 17 Illinois townships whose FY2025 cash-basis reports are scans with no text layer. The pages were read with OCR (tesseract, with sideways pages turned upright first), and the figures were taken from the OCR text with the same rules as the Batch 8 cash-basis rows. The 17 are scored with the cash-basis method on `Other States Alt Method`, with `alt` = `CB`. As for other townships, each uses its county's Zillow home value (flagged "County ZHVI fallback") and county employment, with the one-year changes aligned to the March 31 fiscal-year end. The map now shows 8,337 governments, including 1,194 townships.
- **Subset.** This is a small first pass at the scanned reports. 42 of the shortest scanned Illinois township reports were chosen, and 17 were scored. One file was skipped because the OCR was unreadable, and two because the report shows IMRF participation but no net pension liability. The other 22 were read by OCR but not reviewed in this pass and are left for later.
- **Names.** New Salem Township (Pike County) carries its county because the map already has New Salem Township (McDonough County). IL Crooked Creek Township 2025 (2).pdf is the Cumberland County township; the plain-named file is the Jasper County township of the same name.
- **Not checked by a person.** As with the other new rows, the notes say no figure was checked by a person. Five of the 17 were compared with the scanned pages afterwards; see `batch9_spotcheck_notes.md` in the batch output.

### Late-filer search (Dec. 24, 2026)

- **Added.** Eight governments whose FY2025 reports were found on a city or state auditor website, or in the archive's duplicates folder: Lacey, WA; Yorba Linda, Napa and Santee, CA; Centennial, CO; Murray, UT; and Carver and Dale Counties. They are scored with the standard method. The map now shows 8,345 governments. The figures were taken from the reports by an automated reader; the government-wide totals were checked against each other, and the fund figures were not checked a second time.
- **Added later the same day.** Rankin County, MS and Bucks County, PA, from reports added to the archive. The Bucks report is a scan, so its figures were checked against the page images.
- **Also added.** McLennan County and Wylie, TX; Carmel, IN; Parker, CO; and Edina, MN, from full reports added to the archive. The earlier McLennan file held only the Single Audit report. Carmel's published water utility net position looks wrong; the published figure is used, and a correction would add about 3 to 4 points.
- **Last three.** Palm Bay, FL; Gaithersburg, MD; and Minnetonka, MN, from reports added to the archive. The copy of the Palm Bay report has no auditor letter, so its figures may not be audited.
- **Danbury, CT**, from a report added to the archive. Its bond anticipation notes ($155.3 million) are counted as debt.
- **Also added.** Stamford, CT; Quincy, MA; Oak Park, IL; and Otter Tail County, MN, from reports added to the archive. Bayonne, NJ was added with the New Jersey method. Its audit gives no retiree health liability for most city retirees, so its score may run high.

### Weekly update script (Dec. 24, 2026)

- **Added.** `scripts/weekly.py` and `WEEKLY.md`. The script reuses the readers in `scripts/extract` and holds a report for review unless every figure ties to a statement total.
- **Test.** 220 governments already on the map were picked at random and their reports were read again. The script accepted 178 and held the rest. Of the 178, 172 matched the published figures, 5 had small differences, and 1 (Talladega County, AL) differed by more than a point. The published figures mostly came from the same readers, so this is not an independent check.
- **Corrected.** That test and a reread of similar Alabama reports showed that warrants payable, which are long-term debt in Alabama, had been missed for two counties. St. Clair County's long-term liabilities went from $35.1 million to $67.2 million and its score from 76.8 to 68.9. Talladega County's went from $17.6 million to $30.9 million and its score from 98.5 to 96.6.

### Added, corrected and removed (Dec. 25, 2026)

- **Added.** 495 governments: 471 by `scripts/weekly.py` and 24 read by hand, because the script could not tie every figure in those reports. The map now shows 8,854.
- **Corrected.** Claremont, CA (its unrestricted net position is a deficit; 74.1 to 70.5), Sequatchie County, TN (revenues; the score is unchanged at 82.4) and Monroe County, GA (the earlier figures came from another entity's report; 52.7 to 82.7).
- **Removed.** Lorain County, OH, because no FY2025 report for it was found.
- **Unaudited data.** Reports without an auditor's opinion are scored, and the government's page and the list say that the score is based on unaudited data. `scripts/opinions.py` looks for the opinion in each linked report and records the result in `data/opinion_check.json`. On December 26, 2026, twenty governments had the note: 18 in Arkansas, where the state's report labels the statements unaudited, plus Palm Bay, FL and Libby, MT, whose reports have no auditor's opinion.
- **Not scored.** Milan, TN transferred out its utilities, which leaves negative revenues. In the Natchitoches, LA report, the printed unrestricted net position appears to include the city's capital assets.
- **Late filers.** Methuen, MA and Grady County, OK came off the list. Grady County reports on a regulatory basis and is not scored.

### December 26, 2026: committed balances, claims and landfill costs

- **Committed balances.** The General Fund indicator now counts committed balances along with assigned and unassigned ones. The scale did not change (no points at 2% of spending, full points at 32%). A committed balance was accepted only when the fund balance lines on the balance sheet add up to the General Fund total. It was read for 7,748 of the 7,889 governments scored with the standard method, and 2,392 of them have one. The other 141 were unreadable at first; all but one (Washington County, VT, whose report does not use these terms) were read later that day, see below.
- **Long-term liabilities.** One definition now applies to every government (see Method). Claims or landfill closure costs were added for 993 governments. Another 365 totals were corrected, mostly because the part due within a year had been missed.
- **Not settled.** For 156 governments the Statement of Net Position could not be read again, so claims and landfill costs were not checked. For 124 others a total could not be fully confirmed; the earlier figure was kept, with claims or landfill costs added for 18 of them. Pollution cleanup and asset retirement obligations are treated as they were before.
- **Cash-basis governments.** Committed balances were added for 41. Kansas and New Jersey scores do not change, because their fund balance figure already covers the whole available balance.
- **Effect.** 1,506 scores changed: 939 rose and 568 fell by any amount. The median standard score went from 81.6 to 82.1. Green went from 6,212 to 6,347, yellow from 1,925 to 1,871 and red from 717 to 636. Assigned or unassigned balances were corrected for 28 governments.
- **Check.** 70 committed balances were compared with the reports again, 45 of them the largest score increases, and all matched. Every score was recomputed in the workbook and equals the map. The changes are on the workbook sheet `Changes Dec 26 2026`.

### December 26, 2026: more governments, and a recheck of the standard scores

- **Added.** 309 governments whose FY2025 reports were in the archive but could not be read before: 210 with GAAP statements (`FY2025 New Entities`) and 99 on a cash or modified cash basis (`Other States Alt Method`). They are 284 cities, towns, villages and boroughs, 20 townships and 5 counties and parishes; the most are in Illinois (67), Maine (60), Iowa (30), North Carolina (22) and Connecticut (21). The map now shows 9,163 governments.
- **How they were read.** A third reader (`scripts/extract/third.py`) returns a figure only if it fits the arithmetic of its statement: net position lines add to the total, revenues less expenses give the change in net position, and fund balance lines add to the General Fund total. Scanned or garbled pages were read by text recognition and had to pass the same checks. The accounting basis comes from the auditor's opinion (`scripts/extract/run_archive.py`). Cash-basis figures were read by `scripts/extract/cash.py` or by hand, and a report that shows a pension plan but no pension liability was not scored.
- **Recheck.** The third reader was run on all 7,748 standard-method governments with a report. 74 governments were corrected (sheet `Corrections`). In about half of them the total of general revenues had been taken as total expenses, or business-type activities were left out or counted twice. 31 scores changed; the largest changes are Cody, WY (77.8 to 94.4), Douglas County, NV (82.7 to 68.4) and Beaver, UT (58.3 to 70.9). The rule that caused the error is fixed.
- **Remaining committed balances.** 139 of the 140 still unread were read by text recognition or from the page itself, and each General Fund column was checked against its total. Doing so also corrected misread assigned or unassigned balances for 17 governments, such as Emery County, UT and Biloxi, MS. 26 scores changed, among them Wake County, NC (28.7 to 58.7), Nampa, ID (46.7 to 76.7), Seattle, WA (48.7 to 62.5) and West Valley City, UT (80.2 to 68.1).
- **Connecticut.** Planning regions have no map position in the reference data, so a town without its own position is placed at the average position of the region's other governments and marked approximate.
- **Not scored yet.** The remaining reports in the folders wait for a figure that ties to its statement, county employment, home values or a pension liability.

### December 26, 2026: scanned reports, and a check for the wrong column

- **Added.** 109 more governments, all from reports with scanned or garbled pages: 36 with GAAP statements and 73 on a cash or modified cash basis. Most are Illinois townships and villages. The map now shows 9,272 governments.
- **How they were read.** The statement pages were read by text recognition twice, the second time with the ruled lines removed from the image. `scripts/extract/cash.py` has a mode for scans, which refuses a figure that does not fit its statement. A figure on which the two readings disagree was not used. Every debt, pension and General Fund balance in the cash-basis set was compared with a second place in the report or read from the page.
- **Wrong column.** Reading the scans showed a kind of error that the earlier checks could miss: a figure that covers governmental activities only, or that takes in a component unit such as a school board. `scripts/columns.py` now looks for it. All 8,135 standard-method governments were checked and 16 were corrected, among them Dinwiddie County, VA (84.2 to 89.2), Cankton, LA (55.7 to 65.5) and Burnt Prairie, IL (77.0 to 67.2).
- **Balances stored as zero.** Every General Fund balance stored as zero was compared with its page. Five were wrong and were corrected: Rockwell, NC (57.7 to 87.7), De Beque, CO (69.7 to 99.7), Carmi Township, IL (57.0 to 87.0), Homer Township, IL (55.1 to 95.1) and Faith, SD (48.0 to 57.0). Cuba, NM, Opa-locka, FL and Presidio, TX really are zero.

### December 26, 2026: reports finished by combining readings, and a check of revenues and expenses

- **Added.** 90 more governments: 79 cities, towns and villages, 4 counties and 7 townships, the most in North Carolina, Tennessee, Illinois and Colorado. Each had figures proven in one reading of its report and missing in another, or a statement of activities that could not be read before. Every figure was compared with the statement page before the government was added, which corrected 22 of the 90. The map now shows 9,362 governments.
- **Revenues and expenses.** `scripts/activities.py` reads the total rows of the statement of activities by itself and compares them with the published figures. For 5,142 of the 8,225 standard-method governments the statement proves them right, and for the rest the text could not be read well enough for this check. 13 governments were corrected: a component unit was included (for example Sweetwater County, WY, 95.6 to 87.0, Clay County, WV, 53.5 to 46.2, and Beverly, WV, 59.5 to 91.4) or business-type activities were left out (Westfield, IN, 61.5 to 72.2, and Newton, MA, 47.6 to 52.8).
- **Not settled.** Published revenues usually include special and extraordinary items, such as hurricane losses or the transfer of a utility. Pittsboro, NC, Mountain House, CA and a few others are scored without them. Leaving them out everywhere would change about 20 scores, the most in Rutherford County, NC (about 5 points).

### December 26, 2026: long-term liabilities read line by line

- **Added.** 40 more governments: 39 cities, towns and villages and 1 county (Des Moines County, IA), the most in Maine, Utah and North Carolina. Their total long-term liabilities could not be proven before. A new reading takes every line of the liabilities section and counts only if the lines add up to total liabilities. The lines were then looked over by hand, which corrected 16 of the 40. The map now shows 9,402 governments.
- **Corrected.** The same reading confirmed the published long-term liabilities of 4,510 governments and found 7 totals that left out a landfill, leave, pension or claims line: Catron County, NM (81.8 to 80.6), Wellington, UT (52.6 to 51.2), Independence, MO (45.6 to 44.8), New Castle County, DE (59.3 to 59.1), and Estelline, SD, New Trier Township, IL and Normal Township, IL, whose scores did not change.

### December 26, 2026: reports that lacked one item

- **Added.** 81 more governments: 71 cities, towns and villages, 4 counties and 6 townships, the most in Louisiana, Tennessee and North Carolina. All but one figure had already been proven for each. The missing one was taken from the statement page and accepted only if it tied to the lines around it, for example expenses and the change in net position giving revenues. Every other figure was compared with its page again, which corrected 16 of the 81, plus two more after `scripts/columns.py` was run. The map now shows 9,483 governments: 8,346 scored by the standard method and 1,137 by the alternative one.
- **Subtraction.** Two General Fund figures come from subtraction because the scan is unreadable: the unassigned balances of Palmer Lake, CO and Westbrook, ME.

### December 26, 2026: reports that lacked long-term liabilities

- **Added.** 41 more governments: 38 cities, towns and villages, 2 counties and 1 township. Every other figure was already proven, and the liabilities were added up line by line from the statement of net position. The largest are Pawtucket, RI (34.0) and Kannapolis, NC (59.6). The map now shows 9,524 governments: 8,387 scored by the standard method and 1,137 by the alternative one.
- **Pawtucket.** Its $40 million of bond anticipation notes is counted as long-term debt, because bonds are meant to replace it.

### December 26, 2026: asset retirement and pollution cleanup costs

- **New rule.** Asset retirement obligations and pollution cleanup (remediation) now count as long-term liabilities for every government scored by the standard method, including the part due within a year. Before, they counted only where a report had already combined them with other long-term liabilities. Deferred outflows for asset retirement and money restricted for opioid remediation are not liabilities and are left out.
- **Corrected.** Every report was searched for these costs, and 120 published totals left them out. Each amount was read from the statement of net position or its note, and the published total was rebuilt from the statement lines to make sure that the cost was not already in it. Eight totals also differed in other lines and were replaced by the sum of the statement lines: Austin, TX, Tucson, AZ, Cincinnati, OH, Riverside, CA, Riverside County, CA, Cambridge, MA, Morgan City, LA and Anacortes, WA.
- **Claims and landfills.** The same check found 13 totals that left out a claims or landfill line that the rule already covered, such as Columbia County, FL (79.9 to 78.5) and Santa Barbara County, CA (74.9 to 74.4). They were corrected too.
- **Effect.** 90 scores changed and all of them fell, most by less than one point. The largest changes are Burlington, IL (63.9 to 50.6), Peoria, IL (51.1 to 46.4), Grand Haven, MI (84.3 to 80.7), Dalton, GA (90.2 to 87.5) and North Chicago, IL (57.1 to 54.4). Peoria moved from yellow to red and Silvis, IL from green to yellow.
- **Not proven.** For 1,282 of the 7,664 totals tested, the lines of the statement could not be read well enough to prove the total this way. Those with a cleanup or retirement line were checked by hand.

### December 26, 2026: 85 governments that waited for county employment

- **Added.** 85 governments whose figures were ready except for county employment. Every figure was compared with the labels in the report, doubtful ones were read on the page, and eleven governments were corrected before they were published. Five of those had figures that left out a fund type or a liability: Sparland, Standard and McNabb, IL, Seymour, MO and Hartsville-Trousdale County, TN.
- **Still waiting.** Ten have an October fiscal year end: Hinesville, GA, Evergreen Park, IL, Raytown, Raymore, Webb City and Platte City, MO, and Plaquemine, Lafayette, New Iberia and Franklinton, LA. BLS published no local employment for October 2025 because of the federal shutdown, so the one-year change cannot be calculated. Philip, SD, Angoon, AK and Circleville, UT have no Zillow home value.

### December 26, 2026: employment of the municipality itself

- **New rule.** Where BLS publishes employment for the municipality, that is used instead of the figure for its county. BLS covers places of about 25,000 people or more and all New England towns.
- **Effect.** 2,189 governments now use their own employment. 143 scores changed, 72 up and 71 down, and no color changed. The largest changes are Cyr, ME (97.2 to 95.0), Beaver Cove, ME (98.6 to 96.9), Kingsbury, ME (98.4 to 100.0) and Bowerbank, ME (93.3 to 94.7). Most scores do not move because employment grew in both the municipality and its county, which earns full points either way.

### December 26, 2026: source notes

- **Outdated notes.** Notes for New York, NY, Wilmington, DE, Billings, MT, Albuquerque, NM, Casper, WY and Homer Township, IL were written before committed General Fund balances counted, and now say that they do. No score changed. New York still gets no points for this indicator, because its committed balance is 1.8% of spending and points begin at 2%. Its note also says that the city used $3.8 billion of its surplus to prepay the next year's debt service costs, which are not counted.
- **Corrected.** Paradise Township, IL now counts its committed balance of $7,231. Its score stays at 100.
- **Reviewers.** Source notes can be edited on the reviewer page. `scripts/correct.py` applies the approved text and keeps the old text on the Corrections sheet.

### December 26, 2026: 99 cash-basis governments that waited for county employment

- **Added.** 99 governments, scored by the cash-basis method, whose figures were ready except for county employment: small cities, villages and townships in Illinois (64), Oklahoma (15), Missouri (11) and Iowa (8), and Belmont, WV. Each report was checked again for its accounting basis, debt and pension liability before it was added, and the debt of Waurika and Mountain Park, OK, Lathrop, MO and Hutsonville, IL was corrected.
- **Still waiting.** Dewitt Township, IL has no home value.

### December 26, 2026: 51 larger governments read by hand

- **Added.** 51 governments with more than 10,000 people whose reports the script could not read, from North Hempstead, NY (237,692) to Jesup, GA (10,235). The figures were read from the statements. Each was accepted only if the General Fund balance lines add to the fund total and the long-term debt includes the part due within one year.
- **Names.** Grove City, OH is now shown with its full name; the Census list calls it Grove. The town and village of Harrison, NY share one report, which is used for the village.
- **Still waiting.** Glynn, Emanuel and Tattnall Counties, GA, Enterprise, AL, Festus, MO and O'Brien County, IA have complete figures but no county employment or home value yet. Russellville, AL is left out because the net position lines in its report do not add to the total.

### December 26, 2026: first weekly recheck, and 11 larger cash-basis governments

- **Weekly recheck.** All 28 sources, the Clearinghouse and the state sites, were checked again. The new reports gave 7 new governments, all in Alabama.
- **Added on the cash-basis method.** 11 governments with more than 10,000 people, from Lincoln County, SD (75,244) to Spencer, IA (11,418). The figures were read from the statements and notes. Debt, pension and leave figures come from the notes, because cash-basis statements leave them out.
- **Still waiting.** Pettis County, MO, Grundy and Wayne Counties and Mokena, IL, Robertson County, TX and Carroll, IA have complete figures but no county employment yet. De Witt County, IL has no home value.

### December 26, 2026: late filers list checked

- **Taken off.** McCracken and Scott Counties, KY. The state auditor posted both 2025 audits on December 1, on a search page that the collector did not read. It now reads that page, which gave 8 more Kentucky county audits. These counties report on the state's regulatory basis, so they are not on the map yet.
- **Reworded.** Augusta-Richmond County, GA and Penobscot County, ME are past the federal date, but their state deadlines run to the end of the year.

### December 27, 2026: 64 Kentucky counties

- **Added on the cash-basis method.** 64 Kentucky counties, which report on the state's regulatory basis. Daviess, Hardin, Kenton and Warren Counties were already scored this way. With Boone and Campbell Counties and Lexington-Fayette, which use GAAP, 71 of the state's counties are now on the map.
- **Pensions.** The reports show that the counties take part in the County Employees Retirement System but not what they owe. The figure is the fiscal court's share, nonhazardous plus hazardous, from the state's June 30, 2025 schedule (link on the workbook's `Sources` sheet). County clerks, sheriffs and attorneys listed as separate employers are not included.
- **How they were read.** By script from the Statement of Receipts, Disbursements and Changes in Fund Balances. Receipts, disbursements and fund balances had to add up for the General Fund and for the total column. Self-insurance funds shown after the total are left out. Debt had to agree with the opening balance plus additions less payments. The script gave the published figures for the four counties already scored.
- **Added to debt.** Short-term notes owed at year end (Jessamine and Trimble), leases listed outside the debt table when they are 1 percent of revenue or more (10 counties), and landfill closing costs (Hancock, McCracken and Nelson). Pike County's landfill estimate of $14.0 million is not counted because the report does not give the share owed so far.
- **Corrected.** Hardin (92.0 to 91.4) and Daviess (93.8 to 93.6) Counties now count landfill closing costs.

### December 27, 2026: 19 governments scored with state pension schedules

- **Added on the cash-basis method.** 11 Nebraska counties (Dawson, Gage, Lincoln, Madison, Otoe, Platte, Saunders, Scotts Bluff, Seward, Washington and York), Malheur County, Tillamook and Junction City, OR, Monroe and Jefferson Davis Counties, MS, Pinedale, WY, and Gentry and Paris, AR.
- **Pensions.** The Nebraska, Oregon, Mississippi and Wyoming reports show a pension plan but not what is owed, so the figure comes from the state retirement system's schedule (links on the workbook's `Sources` sheet). The Nebraska county plan is overfunded and counts as zero. Gentry and Paris give their pension liabilities in the notes.
- **Revenue.** Sales of property, insurance recoveries, loans and investments cashed in are not counted.
- **Added to debt.** Malheur County's landfill closing cost ($173,405) and Otoe County's equipment lease ($403,922).

### December 27, 2026: 13 Arkansas cities scored from state reviews

- **Added on the cash-basis method, marked unaudited.** Ashdown, Bay, Bono, Booneville, Brookland, Charleston, Earle, Hamburg, Leachville, McCrory, Nashville, Parkin and Tontitown. Their only 2025 report is an Arkansas Legislative Audit review with limited procedures, whose schedules are labeled unaudited. Each city's page and the list carry the unaudited note.
- **Figures.** Every column of the summary schedule was added up again and agreed with the printed totals. Transfers, borrowing and money moved to or from the water and sewer funds are not counted. Those funds are not in the reviews. Firefighter pension trust funds are left out of revenue.
- **Pensions.** From the state schedules for APERS (June 30, 2025) and LOPFI (December 31, 2024). Earle's figure adds $25,351 for its own firefighter plan. Separately listed fire districts and area fire departments are not included.
- **Parkin.** The city owed $122,542 in unpaid federal payroll taxes, which its page mentions but which are not counted as debt.
- **Notice on the page.** The yellow notice now reads "Scoring inputs collected with AI and not yet manually reviewed."

### December 27, 2026: 122 more Arkansas governments, and both scoring systems explained

- **Added on the cash-basis method, marked unaudited.** 121 cities and towns and St. Francis County, all from Arkansas Legislative Audit reviews with limited procedures. The city figures follow the rules used for the 13 cities above, and every column was added up again. Hackett, Knobel and Murfreesboro have $1 rounding differences. Fourche's printed General Fund cash is off by $314.
- **Restated balances.** For Cotton Plant, Dyess, Haynes, Jericho and Norman, the report restates the General Fund as a deficit because it owed money to the IRS or to other funds. The restated figure is used, and each page says why.
- **Pensions.** Places not listed in the state schedules have no pension liability counted. Separately listed rural or community fire departments are left out.
- **Names.** Fredonia (Biscoe) uses the report's spelling. The Census list has "Briscoe". `scripts/cashrows.py` now accepts an optional `name` for such cases.
- **Not added.** The Warren file on the state's 2025 list is its 2024 report.
- **Scoring tables.** The page now shows the standard system's five indicators as well as the cash-basis system's four, each with a total of 100. The New Jersey property value scale used to have its own row, which made the points look like 110. No score changed.
- **Indicator names.** Three names in the standard table now say "Government-wide" or "Unrestricted" and use the accounting terms. The calculations are the same. The tables now say "No points at or below"; the liabilities rows are marked "at or above", because more liabilities earn fewer points.

### December 29, 2026: 19 governments whose reports had been in the wrong folder

- **Added on the standard method.** Columbus, GA, Starr County, TX, Belchertown, MA, Pocomoke City, MD, Whitewater, WI, and ten Puerto Rico municipios: Añasco, Cidra, Coamo, Corozal, Loíza, Manatí, Naguabo, Santa Isabel, Utuado and Yauco. Their reports had been filed with special districts or schools in the archive.
- **Puerto Rico.** Home values are the island-wide FHFA index. The auditors gave an adverse opinion on the government-wide statements of Yauco, no opinion on those of Coamo, Santa Isabel and Utuado, and qualified opinions on those of Añasco, Cidra, Corozal, Loíza and Naguabo, mostly over pension or capital asset figures. Only Manatí's were unqualified. The General Fund opinions of Loíza, Santa Isabel, Utuado and Yauco were also qualified. The pages describe these problems. Manatí's long-term liabilities are the lines on its Statement of Net Position ($38.2 million); the total in its note is $35.9 million.
- **Added on the cash-basis method.** Ruleville, Gattman, Mantee and Tremont, MS. Ruleville's and Tremont's pension liabilities come from the state's June 30, 2025 schedule. Gattman, Mantee and Tremont are marked unaudited because their statements were only compiled.
- **Ruleville.** Its General Fund balance leaves out $5,974 of restricted money, so it is -$1,266.
- **Not added.** Mayersville, MS. Its accountant found altered bank statements and misappropriated money, and did not audit the figures.

### December 29, 2026: Owensville, IN removed

The report filed under the town's name in the Federal Audit Clearinghouse is the Owensville-Montgomery Township Fire Protection District's, so its score (67.2) was the fire district's. The town has no FY2025 report in the archive. The opening text of the other reports was then compared with the government's name, and no other mismatch was found.

### December 29, 2026: 66 cities moved to their Census county

- **What was wrong.** A city's county decides which county's employment is used when the Bureau of Labor Statistics publishes none for the city itself. Counties had been taken from Zillow, which put 66 cities under a neighbouring county or another county that they reach into. They now use the county in the Census Bureau's 2026 Government Units list.
- **Virginia.** Two more were corrected the same day: Saint Paul is in Wise County, not Russell County, and Falls Church is an independent city, so it uses its own employment and not Fairfax County's.
- **Home values.** Springfield, MI, Bristol, WI, Lakewood, IL and Ivanhoe, TX had the home values of a place with the same name elsewhere in the state. They now use the home values of their county, as does Pelzer, SC, which already used a county's. If Zillow publishes a series for the city itself, that should replace the county's.
- **Effect.** The largest changes are Bells, TN (62.5 to 72.5), Limon, CO (87.9 to 83.7) and Yoakum, TX (85.7 to 83.0). Every change is on the workbook's `Corrections` sheet. `scripts/correct.py` has a new `county` section for changes of this kind.

### December 30, 2026: six stressed scores corrected

The figures behind the scores below 50, and those of 99 or more, were compared again with the reports in the archive. Six scores changed. The old and new figures are on the workbook's `Corrections` sheet.

- **District of Columbia** (37.6 to 62.4). The report is in thousands, and the committed General Fund balance of $3,491 million had not been multiplied by 1,000.
- **Jim Wells County, TX** (48.2 to 54.1). Unrestricted net position of $11.8 million had been read as $11.
- **Milwaukee County, WI** (36.8 to 34.0). $40.0 million listed as restricted had been counted as committed.
- **Reno, NV** (45.3 to 46.2). The figures were those of fiscal year 2024.
- **Natchez, MS** (28.5 to 27.4). Four figures had been misread from the scanned pages.
- **Springfield, MA** (44.9 to 45.1). Long-term liabilities included warrants payable and counted workers' compensation twice.

### December 30, 2026: fiscal year 2026 scores

- **Latest available score.** The map now shows each government's newest report that could be scored. 1,876 governments have an FY2026 score, 1,608 by the standard method and 268 by the cash-basis method, and 473 of them were not on the map before. The other 8,647 keep their FY2025 score. No existing FY2025 score changed.
- **Choosing a year.** A menu shows the map for one fiscal year, and a government with more than one score has a button for each year. "Compare years" sets two years side by side, and the list can be sorted by the change from the year before. No change is shown where the two years use different scoring systems. The older years are in `history.json`, which `scripts/latest.py` writes.
- **How they were read.** By the scripts used before, a new reader for statements of activities printed over two facing pages (`scripts/extract/facing.py`), and by hand from the statements where one figure did not tie. It agreed with all 242 scores it was tested against. Scanned reports were read by text recognition, and no scan was added without reading its statements.
- **Not scored yet.** 526 reports. 206 are scans whose figures could not all be tied out. 13 are Missouri cities in LAGERS, which does not publish what each employer owes. Most of the others lack a figure that ties. Where such a government has an FY2025 score, it stays, and the page says that a newer report exists. `data/reports_seen_2026.csv` gives the reason for each report.
- **Pension figures from outside the reports.** Many cash-basis reports name a pension plan without saying what is owed. For Illinois the figure comes from the annual financial report each government files with the state Comptroller (code 503), which covers the Illinois Municipal Retirement Fund at December 31, 2025 and any police or fire plan. The filings are self-reported. General Fund spending and fund balance, and in most cases revenue and debt, were matched between the filing and the audit before the filing was used. For Oklahoma, Oregon and Iowa the figure comes from the state systems' June 30, 2025 schedules. Oklahoma's public employees' system was overfunded, so it adds nothing. Governments whose reports show only Social Security, a 401(k)-type plan or no plan have no pension liability counted.
- **Texas reports from EMMA.** Six FY2025 reports were added: Elmendorf, Magnolia, New Fairview, Rockdale, Rusk and Shiner. Magnolia's copy is marked as a draft, and its page says so. Elmendorf's FY2026 report was scored on December 31, once its county employment was available.
- **Employment.** The download for FY2026 was finished on December 31 from the BLS bulk files (`download.bls.gov/pub/time.series/la/`), which agree with every figure downloaded earlier. 81 more governments now use their own BLS figures; one score changed (Holland, MI, 90.8 to 91.2). Where BLS publishes nothing for a municipality, its county is used. `data/county_jobs_2026.csv` now holds every county.
- **Connecticut.** Bridgeport, Stratford and Stafford were added on December 31. The reference data lacked the code of the Greater Bridgeport Planning Region. Stafford has no Zillow series, so it uses the average of the 33 towns in the Capitol Planning Region that have one. BLS shows employment falling about 7% in the typical Michigan county and 5% in Connecticut in the year to June 2026, which lowers scores there by 3 to 5 points on average.
- **Checks.** Every score was compared with FY2025, and the largest changes were read against the reports. Seven were corrected: Belleville, IL, Anderson County, TN, Dinwiddie County, VA, and Calumet, Plainwell, Trenton and Allen Park, MI. Most had taken in a component unit or left out a fund type.


### December 30, 2026: 28 scanned Illinois townships (Batch 10)

- **Added.** 28 Illinois townships with a fiscal year ended March 31, 2025, from scanned reports: 27 on the cash-basis method and Fenton Township on the standard method. The map now shows 10,520 governments.
- **Checks.** Every report figure was read by OCR and then matched against a second OCR reading or the page image; Wilton Township's receipts were corrected to $364,266. Home values and jobs match the figures used for other townships in the same counties. None of the reports shows a pension plan. No figure was checked by a person.

## December 27, 2026: one city button and a state filter

The Big City and Small City buttons are now one button, Cities, Towns & Villages, and lists and detail pages use the same category. `entities.json` and the workbook still record the two size groups. A new State menu limits the map, list and totals to one state and zooms the map to it; clearing a search returns to the chosen state.

### December 31, 2026: test on 11 cities with a credit event

The current scoring system was applied to the last fiscal year that ended before each event, with home values and jobs for the same 12 months. These scores are not on the map. The About page summarizes the result.

| City | Event | Fiscal year end | Score |
|---|---|---|---|
| Fairfield, AL | Chapter 9, May 2020 | Sept. 30, 2019 | 20.0 |
| Chester, PA | Chapter 9, Nov. 2022 | Dec. 31, 2021 | 20.0 |
| Harvey, IL | sought distressed status, Oct. 2025 | April 30, 2021 (latest found) | 20.0 |
| Sterlington, LA | missed debt payments, Dec. 2018 | Dec. 31, 2017 | 21.6 |
| New Orleans, LA | needed a loan to meet payroll, Oct. 2025 | Dec. 31, 2024 | 22.7 |
| Jeanerette, LA | state fiscal administrator, March 2018 | June 30, 2017 | 23.9 |
| West Haven, CT | Tier IV state oversight, May 2022 | June 30, 2021 | 26.4 |
| Hartford, CT | state oversight, 2017 | June 30, 2017 | 34.9 |
| Bogalusa, LA | vote for a fiscal administrator, Jan. 2025 | Dec. 31, 2022 (latest found) | 46.5 |
| Clayton, LA | vote for a fiscal administrator, Oct. 2018 | June 30, 2018 | 47.9 |
| Highland Park, MI | asked for a state financial review, April 2023 | June 30, 2022 | 59.7 |

- **Checks.** The figures were read from the statements themselves, except Hartford's, which were compared with the management discussion in the same report.
- **Late audits.** The audits for Fairfield, Chester, Jeanerette, West Haven, Hartford, Bogalusa and Clayton were finished after the event. The auditors gave no opinion on Sterlington or Jeanerette, or on most of Chester's statements.
- **Not scored.** Clarence, LA (no 2017 or 2018 report), Newville, PA (no audit since 2015) and Marion, OH (latest audit found is 2021, cash basis, qualified).
- **Limits.** The cities were picked because they had trouble, so this does not measure false alarms.

### December 31, 2026: score labels

The labels for the three score bands are now Healthy (70 and up), Fair (50 to 69.9) and Vulnerable (below 50). They were Healthy, Watch and Stressed. "Stressed" suggested a crisis under way, and "watch" has other meanings in credit ratings and in Ohio law. No scores, cutoffs or colors changed.

## Links to the reports

A government's page has a "View the financial report (PDF)" button when its report is in the project's shared OneDrive folder. `scripts/links.py` picks the file and links it only if at least two of the published figures for that government appear in it (read by text recognition when the PDF is a scan). A few scans that could not be read are linked by file name alone. On December 25, 2026, all 8,854 governments had a link. The result of the check for every government is in `data/link_check.json`, and `data/reports_needed.csv` lists the governments without a link.

Checking the links also found scores that rested on the wrong file. On December 25, 2026, Fulton County, GA and Collin County, TX were rescored from their FY2025 reports (the earlier figures came from another entity's report and from an FY2023 report). Tacoma, WA, York County, ME and Waynesville, MO were updated to the versions of their reports now in the archive. A duplicate entry for Doña Ana County, NM was removed.

### December 31, 2026: late filers from 10,000 people, and court cases

- **Late filers.** Added 165 governments, almost all of 10,000 to 49,999 people. Each had a FY2024 filing in the Federal Audit Clearinghouse at least 90 days late, and no FY2025 or FY2026 report in the clearinghouse (searched live on December 31, 2026), the state sources or the archive. Townships outside New England and New York are left out. Monroe County, PA, Troy, NY and Etowah County, AL came off because their 2025 audits were filed on December 29 and 30.
- **How reliable.** A web search for 13 of the added governments found one (Dover, NH) that had presented its 2025 audit without a federal filing. It was left out. Others like it probably remain.
- **Court cases.** The text of about 16,500 FY2025 reports was searched for judgments, verdicts and settlements of $250,000 or more and at least 10 percent of General Fund spending. The matches were read, and 13 have a note: cases still unpaid or under appeal when the report was finished, or paid after year end. Claims that no court has ruled on are left out, whatever the plaintiff asks for. Reports for fiscal year 2026 have not been searched.
- **Corrected.** Watertown, CT (45.2 to 40.9). The $35.3 million it owed the City of Waterbury under a court judgment was shown in accrued items and had been missed. Long-term claims payable of $3.1 million was added, and $1.3 million that matched no line of the statement was taken out.
- **Parker, CO.** The score is unchanged at 89.9. Its $35.2 million provision for claims has been counted since December 26, 2026, and the source note that said otherwise was reworded.

### December 31, 2026: 12 governments found during the late filers check

- **Added.** Twelve governments whose fiscal year 2025 reports turned up on their own or public meeting websites while late filers were being checked: Hayden and Hailey, ID; Cortlandt, Plattsburgh, the towns of Plattsburgh, Lewiston and Chester (Orange County), Arcadia, Newstead and Eden, NY; New London, NH; and the town of Manchester, VT. The map now shows 10,535.
- **How they were read.** An automated reader took the figures from the web copy of each report. Each was used only after its liability lines, net position, opening balance plus change, and General Fund balance lines added up. No figure was checked by a person.
- **Report links.** Marc added the twelve PDFs to the `General Purpose` archive the same day. `scripts/links.py` found the published figures in each one, and `scripts/opinions.py` found an auditor's opinion in each.
- **Two general funds.** Chester and Arcadia, NY report a second general fund for the area outside the village. The scores use the town-wide General Fund only.
- **Waiting.** North Lebanon Township, PA has its figures ready but no county employment yet. Employment for all twelve is the county's until BLS can be asked for local figures.

### December 31, 2026: 70 late filers with no 2024 or 2025 federal filing

- **Added.** Seventy governments of 10,000 or more people whose newest filing in the Federal Audit Clearinghouse covers fiscal year 2023 or earlier. The first list had missed them because it started from FY2024 filings. The list now has 295.
- **Rule.** Marc decided on December 31, 2026 that a government with no filing in the clearinghouse is counted as late, so its own website need not be searched. Of the 70, 29 had no other evidence of lateness, and for 21 of those the government's website was not opened.
- **Left out.** Hayden, ID (2025 audit found) and nine counties believed to be audited two years at a time: Yankton, Clay, Oglala Lakota and Lake, SD; Bates, Cedar, Perry and Mississippi, MO; and Ramsey, ND. Perry and Mississippi, MO are assumed from similar counties.

### January 1, 2027: scores from 2024 and 2023 reports

- **Added.** 1,251 governments with no scored 2025 or 2026 report: 910 from their 2024 report and 341 from their 2023 report. The map now shows 11,822.
- **Late report deduction.** Marc decided on January 1, 2027 that points come off only where a newer report is past due: 5 if the latest report is for 2024, 10 if it is for 2023. The evidence is the late filers list, so 165 governments have a deduction (123 of 5 points and 42 of 10), and 37 change color because of it. The page shows the financial score, the deduction and the total. The yearly files and workbooks hold the financial score only.
- **No deduction.** The other 1,086 keep the full score. For 153 of them a 2025 or 2026 report is in hand but could not be scored yet, and the page says so.
- **How they were read.** By the scripts used for 2025, and only where every figure tied to a statement total. Home values and jobs are for each report's own 12 months. 209 use the municipality's own employment figures, and the rest the county's.
- **Left out after checking.** 43 governments: 13 whose report belongs to another government of the same name in a different county, 20 with a key figure that is not printed on the pages it was read from, and 10 with a figure that was misread or could not be confirmed.
- **Not scored yet.** About 3,800 older reports. See the next entry.

### January 1, 2027: the remaining 2024 and 2023 reports, and state audit deadlines

- **Added.** 1,048 more governments from the 3,823 older reports that were left: 773 from 2024 reports and 275 from 2023 reports. 337 are on the standard method and 711 on the methods for reports that do not use GAAP, mostly Indiana, Washington, Arkansas, Illinois and New Jersey. The map now shows 12,870. Home values and jobs are for each report's own 12 months; New Jersey property values cover the three years that end with the report's fiscal year.
- **State audit deadlines.** Marc decided on January 1, 2027 that a government also loses the 5 or 10 points if its state requires an audit, even when it is below the federal single audit limit, and the 2025 audit was not filed on time. `data/past_due_2025.json` lists 154 governments in CO, CT, FL, IL, LA, MI, NC, NM, RI, TN and VA with the law, the due date, the evidence and the state page. Each was checked on January 1, 2027: the state's own site shows the earlier audit and no 2025 audit, or marks the 2025 report as delinquent or delayed. The size limits in each law were applied with a margin. 135 of the 154 were already on the map, and 21 of those change color.
- **Totals.** 365 governments have a deduction: 284 of 5 points and 81 of 10. 211 are on the late filers list and 154 under a state rule.
- **Not tested.** Other states have no complete public list of filed audits that we could read, or their limits could not be confirmed, so only the late filers list applies there. Utah had two candidates; both may be under its $1 million limit, so neither lost points. 43 governments that were looked at keep their points; the reasons are in `data/Older_report_scores_2024_2023.xlsx`.
- **Corrected.** Terrell County, TX: 2024 revenue was $7,083,019, not $5,450,728. Its score does not change.
- **Checks.** Columns, activities and opinions were run on both years. They found ten new records with a figure read from one column or missed, all corrected before publishing. 37 Arkansas reports are labeled unaudited by the state, and their pages say so.
- **Still not scored.** 2,671 older reports, listed with reasons in the same workbook. The main ones are reports with no readable statements, scans, Arkansas's short Schedule 1 form (no pension figures), and reports that name a pension plan but give no liability.

### January 1, 2027: county shapes

- Counties are dots, like other governments. With the "Counties" filter on, a "Show county shapes" button draws each county as a shape in its score color. Shapes were the default for part of January 1, but Marc saw lag in Chrome and Edge.
- **Cause of the lag.** Each dot had its own screen reader label and Tab stop. In Chrome and Edge with accessibility support on, which Windows programs can switch on, the page froze for about 27 seconds while loading. The map is now one labeled picture, and the list below it opens every government by keyboard. Do not put labels or Tab stops back on the dots. To test, start Chrome in a visible window; a headless one does not show the problem. Striped shapes use the different scoring system. Gray shapes have no score, have no separate county government, or are hidden by the filters. Other views still use dots.
- `counties.json` (0.22 MB compressed) loads the first time the button is used. Its outlines are already projected, and the page draws them as about ten large paths. The first version drew 3,144 separate shapes and could freeze a slow or busy computer. `scripts/counties.py` builds it from the Census Bureau's 2025 cartographic boundary file, which follows the shoreline. Territories are left out.
- The page matches shapes to scores by state and name. All 2,265 scored counties match. If a newly scored county stays gray, run `scripts/counties.py` again; if it prints the county under "scored counties without a code", add it to `BY` in that script.

### January 1, 2027: four scanned county reports

- **Added.** Garfield County (90.7) and Beaver County (96.8), from their reports for the year ended December 31, 2025. Both are scans with no text, so the weekly script had held them. An automated reader took the figures from the page images, and the liability lines, net position, opening balance plus change, and General Fund balance lines add up in both. No figure was checked by a person.
- **Esmeralda County, NV** (87.2), year ended June 30, 2025, was read the same way from a scan supplied by Marc. Zillow has no home values for the county, so the average of the two adjoining Nevada counties, Mineral and Nye, is used.
- **Piute County, UT** (88.0), year ended December 31, 2025, was read the same way. Zillow's home values for the county start in 2025, so the average of the five adjoining counties (Beaver, Garfield, Iron, Sevier and Wayne) is used.

### January 1, 2027: 55 more governments, and a name filter corrected

- **Added.** 34 from 2025 reports, 3 from 2026, 13 from 2024 and 5 from 2023. The map now shows 12,929. No figure was checked by a person.
- **Name filter.** The weekly script skipped files whose names looked like special districts (words such as Center, Park and Harbor). That also dropped real places, such as Winthrop Harbor, IL; State Center, IA; and Fair Lawn, NJ. A file is now skipped only if its name is not on the Census list either. 30 of the 37 skipped governments were scored.
- **Home values for Alaska.** Zillow has no usable series for ten Alaska governments, so Zillow's statewide Alaska series is used for all ten.
- **Home values from neighbors.** Ten others use the average of adjoining counties or towns: Guadalupe and Harding Counties, Santa Rosa, Vaughn and Mosquero, NM; Baca County, CO; Pomfret and North Canaan, CT; Philip and Hanson County, SD. Woodmont and Fenwick, CT use the city or town they are in. Each page names the places used.
- **Supplied by Marc.** Essex County (35.2) and Middlesex County (36.1), NJ, on the New Jersey method, and Spokane County, WA (89.7), from its 2024 report.
- **Pomfret, CT** was assigned to the wrong planning region in the Census crosswalk. `weekly.py` now uses the Northeastern Connecticut region.
- **Not scored.** Natural Bridge, AL (a form with no statements); Fair Grove, MO, Oak Harbor, OH, and Gas City and Royal Center, IN (pension liability not in the report); West College Corner, IN (USDA debt is mentioned but no balance is given). Old Bridge, NJ was already on the map as Old Bridge Township.
- `scripts/altrows.py` adds governments on the Kansas and New Jersey methods.
- **Union County (61.3) and Camden County (51.8), NJ** were added later the same day from their 2025 and 2024 audits. All 21 New Jersey counties are now scored, and the map shows 12,931.

### January 1, 2027: Lake County, IN

- **Added** (75.3), from its 2025 report, on the cash-basis method. It is the first Indiana county. The report's $1.8 billion of receipts is mostly money held for other governments, so revenue ($328.9 million) is added up fund by fund, without "other receipts" and without the settlement, local income tax distribution and other agency funds.
- **Pensions.** The state plan is $42,825,540 (INPRS schedule, June 30, 2025, unit 582000; the schedule has no names, and the unit was matched by its exact 2018 share and payroll in the county's 2021 report). The county police plan is $6,520,064 (Indiana Gateway statewide pension report, 2025). The Gateway report shows local police plans for every Indiana county.
- **Retiree health.** Marc approved using the last published figure, $311,770,239 at December 31, 2021, because the 2025 report says there is a liability but gives no amount. Without it the score would be 91.1. Replace it if the county supplies a newer one.

### January 1, 2027: state governments
- **Added.** The 50 states, from 171 annual reports for fiscal years 2023 to 2026, on the standard method. They are on the "States" sheet of each year's workbook and have a "States" button on the map, which fills each state's shape with its score color. They are in the "All" list and search, but have no dot. The site's title now says "State and Local Governments".
- **Figures.** Primary government totals. Each figure was compared with a second, separately prepared set; where the two differed, the report decided. Long-term liabilities are the long-term lines of the Statement of Net Position, and the lines were checked against total liabilities. Securities lending, payables, unearned revenue, prizes and short-term notes are left out. New Jersey's "other" noncurrent liabilities are counted in full: they are mostly general obligation bonds, loans, leases and bond premiums.
- **Home values and jobs.** Statewide Zillow home values come from the second set. They were not compared with Zillow's own state file, only with the population-weighted change of each state's counties, which differs by 0.26 points for the typical report. Statewide jobs match BLS for all 169 reports.
- **Late reports.** Arizona, Nevada and Oklahoma have no 2025 report on the state's own website, and the federal deadline was March 31, 2026, so they lose 5 points.
- **New Hampshire.** Its 2023 and 2025 reports were added later the same day (69.9 and 62.4). The June 2022 and June 2025 home values are estimated from the change in Zillow's county values, because the state series was not at hand. Both changes are above the 3% that earns full points.
