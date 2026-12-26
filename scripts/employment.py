"""Employment for the municipality itself, where BLS publishes it, in place of the county's.

  python scripts/employment.py            download what is missing into data/local_jobs.json (changes no scores)

BLS Local Area Unemployment Statistics covers cities of about 25,000 people or more and every city and town in New England.
The BLS public API allows 25 requests a day without a key. With a free key (https://data.bls.gov/registrationEngine/) it allows 500:
save the key as the only line of bls_key.txt in your user folder. Never put the key in this repository. The download can be stopped and repeated."""
import sys,os
if not sys.flags.utf8_mode:
    import subprocess; sys.exit(subprocess.call([sys.executable,'-X','utf8',*sys.argv]))
sys.path[:0]=[os.path.dirname(os.path.abspath(__file__))]
import csv,gzip,io,json,time,urllib.request,weekly as w
P=w.D('data','local_jobs.json'); NE=('CT','MA','ME','NH','RI','VT'); MIN=20000
BY={('CA','Ventura'):'0665042',('CA','Paso Robles'):'0622300',('KS','Kansas City'):'2036000',('LA','Baton Rouge'):'2205000'}
def places():
    """{(state, name): (BLS area code to try first, second)} for every government on the map that BLS may cover"""
    R={r['CENSUS_ID_PID6']:r for r in csv.DictReader(io.TextIOWrapper(gzip.open(w.D('data','census_general_purpose_2026.csv.gz')),encoding='utf8'))}; out={}; no=[]
    for e in w.rj('entities.json'):
        if e['type']=='County' or e['st']=='PR' or not(e['st'] in NE or (e['pop'] or 0)>=MIN): continue
        k=(e['st'],e['name']); h=[u for u in w.find(e['st'],e['name'],e['region']) if u['t']!='1']; h=[u for u in h if u['pop']==e['pop']] or h; ids={u['pid'] for u in h}
        if k in BY: c=BY[k]
        elif len(ids)==1: r=R[ids.pop()]; c=r['FIPS_STATE']+r['FIPS_PLACE']
        else: no.append(k); continue
        out[k]=('CT'+c,'CS'+c) if (e['pop'] or 0)>=25000 or e['st'] not in NE else ('CS'+c,'CT'+c)
    return out,no
def get(ids,key):
    b=dict(seriesid=['LAU'+a+'00000005' for a in ids],startyear='2024',endyear='2025')
    if key: b['registrationkey']=key
    q=urllib.request.Request(f"https://api.bls.gov/publicAPI/v{2 if key else 1}/timeseries/data/",json.dumps(b).encode(),{'Content-Type':'application/json'})
    z=json.loads(urllib.request.urlopen(q,timeout=90).read())
    if z.get('status')!='REQUEST_SUCCEEDED': return None,' '.join(z.get('message') or [])[:200].replace(key or '\0','(key)')
    return {s['seriesID'][3:12]:{x['year'][2:]+x['period'][1:]:int(x['value'].replace(',','')) for x in s['data'] if x['value'].replace(',','').isdigit()} for s in z['Results']['series']},''
def main():
    f=os.path.join(os.path.expanduser('~'),'bls_key.txt'); key=open(f,encoding='utf-8-sig').read().strip() if os.path.exists(f) else ''; n=50 if key else 25
    J=w.rj('data/local_jobs.json') if os.path.exists(P) else {}; T,no=places(); pop={(e['st'],e['name']):e['pop'] or 0 for e in w.rj('entities.json')}; print('places',len(T),'| not matched to a code',no)
    for rnd in (0,1):
        need=[t[rnd] for k,t in sorted(T.items(),key=lambda x:-pop[x[0]]) if t[rnd] not in J and not (rnd and J.get(t[0]))]; print('round',rnd+1,'to download',len(need),flush=True)
        if rnd and any(t[0] not in J for t in T.values()): print('round 1 is not finished'); break
        for i in range(0,len(need),n):
            r,msg=get(need[i:i+n],key)
            if r is None: print('BLS:',msg); break
            J|={a:r.get(a,{}) for a in need[i:i+n]}
            with open(P,'w',encoding='utf-8',newline='\n') as o: o.write('{\n'+',\n'.join(json.dumps(a)+':'+json.dumps(v,separators=(',',':')) for a,v in sorted(J.items()))+'\n}\n')
            time.sleep(.5)
    print('areas asked',len(J),'with data',sum(bool(v) for v in J.values()),'| places settled',sum(any(J.get(a) for a in t) or all(a in J for a in t) for t in T.values()),'of',len(T))
if __name__=='__main__': main()
