"""add cash-basis governments to 'Other States Alt Method' and entities.json: cashrows.py ROWS.json [--save]
row: f, pid (Census government ID), fye [m,d,y], v{fb,gfx,rev,debt,pen,comp,opeb}, plan (True if the report shows a pension plan), over, ocr, pages, hand
   name: optional, the name printed on the report where the Census list misspells it
   psrc: name of the state retirement system schedule, when the report shows a plan but the liability comes from that schedule; extra: more text for the note
   pk: 2 when the pension figure is from the government's filing with the Illinois Comptroller; ntext: a sentence to use in place of the usual one about pensions"""
import json,sys,re,copy,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,os.path.join(H,'extract')]
import weekly as w, openpyxl
ALT=((40,2.5,.1),(40,.02,.4),(10,-.07,.03),(10,-.1,0))
def score(i):
    rt=[(i['debt']+i['pen']+(i['opeb'] or 0)+(i['comp'] or 0))/i['rev'],i['fb']/i['gfx'],(i['hv1']-i['hv0'])/i['hv0'],(i['e1']-i['e0'])/i['e0']]
    pt=[min(max(0,(x-a)/((b-a)/p)),p) for x,(p,a,b) in zip(rt,ALT)]; return rt,pt
def main(rows,save):
    G,CO=w.reference(); done,_=w.scored(); X=w.D('data',w.BOOK); E=w.rj(w.STORE)
    a=E and [e for e in E if e.get('alt')=='CB']                       # the formula here must give the published scores
    for e in a:
        rt,pt=score(e['inp']); assert abs(sum(pt)-e['score'])<=.06,(e['name'],sum(pt),e['score'])
    J=w.jobs([(G[r['pid']]['fips'],r['fye'][0]) for r in rows if r['pid'] in G]); wb=openpyxl.load_workbook(X); s=wb['Other States Alt Method']; k=max([4]+[r for r in range(5,s.max_row+1) if s.cell(r,1).value]); F0=max(k,5); held=[]; n=0; have={(e['st'],e['name'].lower()) for e in E}; out=[]
    for r in sorted(rows,key=lambda r:(G[r['pid']]['st'],G[r['pid']]['name'])):
        g=G[r['pid']]; m,d,y=r['fye']; c=CO.get((g['st'],g['region'])) or {}; own=g.get('hv') or (c.get('hv') if g['type']=='County' else None)
        if r.get('name'): g=dict(g,name=r['name'])  # name printed on the report, where the Census list misspells it
        if r['pid'] in done or (g['st'],g['name'].lower()) in have: held.append((r['f'],'already on the map')); continue
        pick=lambda h:(h[m-1],h[m+11]) if h and h[m-1] and h[m+11] else None
        hv=pick(own); src=''; 
        if not hv: hv=pick(c.get('hv')); src=f"Home value source: County ZHVI fallback ({g['region']}). "
        em=J.get((g['fips'],m)); loc=g.get('loc') or c.get('loc'); miss=[q for q,x in (('home values',hv),('county jobs',em),('map position',loc),('population',g['pop'])) if not x]
        if miss: held.append((r['f'],'no '+' or '.join(miss))); continue
        v=r['v']; i=dict(fb=v['fb'],gfx=v['gfx'],rev=v['rev'],debt=v['debt'],pen=v['pen'],psrc=r.get('pk',1) if r.get('psrc') or r.get('pk') else 0,opeb=v.get('opeb'),comp=v.get('comp'),hv0=hv[0],hv1=hv[1],e0=em[0],e1=em[1]); rt,pt=score(i); sc=round(sum(pt),1); mon=f'{w.MO[m][:3]} {w.Z} to {w.MO[m][:3]} {w.Y}'; k+=1; n+=1
        nt="Scored with the cash-basis method because this report is not on a GAAP basis. Figures were read "+('by OCR from the scanned' if r.get('ocr') else 'from the')+f" FY{w.Y} report ({r['f']}). "+(r['ntext'] if r.get('ntext') else 'The report shows no pension plan, so no pension liability is counted. ' if not r['plan'] else 'The pension plan is overfunded, so no pension liability is counted. ' if r.get('over') else f"The report does not give the pension liability, so it comes from the {r['psrc']}. " if r.get('psrc') else 'The pension liability is from the report. ')+('' if i['opeb'] else 'Retiree health liability is not disclosed and is not counted. ')+('' if i['comp'] else 'No total for unused employee leave was found. ')+(r['extra']+' ' if r.get('extra') else '')+src+f'No figure was checked by a person. Added {w.NICE}.'
        val=[g['st'],g['name'],g['type'],g['pop'],g['region'],f'{w.MO[m]} {d}, {w.Y}',mon,i['fb'],i['gfx'],i['rev'],i['debt'],i['pen'],'State Comptroller filing' if r.get('pk')==2 else 'State retirement system' if r.get('psrc') else 'Report' if r['plan'] else 'No pension plan in report',i['opeb'] if i['opeb'] else 'Not disclosed',i['comp'],hv[0],hv[1],em[0],em[1]]
        for c_ in range(1,s.max_column+1):
            a_,b=s.cell(F0,c_),s.cell(k,c_)
            if c_<=19: b.value=val[c_-1]
            elif isinstance(a_.value,str) and a_.value.startswith('='): b.value=re.sub(r'(?<![\$\d])([A-Z]{1,2})'+str(F0)+r'\b',lambda q:q.group(1)+str(k),a_.value)
            b.number_format=a_.number_format; b.font=copy.copy(a_.font); b.alignment=copy.copy(a_.alignment); b.border=copy.copy(a_.border); b.fill=copy.copy(a_.fill)
        s.cell(k,30).value=r['f']; s.cell(k,31).value=r['pages']; s.cell(k,32).value=nt; wb['Audit'].append([g['st'],g['name'],s.title,k,'Added','',f'Added {w.NICE}. Cash-basis method',None,sc])
        E.append(dict(id=len(E),alt='CB',sample='Different method: other states',cat='County' if g['type']=='County' else 'Township' if g['type']=='Township' else 'Big City' if g['pop']>=100000 else 'Small City',pop=g['pop'],st=g['st'],name=g['name'],type=g['type'],region=g['region'],fye=val[5],months=mon,lat=loc[0],lon=loc[1],inp=i,ratio=[round(x,8) for x in rt],pts=[round(x,1) for x in pt],score=int(sc) if sc==int(sc) else sc,notes=nt,pages=r['pages'])); out.append((r['f'][:-9],sc,[round(x,2) for x in rt]))
    print('added',n,'held',held); print('scores under 50',sum(x[1]<50 for x in out),'50-70',sum(50<=x[1]<70 for x in out),'70+',sum(x[1]>=70 for x in out)); print(sorted(out,key=lambda x:x[1])[:12])
    if save:
        s['A1'].value=re.sub(r'\(\d+\)',f'({k-4})',s['A1'].value); wb['Sources'].append([f'{w.NICE}: {n} cash-basis governments added to Other States Alt Method.'])
        if s.auto_filter.ref: s.auto_filter.ref=re.sub(r'\d+$',str(k),s.auto_filter.ref)
        wb.save(X); w.save(E)
    return out
if __name__=='__main__': main(json.load(open(sys.argv[1],encoding='utf8')),'--save' in sys.argv)
