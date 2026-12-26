"""Correct or remove governments that are already on the map, in entities.json and the workbook together.

  python scripts/correct.py FILE [--save]

FILE is JSON: {"fix":[{"st":"GA","name":"Monroe County","file":"GA Monroe County 2025.pdf","page":"8, 9, 10, 12","basis":"why",
"fye":"2025-12-31","unp":0,...}], "remove":[{"st":"OH","name":"Lorain County","why":"reason"}]}
A fix gives only the figures that change (keys as in WEEKLY.md). Give "fye" only if the fiscal year end changes. Scores are recalculated
with weekly.py's formula, each change is listed on the Corrections sheet, and the row of a removed government is left blank."""
import sys,os
if not sys.flags.utf8_mode:
    import subprocess; sys.exit(subprocess.call([sys.executable,'-X','utf8',*sys.argv]))
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import json,datetime,openpyxl,weekly as w
def main():
    a=[x for x in sys.argv[1:] if x!='--save']; save='--save' in sys.argv; Q=json.load(open(a[0],encoding='utf-8')); E=w.rj('entities.json'); n0=len(E); X=w.D('data','FY2025_Fiscal_Health_Scores.xlsx'); wb=openpyxl.load_workbook(X)
    G,CO=w.reference(); day=w.NICE; cor=wb['Corrections']; aud=wb['Audit']
    def ent(q):
        z=[e for e in E if e['st']==q['st'] and e['name']==q['name'] and q.get('region',e['region'])==e['region']]; assert len(z)==1,('not one match',q,len(z)); return z[0]
    def row(e):
        z=[]
        for s in wb.worksheets:
            H={c.value:c.column for c in s[4]} if s.max_row>4 else {}
            if 'SCORE' not in H or 'Entity' not in H: continue
            for r in range(5,s.max_row+1):
                if s.cell(r,H['Entity']).value==e['name'] and (s.cell(r,H['State']).value if 'State' in H else 'CA')==e['st'] and e['region'] in (s.cell(r,H.get('Employment region') or H.get('County (employment region)')).value,): z.append((s,r,H))
        assert len(z)==1,('workbook rows',e['st'],e['name'],[(s.title,r) for s,r,_ in z]); return z[0]
    for q in Q.get('fix',[]):
        e=ent(q); s,r,H=row(e); old=e['score']; ch=[]; new={w.INP[k]:q[k] for k in w.K if k in q}
        if q.get('fye'):
            d=datetime.date.fromisoformat(q['fye']); m=d.month; g=next(g for g in G.values() if g['st']==e['st'] and g['name']==e['name'] and g['region']==e['region']) if any(g['st']==e['st'] and g['name']==e['name'] for g in G.values()) else None
            c=CO.get((e['st'],e['region'])) or {}; h=(g or {}).get('hv') or c.get('hv'); fips=(g or {}).get('fips') or q['fips']; j=w.jobs([(fips,m)])[(fips,m)]; assert h and h[m-1] and h[m+11],'no home values'
            new|={'ZHVI start':h[m-1],'ZHVI end':h[m+11],'Employment start':j[0],'Employment end':j[1]}; mon=f'{w.MO[m][:3]} 2024 to {w.MO[m][:3]} 2025'
            for k,x in (('Fiscal year end',f'{w.MO[m]} {d.day}, 2025'),('FYE month',f'2025-{m:02d}'),('Change months',mon)):
                if k in H: s.cell(r,H[k]).value=x
            for k in ('fye','months'):
                if k in e: e[k]={'fye':f'{w.MO[m]} {d.day}, 2025','months':mon}[k]
        for k,x in new.items():
            if abs(e['inp'][k]-x)>.5: ch.append((k,e['inp'][k],x)); e['inp'][k]=x; s.cell(r,H[k]).value=x
        i=e['inp']; v={k:i[w.INP[k]] for k in w.K}; rt,pt,sc=w.score(v,(i['ZHVI start'],i['ZHVI end']),(i['Employment start'],i['Employment end']))
        assert len(rt)==len(e['ratio'])==5 and len(pt)==len(e['pts'])==5; e['ratio'],e['pts'],e['score']=rt,pt,sc
        for k in H:
            if k and k.startswith('LTL: ') and 'ltl' in q: s.cell(r,H[k]).value=None
        e['notes']=(str(e['notes'] or '')+f" Corrected {day} from {q['file']}: {', '.join(c[0] for c in ch)}.").strip()
        if q.get('page'): e['pages']=q['page']
        for k,x,y in ch: cor.append([e['st'],e['name'],s.title,r,k,x,y,old,sc,q['file'],q.get('page'),f"{q['basis']} ({day})"])
        aud.append([e['st'],e['name'],s.title,r,'Corrected',', '.join(c[0] for c in ch),None,old,sc]); print('corrected',e['st'],e['name'],old,'->',sc,ch)
    for q in Q.get('remove',[]):
        e=ent(q); s,r,H=row(e); cor.append([e['st'],e['name'],s.title,r,'Entity removed',e['name'],None,e['score'],None,None,None,f"{q['why']} ({day})"])
        for c in s[r]: c.value=None
        E.remove(e); print('removed',e['st'],e['name'],e['score'],s.title,r)
    for i,e in enumerate(E): e['id']=i
    if not save: print('Look only: nothing was changed.'); return
    wb.save(X); w.recalc(X,E)
    with open(w.D('entities.json'),'w',encoding='utf-8',newline='\n') as o: o.write('[\n'+',\n'.join(json.dumps(e,separators=(',',':')) for e in E)+'\n]\n')
    w.counts(n0,E); print('saved',n0,'->',len(E))
if __name__=='__main__': main()
