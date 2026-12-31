"""The fiscal year being worked on. FY 2026 means a year that ended in calendar 2026.

Every script takes --year 2026, or the environment variable FISCAL_YEAR. Without either it is 2025, so the older commands work as before.
Each year has its own records (data/fy2025.json, data/fy2026.json ...), workbook, list of files read and link list.
entities.json, which the site shows, is built from them by scripts/latest.py: the newest scored year of each government."""
import os,sys
if '--year' in sys.argv:
    _i=sys.argv.index('--year'); os.environ['FISCAL_YEAR']=sys.argv[_i+1]; del sys.argv[_i:_i+2]   # worker processes read the variable
FY=int(os.environ.get('FISCAL_YEAR') or 2025); PY=FY-1
if not 2022<=FY<=2035: sys.exit(f'--year {FY} is not a fiscal year this project covers')
Y,Z=str(FY),str(PY); y2,z2=Y[2:],Z[2:]
STORE=f'data/fy{Y}.json'; BOOK=f'FY{Y}_Fiscal_Health_Scores.xlsx'; NEW=f'FY{Y} New Entities'
def per(name):
    """a data file that each year has separately; 2025 keeps the original name"""
    a,b=os.path.splitext(name); return name if FY==2025 else f'{a}_{Y}{b}'
