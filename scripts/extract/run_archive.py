"""Read every general purpose government's report in an ACFR archive that is not yet scored.
usage: run_archive.py ARCHIVE_DIR OUT.jsonl   (needs pdftotext)"""
import sys,os,re,json,subprocess,tempfile,collections as C
from multiprocessing import Pool
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from filenames import *
import statements,liabilities
K=('unp','exp','rev','ltl','gfx','asg','una')
def status(o):
    if not o: return 'nofile'
    if o.get('chars',0)<8000 or o.get('chars',0)/max(o.get('n',1),1)<150: return 'scan'
    if 'v' not in o: return 'noSNP'
    if any(o['v'][k] is None for k in K): return 'missing '+','.join(k for k in K if o['v'][k] is None)
    a=o.get('soa') or {}; s=o['snp']
    if s['mode'] in('years','first'): return 'mode'
    ck=dict(o['chk'])
    cr=a.get('crow') or []; chg=a.get('chg')
    if a.get('biz') and s['mode']=='tot3' and not any(abs(cr[i]+cr[i+1]-chg)<=3 for i in range(len(cr)-1)): ck['rev']=False
    ck['rev']=ck['rev'] and (a.get('roll') or a.get('tie')); 
    ck['gfx']=bool((o.get('sre') or {}).get('fbok') or (o.get('sre') or {}).get('xok'))
    if s['mode']=='sum2': return 'mode'
    b=[k for k in K if not ck[k]]
    return 'OK' if not b else 'unchecked '+','.join(b)

MN={m:i+1 for i,m in enumerate('january february march april may june july august september october november december'.split())}
def one(a):
    p,st,name,pids=a; r=dict(f=os.path.basename(p),st=st,n=name,p=pids)
    with tempfile.TemporaryDirectory() as d:
        t=os.path.join(d,st+' x.txt')
        try: subprocess.run(['timeout','90','pdftotext','-layout',p,t],capture_output=True); x=open(t,errors='ignore').read()
        except Exception as e: r['s']='noread'; return r
        pg=x.split('\f'); r['c']=len(x); r['pg']=len(pg)
        if len(x)<8000 or len(x)/max(len(pg),1)<150: r['s']='scan'; r['cov']=re.sub(r'\s+',' ',x)[:200]; return r
        r['cov']=re.sub(r'\s+',' ',x)[:420]; low=x[:150000].lower()
        r['stc']=C.Counter({s:len(re.findall(r'\b'+v+r'\b',low)) for s,v in STN.items()}).most_common(3)
        r['cty']=C.Counter(m.lower() for m in re.findall(r"\b((?:St\. |Saint |Van |De |La |Le |Du |Grand |Rock |Jo )?[A-Z][A-Za-z']+) (?:County|COUNTY|Parish)\b",x[:150000])).most_common(4)
        r['tw']=[len(re.findall(k,low)) for k in ('township','village of','city of','town of','county of')]
        try: o=statements.run(t)
        except Exception as e: r['s']='err '+repr(e)[:60]; return r
        r['s']=status(o); r['v']=o.get('v'); r['chk']=o.get('chk')
        i=(o.get('snp') or {}).get('page',1)-1; w=' '.join(pg[:12]); r['cash']=[bool(re.search(r'modified\s+cash\s+basis|cash\s+basis\s+of\s+accounting|regulatory\s+basis|other\s+than\s+accounting\s+principles\s+generally|other\s+comprehensive\s+basis|prescribed\s+(or\s+permitted\s+)?by',z,re.I)) for z in (w,' '.join(pg[max(i,0):i+3]))]
        c=C.Counter()
        for q in pg[max(i,0):i+3]:
            for m in re.finditer(r'(january|february|march|april|may|june|july|august|september|october|november|december)\s+(\d{1,2}),?\s*(20\d\d)','\n'.join(q.split('\n')[:14]),re.I): c[(MN[m.group(1).lower()],int(m.group(2)),int(m.group(3)))]+=1
        r['fye']=c.most_common(3); r['pp']=[(o.get(k) or {}).get('page') for k in ('snp','soa','bs','sre')]
        if o.get('v') and o['v'].get('unp') is not None:
            try:
                z=liabilities.run(t,o['v']['unp'])
                if z: r['L']=dict(nar=z['nar']*z['scale'],clm=z['clm']*z['scale'],T=z['T']*z['scale'],tie=z['tie'],al=z.get('align'),cls=[(k,re.sub(r'\s+',' ',l)[:34],v) for k,l,v in z['cls'] if v])
            except Exception as e: r['L']=repr(e)[:50]
        so=[]
        for q in pg[max((o.get('soa') or {}).get('page',1)-1,0):][:2]:
            for l in q.split('\n'):
                if re.match(r'\s*(total\b|change in net|changes in net)',l,re.I) and re.search(r'\d,\d',l): so.append(re.sub(r'\s{2,}','  ',l).strip()[:110])
        r['so']=so[:9]
    return r
def main(root,out):
    E=json.load(open(REPO+'entities.json')); done=set()
    for e in E:
        for u in find(e['st'],e['name'],e['region'])[:1]: done.add(u['pid'])
    have=set()
    if os.path.exists(out): have={json.loads(l)['f'] for l in open(out)}
    L=[]; c=C.Counter()
    for st in sorted(os.listdir(root+'/General Purpose')):
        if st=='PR' or st not in STN: continue
        for f in sorted(os.listdir(root+'/General Purpose/'+st)):
            if not f.lower().endswith('.pdf') or f in have: continue
            if BAD.search(f[3:]): c['special']+=1; continue
            s,n=clean(f); mm=re.match(r'^(.*\b(?:township|town|city|village)\b),\s*(.+ county)$',n,re.I); h=find(s,mm.group(1),mm.group(2)) if mm else find(s,n)
            if h and all(u['pid'] in done for u in h): c['already scored']+=1; continue
            L.append((root+'/General Purpose/'+st+'/'+f,st,n,[u['pid'] for u in h if u['pid'] not in done][:12]))
    print(dict(c),'to read',len(L),flush=True)
    with Pool(int(os.environ.get('N','4'))) as p, open(out,'a') as o:
        for r in p.imap_unordered(one,L,2): o.write(json.dumps(r,default=str)+'\n'); o.flush()
    print('done',flush=True)
if __name__=='__main__': main(sys.argv[1],sys.argv[2])
