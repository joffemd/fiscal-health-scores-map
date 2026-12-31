"""Start the workbook and the empty record file for another fiscal year.

  python scripts/newyear.py --year 2026

Copies the FY2025 workbook's scoring sheets without their governments. Row 5 keeps the formulas, and the first government goes there."""
import sys,os
if not sys.flags.utf8_mode:
    import subprocess; sys.exit(subprocess.call([sys.executable,'-X','utf8',*sys.argv]))
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import re,openpyxl,weekly as w
KEEP={'FY2025 New Entities':w.NEW,'Kansas Alt Method':None,'New Jersey Alt Method':None,'Other States Alt Method':None,'Parameters':None,'Alt Parameters':None,'Sources':None,'Corrections':None,'Audit':None,'Local employment':None}
def main():
    X=w.D('data',w.BOOK)
    if w.FY==2025 or os.path.exists(X) or os.path.exists(w.D(w.STORE)): sys.exit(f'FY{w.Y} is already set up, or no other year was given')
    wb=openpyxl.load_workbook(w.D('data','FY2025_Fiscal_Health_Scores.xlsx'))
    for s in list(wb.worksheets):
        if s.title not in KEEP: wb.remove(s)
    for s in wb.worksheets:
        if s.title in('Parameters','Alt Parameters'): continue
        if s.title=='Sources': s.delete_rows(2,s.max_row); s['A1']=f'Sources and changes, fiscal year {w.Y}'; continue
        n=s.max_row; H=[c.value for c in s[4]] if n>4 else []
        if 'SCORE' in H:
            for c in s[5]:
                if not(isinstance(c.value,str) and c.value.startswith('=')): c.value=None
            s.delete_rows(6,n)
        else:
            k=next(r for r in range(1,8) if s.cell(r,1).value=='State'); s.delete_rows(k+1,n)
        if s.auto_filter.ref: s.auto_filter.ref=re.sub(r'\d+$','5',s.auto_filter.ref)
        t=str(s['A1'].value or ''); s['A1']=re.sub(r'FY2025',f'FY{w.Y}',re.sub(r': [\d,]+ new',': 0 new',re.sub(r'\([\d,]+\)','(0)',t)))
        if s.title=='FY2025 New Entities': s.title=w.NEW; s['A1']=f'FY{w.Y} Fiscal Health Scores: 0 new governments scored from the reports in ACFR_{w.Y}'
    wb.save(X); open(w.D(w.STORE),'w',encoding='utf-8',newline='\n').write('[\n]\n'); print('started',X,wb.sheetnames)
if __name__=='__main__': main()
