"""Correct or remove governments that are already on the map, in entities.json and the workbook together.

  python scripts/correct.py FILE [--save]

FILE is JSON: {"fix":[{"st":"GA","name":"Monroe County","file":"GA Monroe County 2025.pdf","page":"8, 9, 10, 12","basis":"why",
"fye":"2025-12-31","unp":0,...}], "remove":[{"st":"OH","name":"Lorain County","why":"reason"}]}
A fix gives only the figures that change (keys as in WEEKLY.md). Give "fye" only if the fiscal year end changes. Scores are recalculated
"county":[{"st":"MI","name":"Springfield","region":"Oakland County","to":"Calhoun County","fips":"26025","home":true,"basis":"why"}] changes the county and its
jobs (unless the government has its own); "home" also uses the county's home values. "to" must be a county name as used on the map.
"notes" in a fix, or among the values of "other", replaces the source notes shown on the public page.
"other" and "reviews" come from the reviewer page: "other" gives any input under its entities.json name ("values"), for every scoring system,
and "reviews" marks governments that a person has checked. Scores are recalculated
with weekly.py's formula, each change is listed on the Corrections sheet, and the row of a removed government is left blank."""
import sys,os
if not sys.flags.utf8_mode:
    import subprocess; sys.exit(subprocess.call([sys.executable,'-X','utf8',*sys.argv]))
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import json,re,datetime,openpyxl,weekly as w
ALTP=[(40,2.5,.1),(40,.02,.4),(10,-.07,.03),(10,-.1,0)]; ALTN=ALTP[:2]+[(10,-.2,.1),(10,-.1,0)]
EC={'hv0':'ZHVI start','hv1':'ZHVI end','e0':'Employment start','e1':'Employment end'}
COL={'KS':EC|{'uc':'Unencumbered cash, General Fund','gfx':'General Fund expenditures','rec':'Total receipts, all funds','debt':'Long-term debt','pen':'Net pension liability (KPERS, KP&F)','comp':'Compensated absences'},
 'CB':EC|{'fb':'Fund balance, General Fund','gfx':'General Fund spending','rev':'Revenue, all funds','debt':'Debt','pen':'Net pension liability','opeb':'Retiree health liability','comp':'Unused leave'},
 'NJ':EC|{'fb':'Fund balance, Dec 31 or June 30','spend':'Own spending','rev':'Own revenue','nd':'Statutory net debt','pen':'Net pension liability','opeb':'Own OPEB liability','comp':'Compensated absences','ev0':'Equalized value 2022','ev1':'Equalized value 2025'}}
def rescore(e):
    """ratio, points and score of any government from its inputs"""
    i=e['inp']; z=lambda *k: sum(i.get(x) or 0 for x in k); a=e.get('alt')
    if not a: return w.score({k:i[w.INP[k]] for k in w.K},(i['ZHVI start'],i['ZHVI end']),(i['Employment start'],i['Employment end']))
    rt={'KS':lambda:[z('debt','pen','comp')/i['rec'],i['uc']/i['gfx'],i['hv1']/i['hv0']-1],'CB':lambda:[z('debt','pen','opeb','comp')/i['rev'],i['fb']/i['gfx'],i['hv1']/i['hv0']-1],'NJ':lambda:[z('nd','pen','opeb','comp')/i['rev'],i['fb']/i['spend'],i['ev1']/i['ev0']-1]}[a]()+[i['e1']/i['e0']-1]
    rt=[round(x,8) for x in rt]; pt=[round(min(max(0,(q-lo)/((hi-lo)/wt)),wt),6) for q,(wt,lo,hi) in zip(rt,ALTN if a=='NJ' else ALTP)]; return rt,pt,round(sum(pt),1)
