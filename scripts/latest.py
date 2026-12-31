"""Build entities.json, the file the site reads: each government once, with its newest scored year.

  python scripts/latest.py

Reads data/fy2025.json, data/fy2026.json and so on. A government keeps its place in the list when a newer year is added, so links to its
page (#e-123) go on working. The older years go to history.json, which the page reads when someone picks a year. "fy" is the year of the score shown and "prev" the older scores, newest first. "newer" is a later year whose
report is in the archive but could not be scored yet (data/waiting_YEAR.json, written by weekly.py). Every script that saves a
year runs this, so there is normally no need to run it by hand."""
import sys,os,json,glob,re
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
key=lambda e:(e['st'],e['name'])
def years():
    return {int(re.search(r'fy(\d{4})\.json$',f)[1]):f for f in glob.glob(os.path.join(ROOT,'data','fy20[0-9][0-9].json'))}
def merge(Y,order=(),wait={},hist=None):
    """Y: {year: records}. order: the governments already on the site, which keep their places. wait: {(state, name): years whose report is in hand but not scored}"""
    out=[]; at={}; live={key(e) for L in Y.values() for e in L}
    for k in order:
        if k in live and k not in at: at[k]=len(out); out.append([])
    for y in sorted(Y):
        for e in Y[y]:
            e=dict(e,fy=y); k=key(e)
            if k not in at: at[k]=len(out); out.append([e])
            else: out[at[k]].append(e)
    R=[]; k_=key
    for i,h in enumerate(out):
        h.sort(key=lambda e:-e['fy']); e=dict(h[0],id=i)
        if k_(h[0]) in wait and max(wait[k_(h[0])])>e['fy']: e['newer']=max(wait[k_(h[0])])
        if len(h)>1: e['prev']=[[x['fy'],x['score']]+([x['alt']] if x.get('alt') else []) for x in h[1:]]
        R.append(e)
        if len(h)>1 and hist is not None: hist[str(i)]=[{k:v for k,v in x.items() if k not in('id','lat','lon','cat')} for x in h[1:]]
    return R
def build():
    p=os.path.join(ROOT,'entities.json'); old=[key(e) for e in json.load(open(p,encoding='utf-8'))] if os.path.exists(p) else []
    H={}; wait={}
    for y in years():
        q=os.path.join(ROOT,'data',f'waiting_{y}.json')
        if os.path.exists(q):
            for st,n in json.load(open(q,encoding='utf-8')): wait.setdefault((st,n),[]).append(y)
    R=merge({y:json.load(open(f,encoding='utf-8')) for y,f in years().items()},old,wait,H)
    with open(os.path.join(ROOT,'entities.json'),'w',encoding='utf-8',newline='\n') as o: o.write('[\n'+',\n'.join(json.dumps(e,separators=(',',':')) for e in R)+'\n]\n')
    with open(os.path.join(ROOT,'history.json'),'w',encoding='utf-8',newline='\n') as o: o.write('{\n'+',\n'.join(json.dumps(k)+':'+json.dumps(v,separators=(',',':')) for k,v in H.items())+'\n}\n')   # older years in full, for the year menu and comparisons
    return R
if __name__=='__main__':
    R=build(); n={}
    for e in R: n[e['fy']]=n.get(e['fy'],0)+1
    print(len(R),'governments; newest score by fiscal year:',dict(sorted(n.items())))
