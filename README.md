# Fiscal Health Scores for US Local Governments

An interactive map of FY2025 fiscal health scores for 297 US cities and counties. Each government is a dot coloured by score (green 70+, yellow 50–69, red below 50). Hover for the name and score; click for a detail page showing how the five metrics add up and the financial and economic inputs behind them.

## Files

- `index.html` – the whole app (HTML, CSS and JavaScript; loads D3 7.8.5 and topojson 3.0.2 from cdnjs).
- `entities.json` – one record per government: location, inputs, ratios, points, score and source notes.
- `states.json` – US state boundaries (us-atlas 3.0.1, `states-10m.json`).
- `data/FY2025_Fiscal_Health_Scores.xlsx` – the scoring workbook (California, Large cities and Smaller cities sheets, plus Parameters, Skipped and Sources).
- `scripts/build_data.py` – rebuilds `entities.json` from the workbook, geocoding each government with the Census 2024 Gazetteer place and county files.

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
| General Fund assigned + unassigned balance / GF expenditures | 30 | 2% | 32% |
| One-year change in Zillow Home Value Index | 10 | −7% | +3% |
| One-year change in BLS LAUS county employment | 10 | −10% | 0% |

Financial data come from each government's ACFR for a fiscal year ending in 2025 (California from a supplied extraction file; others extracted from reports posted at acfrs.reason.org). The smaller-cities sample was extracted by script and spot-reviewed, a lighter check than the other two samples. See the workbook's Sources and Skipped sheets for details.