def main():
    a=[x for x in sys.argv[1:] if x!='--save']; save='--save' in sys.argv; Q=json.load(open(a[0],encoding='utf-8')); E=w.rj('entities.json'); n0=len(E); X=w.D('data','FY2025_Fiscal_Health_Scores.xlsx'); wb=openpyxl.load_workbook(X)
    G,CO=w.reference(); day=w.NICE; cor=wb['Corrections']; aud=wb['Audit']
    MN=lambda q:w.MO.index(ent(q)['fye'].split()[0])
    def note(e,s,r,H,x):
        """replace the source notes, on the map and in the workbook; the old text goes to the Corrections sheet"""
        old=e['notes']; e['notes']=x; h=next((h for h in ('Extraction notes','Notes') if h in H),None)
        if h: s.cell(r,H[h]).value=x
        return ('Source notes',old,x)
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
            new|={'ZHVI start':h[m-1],'ZHVI end':h[m+11],'Employment start':j[0],'Employment end':j[1]}; e.pop('own_jobs',None); mon=f'{w.MO[m][:3]} 2024 to {w.MO[m][:3]} 2025'
            for k,x in (('Fiscal year end',f'{w.MO[m]} {d.day}, 2025'),('FYE month',f'2025-{m:02d}'),('Change months',mon)):
                if k in H: s.cell(r,H[k]).value=x
            for k in ('fye','months'):
                if k in e: e[k]={'fye':f'{w.MO[m]} {d.day}, 2025','months':mon}[k]
        for k,x in new.items():
            if e['inp'][k] is None or abs(e['inp'][k]-x)>.5: ch.append((k,e['inp'][k],x)); e['inp'][k]=x; s.cell(r,H[k]).value=x
        i=e['inp']; v={k:i[w.INP[k]] for k in w.K}; rt,pt,sc=w.score(v,(i['ZHVI start'],i['ZHVI end']),(i['Employment start'],i['Employment end']))
        assert len(rt)==len(e['ratio'])==5 and len(pt)==len(e['pts'])==5; e['ratio'],e['pts'],e['score']=rt,pt,sc
        for k in H:
            if k and k.startswith('LTL: ') and 'ltl' in q: s.cell(r,H[k]).value=None
        N=[note(e,s,r,H,q['notes'])] if q.get('notes') else []
        e['notes']=(str(e['notes'] or '')+f" Corrected {day} from {q['file']}: {', '.join(c[0] for c in ch)}.").strip()
        if q.get('page'): e['pages']=q['page']
        for k,x,y in ch+N: cor.append([e['st'],e['name'],s.title,r,k,x,y,old,sc,q['file'],q.get('page'),f"{q['basis']} ({day})"])
        aud.append([e['st'],e['name'],s.title,r,'Corrected',', '.join(c[0] for c in ch),None,old,sc]); print('corrected',e['st'],e['name'],old,'->',sc,ch)
    for q in Q.get('other',[]):
        e=ent(q); s,r,H=row(e); old=e['score']; ch=[]; assert (e.get('alt') or 'GAAP')==q['scoring'],('scoring system',q)
        for k,x in q['values'].items():
            if k=='notes': continue
            if k=='pages': ch.append(('Report pages',e.get('pages'),x)); e['pages']=x; h=next((h for h in ('ACFR pages used','Report pages used') if h in H),None)
            else: assert k in e['inp'],('no such input',k); ch.append((k,e['inp'][k],x)); e['inp'][k]=x; h=COL[e['alt']][k] if e.get('alt') else k
            if h: s.cell(r,H[h]).value='Not disclosed' if x is None else x
        e['ratio'],e['pts'],e['score']=rescore(e); sc=e['score']; N=[note(e,s,r,H,q['values']['notes'])] if q['values'].get('notes') else []
        if ch: e['notes']=(str(e['notes'] or '')+f" Corrected {day}: {', '.join(c[0] for c in ch)}.").strip()
        for k,x,y in ch+N: cor.append([e['st'],e['name'],s.title,r,k,x,y,old,sc,q.get('file'),q.get('page'),f"{q['basis']} ({day})"])
        print('corrected',e['st'],e['name'],old,'->',sc,ch+N)
    JB=w.jobs([(q['fips'],MN(q)) for q in Q['county'] if not ent(q).get('own_jobs')]) if Q.get('county') else {}
    for q in Q.get('county',[]):
        e=ent(q); s,r,H=row(e); old=e['score']; i=e['inp']; m=w.MO.index(e['fye'].split()[0]); ch=[('County',e['region'],q['to'])]; own=e.get('own_jobs'); V={}
        h='hv0' if 'hv0' in i else 'ZHVI start'; j='e0' if 'e0' in i else 'Employment start'; h1,j1={'hv0':'hv1','ZHVI start':'ZHVI end'}[h],{'e0':'e1','Employment start':'Employment end'}[j]
        if not own: V[j],V[j1]=JB[(q['fips'],m)]
        if q.get('home'): z=CO[(q['st'],q['to'])]['hv']; assert z[m-1] and z[m+11],'no home values'; V[h],V[h1]=z[m-1],z[m+11]
        s.cell(r,H.get('Employment region') or H['County (employment region)']).value=q['to']; was=e['region']; e['region']=q['to']
        for k,x in V.items():
            if i[k]!=x: ch.append((k,i[k],x)); i[k]=x; s.cell(r,H[EC.get(k,k)]).value=x
        e['ratio'],e['pts'],e['score']=rescore(e); sc=e['score']; n=str(e['notes'] or '')
        n=re.sub(r"\s*Home value source: County ZHVI fallback \([^)]*\)[.;]?",'',n) if q.get('home') else n
        if q.get('home'):
            n+=f" Home value source: County ZHVI fallback ({q['to']})."
            if 'Home value source' in H: s.cell(r,H['Home value source']).value=f"County ZHVI fallback ({q['to']})"
        e['notes']=(n+f" County corrected from {was} to {q['to']} ({day}).").strip()
        for k,x,y in ch: cor.append([e['st'],e['name'],s.title,r,k,x,y,old,sc,None,None,f"{q['basis']} ({day})"])
        print('county',e['st'],e['name'],was,'->',q['to'],'|',old,'->',sc,'' if own is None else 'own jobs',ch[1:])
    for k in sorted({x['key'] for x in Q.get('reviews',[]) if not x.get('undone')}):
        z=[e for e in E if e['st']+'|'+e['name']==k]
        if len(z)==1 and 'Reviewed by a person' in str(z[0]['notes']): continue      # an approved review stays in every later download
        if len(z)==1: z[0]['notes']=re.sub(r'\s*No figure was checked by a person\.','',str(z[0]['notes'] or ''))+f' Reviewed by a person {day}.'; print('reviewed',k)
        else: print('review not placed, name not unique on the map:',k)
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
