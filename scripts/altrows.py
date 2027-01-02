"""add governments to the Kansas or New Jersey method: altrows.py ROWS.json [--year YYYY] [--save]
row: st (KS or NJ), pid (Census government ID), fye [m,d,y], f (file), pages, v, and optional name and extra (more text for the note)
   KS v: uc (General Fund unencumbered cash), gfx, rec (all receipts), debt, pen, comp
   NJ v: inc (total income), used (fund balance used as revenue), school, county, special (taxes passed on), tot (total expenditures),
         fb, nd (statutory net debt), pen, opeb (own plan only), comp, ev0, ev1 (state equalized valuations, three years ending with the report year)"""
import json,sys,re,copy,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,os.path.join(H,'extract')]
import weekly as w, openpyxl
SHEET={'KS':'Kansas Alt Method','NJ':'New Jersey Alt Method'}
def score(a,i):
    z=lambda k:i.get(k) or 0
    rt=[(i['debt']+z('pen')+z('comp'))/i['rec'],i['uc']/i['gfx'],i['hv1']/i['hv0']-1] if a=='KS' else [(i['nd']+z('pen')+z('opeb')+z('comp'))/i['rev'],i['fb']/i['spend'],i['ev1']/i['ev0']-1]
    rt.append(i['e1']/i['e0']-1); P=((40,2.5,.1),(40,.02,.4),(10,-.07,.03) if a=='KS' else (10,-.2,.1),(10,-.1,0))
    return rt,[min(max(0,(x-lo)/((hi-lo)/p)),p) for x,(p,lo,hi) in zip(rt,P)]
def main(rows,save):
    G,CO=w.reference(); done,_=w.scored(); X=w.D('data',w.BOOK); E=w.rj(w.STORE); wb=openpyxl.load_workbook(X); J=w.jobs([(G[r['pid']]['fips'],r['fye'][0]) for r in rows]); n={}
    for e in E:                                     # the formula here must give the published scores
        if e.get('alt') in SHEET: assert abs(sum(score(e['alt'],e['inp'])[1])-e['score'])<=.11,(e['name'],sum(score(e['alt'],e['inp'])[1]),e['score'])
    have={(e['st'],e['name'].lower()) for e in E}
    for r in rows:
        g=dict(G[r['pid']]); g['name']=r.get('name') or g['name']; a=r['st']; v=r['v']; m,d,_y=r['fye']; s=wb[SHEET[a]]; em=J.get((g['fips'],m)); c=CO.get((g['st'],g['region'])) or {}; loc=g.get('loc') or c.get('loc')
        if r['pid'] in done or (g['st'],g['name'].lower()) in have: print('already on the map',g['name']); continue
        if not em or not loc: print('no jobs or position',g['name']); continue
        k=s.max_row
        while not s.cell(k,1).value: k-=1
        F0=k; k+=1; mon=f'{w.MO[m][:3]} {w.Z} to {w.MO[m][:3]} {w.Y}'; fye=f'{w.MO[m]} {d}, {w.Y}'; src=''; nt=f"Scored with the {'Kansas' if a=='KS' else 'New Jersey'} method because this report uses the state's regulatory {'cash ' if a=='KS' else ''}basis, not GAAP. Figures were read from the FY{w.Y} {'report' if a=='KS' else 'audit'} ({r['f']}). "
        if a=='KS':
            h=g.get('hv'); 
            if not(h and h[m-1] and h[m+11]): h=c.get('hv'); src=f"Home value source: County ZHVI fallback ({g['region']}). "
            i=dict(uc=v['uc'],gfx=v['gfx'],rec=v['rec'],debt=v['debt'],pen=v['pen'],comp=v.get('comp'),hv0=h[m-1],hv1=h[m+11],e0=em[0],e1=em[1]); val=[i[q] for q in('uc','gfx','rec','debt','pen','comp','hv0','hv1','e0','e1')]
            nt+='Beginning cash plus receipts less expenditures equals ending cash. '+('' if i['comp'] else 'No dollar figure for unused employee leave is given. ')+'Retiree health liabilities are not disclosed in these reports and are not counted. '
        else:
            p=v['school']+v['county']+v['special']; i=dict(fb=v['fb'],spend=v['tot']-p,rev=v['inc']-v['used']-p,nd=v['nd'],pen=v['pen'],opeb=v['opeb'],comp=v['comp'],passed=p,ev0=v['ev0'],ev1=v['ev1'],coll=None,e0=em[0],e1=em[1])
            val=[v[q] for q in('inc','used','school','county','special','tot','fb','nd','pen','opeb','comp','ev0','ev1')]+[em[0],em[1],None]
            nt+=(f"Taxes of ${p/1e6:.1f} million collected for schools, the county and special districts are left out of revenue and spending. " if p else '')+('' if w.FY==2025 else f'Property value change is {w.FY-3} to {w.FY}. ')
        rt,pt=score(a,i); sc=round(sum(pt),1); nt+=(r['extra']+' ' if r.get('extra') else '')+src+f'No figure was checked by a person. Added {w.NICE}.'
        val=[g['st'],g['name'],g['type'],g['pop'],g['region'],fye,mon]+val; L=s.max_column
        for q in range(1,L+1):
            x,y=s.cell(F0,q),s.cell(k,q)
            if q<=len(val): y.value=val[q-1]
            elif isinstance(x.value,str) and x.value.startswith('='): y.value=re.sub(r'(?<![\$\d])([A-Z]{1,2})'+str(F0)+r'\b',lambda z:z.group(1)+str(k),x.value)
            y.number_format=x.number_format; y.font=copy.copy(x.font); y.alignment=copy.copy(x.alignment); y.border=copy.copy(x.border); y.fill=copy.copy(x.fill)
        hd={s.cell(4,q).value:q for q in range(1,L+1)}; s.cell(k,hd['Source file']).value=r['f']; s.cell(k,hd['Report pages used']).value=r['pages']; s.cell(k,hd['Notes']).value=nt
        wb['Audit'].append([g['st'],g['name'],s.title,k,'Added','',f'Added {w.NICE}',None,sc]); s['A1'].value=re.sub(r'\(\d+\)',f'({k-4})',s['A1'].value); n[a]=n.get(a,0)+1
        if s.auto_filter.ref: s.auto_filter.ref=re.sub(r'\d+$',str(k),s.auto_filter.ref)
        E.append(dict(id=len(E),alt=a,sample='Different method: '+('Kansas' if a=='KS' else 'New Jersey'),cat='County' if g['type']=='County' else 'Township' if g['type']=='Township' else 'Big City' if g['pop']>=100000 else 'Small City',pop=g['pop'],st=g['st'],name=g['name'],type=g['type'],region=g['region'],fye=fye,months=mon,lat=loc[0],lon=loc[1],inp=i,ratio=[round(x,8) for x in rt],pts=[round(x,6) for x in pt],score=sc,notes=nt,pages=r['pages']))
        print(g['st'],g['name'],g['type'],g['region'],sc,[round(x,3) for x in rt],[round(x,1) for x in pt],em,loc)
    if save and n:
        wb['Sources'].append([f"{w.NICE}: "+', '.join(f'{c} added to {SHEET[a]}' for a,c in n.items())+'.'])
        if 'NJ' in n: wb['Sources'].append([f'New Jersey equalized property value: Table of Equalized Valuations, {w.FY-3} and {w.FY}, NJ Division of Taxation (https://www.nj.gov/treasury/taxation/lpt/statdata.shtml).'])
        wb.save(X); w.save(E)
if __name__=='__main__': main(json.load(open(sys.argv[1],encoding='utf8')),'--save' in sys.argv)
