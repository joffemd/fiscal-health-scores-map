"""Add or update the scores of the states themselves, which have a button of their own on the map.

  python scripts/states.py FIGURES.json

FIGURES.json is a list, one entry for each state and fiscal year, in dollars:
  {"st","name","fy","fye":"June 30, 2025","pop","unp","exp","rev","ltl","gfx","com","asg","una","z0","z1","e0","e1","pages","file","note"}
z0, z1: typical home value in the state (Zillow) in the last month of the fiscal year before and of this one. e0, e1: people employed
in the state (BLS LAUS, series LAUST<fips>0000000000005, not seasonally adjusted) in the same months. The figures are those of the primary government.
The rows go to the "States" sheet of that year's workbook and to data/fyYEAR.json with the category "State"; a state that is already there is
replaced. The reports are named like "AL State of Alabama 2025.pdf". weekly.py does not read state reports, so this is the way to add them."""
import sys,os,json,re,copy,datetime,collections as C
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import weekly as w, latest, openpyxl
SHEET='States'
def main():
    if len(sys.argv)<2: sys.exit(__doc__)
    Q=C.defaultdict(list); n0=len(w.rj('entities.json'))
    for r in json.load(open(sys.argv[1],encoding='utf-8')): Q[r['fy']].append(r)
    loc=C.defaultdict(list)
    for s,_,c in json.load(__import__('gzip').open(w.D('data','reference_all.json.gz')))['counties']:
        if c.get('loc'): loc[s].append(c['loc'])
    for y,L in sorted(Q.items()):
        X=w.D('data',f'FY{y}_Fiscal_Health_Scores.xlsx'); S=w.D('data',f'fy{y}.json'); E=json.load(open(S,encoding='utf-8')); wb=openpyxl.load_workbook(X)
        src=wb[f'FY{y} New Entities']
        if SHEET not in wb.sheetnames:
            ws=wb.create_sheet(SHEET,1)
            for c in range(1,src.max_column+1):
                a,b=src.cell(4,c),ws.cell(4,c); b.value=a.value; b.font=copy.copy(a.font); b.fill=copy.copy(a.fill); b.alignment=copy.copy(a.alignment); b.border=copy.copy(a.border)
                l=openpyxl.utils.get_column_letter(c); ws.column_dimensions[l].width=src.column_dimensions[l].width
            ws.freeze_panes='C5'; ws['A1'].font=copy.copy(src['A1'].font)
            ws['A2'].value='Primary government totals, scored with the standard system. Home values are statewide (Zillow ZHVI) and jobs are statewide (BLS LAUS), for the last month of the fiscal year and a year before.'
        ws=wb[SHEET]; H={ws.cell(4,c).value:c for c in range(1,ws.max_column+1)}; row={ws.cell(r,2).value:r for r in range(5,ws.max_row+1) if ws.cell(r,2).value}
        at={(e['st'],e['name']):i for i,e in enumerate(E)}
        for q in sorted(L,key=lambda q:q['st']):
            m=w.MO.index(q['fye'].split()[0]); mon=f'{w.MO[m][:3]} {y-1} to {w.MO[m][:3]} {y}'; v={k:round(q[k]) for k in w.K}
            inp={w.INP[k]:v[k] for k in w.K}|{'ZHVI start':q['z0'],'ZHVI end':q['z1'],'Employment start':q['e0'],'Employment end':q['e1']}
            rt,pt,sc=w.score(v,(q['z0'],q['z1']),(q['e0'],q['e1']),q['pop']); P=loc[q['st']]; new=q['name'] not in row
            r=row.setdefault(q['name'],max([4,*row.values()])+1); old=None if new else E[at[(q['st'],q['name'])]]['score']
            val={'State':q['st'],'Entity':q['name'],'Type':'State','Population':q['pop'],'Employment region':'Statewide','Fiscal year end':q['fye'],'FYE month':f'{y}-{m:02d}','Change months':mon,'LTL method':'snp_line_items_direct','Source ACFR file':q['file'],'ACFR pages used':q['pages'],'Home value source':q.get('hvsrc','Statewide ZHVI')}|inp
            for c in range(1,ws.max_column+1):
                a,b=src.cell(5,c),ws.cell(r,c)
                if isinstance(a.value,str) and a.value.startswith('='): b.value=re.sub(r'(?<![\$\d])([A-Z]{1,2})5\b',lambda z:z.group(1)+str(r),a.value)
                b.number_format=a.number_format; b.font=copy.copy(a.font); b.alignment=copy.copy(a.alignment); b.border=copy.copy(a.border)
            for h,x in val.items(): ws.cell(r,H[h]).value=x
            wb['Audit'].append([q['st'],q['name'],SHEET,r,'Added' if new else 'Updated','',f'{w.NICE}. State score',old,sc])
            e={'id':len(E),'sample':'States','cat':'State','pop':q['pop'],'st':q['st'],'name':q['name'],'type':'State','region':'Statewide','fye':q['fye'],'months':mon,'lat':round(sum(x[0] for x in P)/len(P),4),'lon':round(sum(x[1] for x in P)/len(P),4),'inp':inp,'ratio':rt,'pts':pt,'score':sc,'notes':f"Read from the state's FY{y} ACFR ({q['file']}), primary government. {q.get('note','')} No figure was checked by a person. Added {w.NICE}.".replace('  ',' '),'pages':q['pages']}
            i=at.get((q['st'],q['name']))
            if i is None: at[(q['st'],q['name'])]=len(E); E.append(e)
            else: E[i]=e|{'id':E[i]['id']}
        ws['A1'].value=f'FY{y} Fiscal Health Scores: {len(row)} states'; wb['Sources'].append([f'{w.NICE}: {len(L)} state scores added or updated on the {SHEET} sheet.'])
        wb.save(X)
        with open(S,'w',encoding='utf-8',newline='\n') as o: o.write('[\n'+',\n'.join(json.dumps(e,separators=(',',':')) for e in E)+'\n]\n')
        print(y,len(L),'states written. Calculate the workbook (recalc.ps1) and run verify.py')
    R=latest.build(); w.counts(n0,R); print(n0,'->',len(R),'governments')
if __name__=='__main__': main()
