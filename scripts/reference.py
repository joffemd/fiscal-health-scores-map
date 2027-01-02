"""Build data/reference_all.json.gz: name, place, population and monthly home values for every general purpose government, 2022 on.

  python scripts/reference.py FOLDER      FOLDER holds Zillow's City.csv and County.csv (ZHVI, all homes, middle tier, smoothed and
                                          seasonally adjusted, monthly; https://www.zillow.com/research/data/)

weekly.py cuts from it the 24 months that a report's fiscal year needs. FY 2025 keeps its own file, so its scores do not move when Zillow
revises old months. A government already on the map keeps the name, county and position that it has there."""
import sys,os
if not sys.flags.utf8_mode:
    import subprocess; sys.exit(subprocess.call([sys.executable,'-X','utf8',*sys.argv]))
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import csv,gzip,json,re,collections as C
os.environ['FISCAL_YEAR']='2025'
import weekly as w
from census import nz
START='2022-01-31'
def load(p):
    r=csv.reader(open(p,encoding='utf-8')); h=next(r); i=h.index(START); return h[i:],[(dict(zip(h[:i],x)),[round(float(v)) if v else 0 for v in x[i:]]) for x in r]
bare=lambda s: re.sub(r' \(.*','',s)
cz=lambda s: nz(re.sub(r'\b(county|parish|borough|census area|municipality)\b','',s or '',flags=re.I))
def ct(out,cn):
    """Connecticut: the code of Greater Bridgeport, and a home value series for the Capitol region, where Zillow has none: the average of its towns"""
    for g in out.values():
        if g['st']=='CT' and g['region']=='Greater Bridgeport Planning Region': g['fips']='09120'
    r='Capitol Planning Region'; T=[g['hv'] for g in out.values() if g['st']=='CT' and g['region']==r and g.get('hv') and all(g['hv'])]
    for x in cn:
        if x[0]=='CT' and x[1]==r and not x[2].get('hv') and T: x[2]['hv']=[round(sum(v)/len(T)) for v in zip(*T)]
    return len(T)
def main(folder):
    months,City=load(os.path.join(folder,'City.csv')); m2,Cty=load(os.path.join(folder,'County.csv')); assert months==m2
    K={(m['State'],cz(m['RegionName'])):(v,m['StateCodeFIPS']+m['MunicipalCodeFIPS']) for m,v in Cty if any(v)}
    N=C.defaultdict(list)
    for m,v in City: N[(m['State'],nz(m['RegionName']))].append((m['CountyName'],v))
    G,CO=w.reference(); E=w.rj('entities.json'); F={(g['st'],g['region']):g['fips'] for g in G.values()}; F|={(u['st'],w.STN and cz(u['cty'])):u['fc'] for u in w.U if u['cty']}
    fips=lambda st,r: F.get((st,r)) or F.get((st,cz(r)))
    out={}
    for g in G.values(): out[g['pid']]={k:g[k] for k in ('pid','st','name','type','pop','region','fips','loc') if k in g}
    lost=[]
    for e in E:
        if e['type']=='State': continue   # scored by states.py
        u=w.find(e['st'],e['name'],e['region']) or w.find(e['st'],bare(e['name']),e['region']); u=[x for x in u if (x['t']=='1')==(e['type']=='County') or x['cty'] is None or len(u)==1 and e['type'] in('County','Municipio')][:1]
        if not u: lost.append((e['st'],e['name'])); continue
        p=u[0]['pid']
        if p in out and out[p]['name']!=e['name']: lost.append(('two names',e['st'],e['name'],out[p]['name']))
        out[p]=dict(pid=p,st=e['st'],name=e['name'],type=e['type'],pop=e['pop'],region=e['region'],fips=fips(e['st'],e['region']),loc=[e['lat'],e['lon']])
        if 'approximate' in str(e['notes']): out[p]['near']=1
        own='County ZHVI fallback' not in str(e['notes'])+str(e.get('src') or '')
        a=e['inp'].get('ZHVI start',e['inp'].get('hv0')); b=e['inp'].get('ZHVI end',e['inp'].get('hv1')); m=w.MO.index(e['fye'].split()[0]); i=months.index('2024-01-31')+m-1
        out[p]['_']=(a,b,i,own)
    n=C.Counter()
    for g in out.values():
        q=g.pop('_',None); z=[(c,v) for c,v in N.get((g['st'],nz(bare(g['name']))),[])]
        if g['type'] in('County','Township','Municipio'): z=[]
        same=[x for x in z if cz(x[0])==cz(g['region'])]; z=same or (z if len(z)==1 else [])
        if q and q[0] and z:
            fit=lambda v: v[q[2]] and v[q[2]+12] and max(abs(v[q[2]]/q[0]-1),abs(v[q[2]+12]/q[1]-1))
            k=K.get((g['st'],cz(g['region']))); 
            if k and not fit(z[0][1])<.03 and (fit(k[0]) or 9)<1e-3: n['kept on the county series, as on the map']+=1; z=[]
        elif not q and z and not same: n['name found in another county, not used']+=1; z=[]
        if z: g['hv']=z[0][1]; n['own series']+=1
        else: n['no own series']+=1
        if not g.get('fips'): n['no county code']+=1
    cn=[]
    for (st,r),x in CO.items():
        k=K.get((st,cz(r))); cn.append([st,r,dict(loc=x.get('loc'),hv=k[0] if k else None)])
    have={(a,b) for a,b,_ in cn}
    for g in out.values():
        if (g['st'],g['region']) not in have:
            k=K.get((g['st'],cz(g['region']))); have.add((g['st'],g['region'])); cn.append([g['st'],g['region'],dict(loc=None,hv=k[0] if k else None)])
    ct(out,cn)
    j=dict(note=f'Every general purpose government. hv: Zillow Home Value Index by month from "first"; 0 where Zillow has none. Built {w.NICE}.',first=START[:7],last=months[-1][:7],counties=cn,governments=list(out.values()))
    with open(w.D('data','reference_all.json.gz'),'wb') as o: o.write(gzip.compress(json.dumps(j,separators=(',',':')).encode(),9,mtime=0))
    print(len(out),'governments,',len(cn),'counties, months',j['first'],'to',j['last'],dict(n)); print('not placed',len(lost),lost[:20])
if __name__=='__main__': main(sys.argv[1])
