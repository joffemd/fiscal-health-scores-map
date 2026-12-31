"""Read every general purpose government's report in an ACFR archive that is not yet scored.
usage: run_archive.py ARCHIVE_DIR OUT.jsonl   (needs pdftotext)"""
import sys,os,re,json,subprocess,tempfile,collections as C
from multiprocessing import Pool
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from filenames import *
import gzip,statements,liabilities,simple,third,facing
from tidy import tidy,spaced
from fy import Y,STORE
TEXT=[d for d in os.environ.get('REPORT_TEXT','').split(';') if d]   # optional folders of saved text (NAME.txt.gz); one whose name starts with ocr holds text recognition
PDFTOTEXT=os.environ.get('PDFTOTEXT','pdftotext')
K=('unp','exp','rev','ltl','gfx','asg','una','com')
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

def checked(o):
    """which figures tied to a statement total"""
    if not o.get('v'): return {}
    ck=dict(o.get('chk') or {}); a=o.get('soa') or {}; q=o.get('sre') or {}; s=o.get('snp') or {}; cr=a.get('crow') or []; chg=a.get('chg')
    if chg is None: ck['rev']=False
    elif a.get('biz') and s.get('mode')=='tot3' and not any(abs(cr[i]+cr[i+1]-chg)<=3 for i in range(len(cr)-1)): ck['rev']=False
    ck['rev']=bool(ck.get('rev') and (a.get('roll') or a.get('tie'))); ck['gfx']=bool(q.get('fbok') or q.get('xok'))
    return {k:bool(ck.get(k)) for k in K}

MN={m:i+1 for i,m in enumerate('january february march april may june july august september october november december'.split())}
def alt(pg):
    """fallback for expenses and revenues: total expense line, change in net position, and opening plus change equals closing"""
    T=statements.toks; num=lambda l:[x[0] for x in T(l)]
    for i,p in enumerate(pg):
        h='\n'.join([l for l in p.split('\n') if l.strip()][:12])
        if not re.search(r'statements?\s+of\s+activit',h,re.I) or re.search(r'reconcil|condensed',h,re.I): continue
        L=(p+'\n'+(pg[i+1] if i+1<len(pg) else '')).split('\n'); g=b=t=ch=be=en=None; re_=0
        for l in L:
            v=num(l); q=l.strip().lower()
            if not v: continue
            if re.match(r'total\s+governmental',q) and g is None: g=v
            elif re.match(r'total\s+business',q) and b is None: b=v
            elif re.match(r'total\s+(primary|government\b|functions|expenses|city|village|township|county)|^totals?(\s{2,}|\s*\$|\s+[\d(]|\s*$)',q) and t is None and ch is None: t=v
            elif re.match(r'(total\s+)?(change|changes|increase|decrease)\b.*net\s+(position|assets)|^change in net',q) and ch is None: ch=v
            elif re.match(r'net position.*(begin|restated|january 1|july 1|april 1|october 1|start)|^beginning net|^net position, as',q): be=v
            elif re.match(r'net position.*(end|june 30|december 31|march 31|sept)|^ending net',q) and en is None: en=v
            elif re.match(r'(prior period|restatement|cumulative)',q): re_=v[-1] if v else 0
        if ch and (g or t):
            ex=(g[0] if g else 0)+(b[0] if b else 0) if g else t[0]
            tot=None
            for k in range(len(ch)):
                if en and be and k<len(en) and k<len(be) and abs(be[k]+ch[k]-en[k])<=2:
                    tot=k if tot is None else tot
            if en and be:
                k=2 if len(ch)>=3 and abs(ch[0]+ch[1]-ch[2])<=2 else 0
                ok=k<len(en) and k<len(be) and (abs(be[k]+ch[k]-en[k])<=2 or abs(be[k]+ch[k]+re_-en[k])<=2)
            else: k=2 if len(ch)>=3 and abs(ch[0]+ch[1]-ch[2])<=2 else 0; ok=False
            return dict(p=i+1,exp=abs(ex),g=g and g[:6],b=b and b[:6],t=t and t[:6],ch=ch[:5],en=en and en[:5],be=be and be[:5],k=k,ok=ok)
    return None
def partial(x):
    """signs that a figure is only part of the total: expenses of governmental activities alone, or a budget column"""
    num=lambda l:[t[0] for t in statements.toks(l)]; gov=set(); mda=set(); bud=set(); act=set(); biz=False
    for l in x.split('\n'):
        q=l.strip().lower()
        if not q.startswith('total'): continue
        v=num(l)
        if not v: continue
        if re.match(r'total\s+governmental',q): gov.add(abs(v[0]))
        if re.match(r'total\s+net\s+(position|assets)',q) and any(v[i+1] and abs(v[i]+v[i+1]-v[i+2])<=3 for i in range(len(v)-2)): biz=True
        if re.match(r'total\s+(expenses|primary\s+gov)',q) and len(v)>=3 and any(p>0 and abs(v[0]+p-t)<=3 for p in v[1:] for t in v[1:]): mda.add(abs(v[0]))
        if re.match(r'total\s+expenditures',q): (bud if len(v)==4 and v[3] and abs(abs(v[1]-v[2])-abs(v[3]))<=1 else act).add(abs(v[0]))
    return dict(gov=sorted(gov),mda=sorted(mda),biz=biz,bud=sorted(bud-act))
def basis(pg):
    """the basis of accounting named in the audit opinion: 'GAAP', 'other', or None when no opinion was read"""
    y=re.sub(r'\s+',' ',' '.join(pg)); g=o=False
    for m in re.finditer(r'(?i)(?<!\w)(not )?present(?:ed)? fairly.{0,900}?(?:in accordance|in conformity) with (.{0,170})',y):
        a=m[2]; neg=bool(m[1]) or bool(re.search(r'(?i)(do|does|did) not\W+$',y[max(0,m.start()-12):m.start()]))
        if re.match(r'(?i)(the )?(u\.? ?s\.? )?(generally accepted accounting|accounting principles generally|gaap)',a): g=g or not neg; o=o or neg
        elif re.search(r'(?i)cash|regulatory|prescribed|statutory|basis of accounting|reporting provisions|other than',a): o=True
    if re.search(r'(?i)adverse opinion|statements (are|were|have been) (prepared|presented)[^.]{0,60}(cash|regulatory|statutory) basis',y): o=True
    return 'other' if o else 'GAAP' if g else None
def gaap(pg):
    """a GAAP report that only mentions another basis of accounting, for example in a note on the budget"""
    return basis(pg)=='GAAP'
NOTICE=r'section 7-7-211|audit questionnaire|was not prepared by the office|office of the washington state auditor'
def cover(x,pages=()):
    """opening words of the report, without a state office's notice page, and the headings of the statements themselves"""
    pg=[p for p in x.split('\f')]; k=next((i for i,p in enumerate(pg[:6]) if p.strip() and not re.search(NOTICE,p,re.I)),0); ws=lambda t: re.sub(r'\s+',' ',t)
    h=' | '.join(ws('\n'.join([l for l in pg[p-1].split('\n') if l.strip()][:4]))[:200] for p in pages if p and p<=len(pg))
    return ws('\f'.join(pg[k:]))[:420]+' | '+h
def one(a):
    p,st,name,pids=a; r=dict(f=os.path.basename(p),st=st,n=name,p=pids)
    with tempfile.TemporaryDirectory() as d:
        t=os.path.join(d,st+' x.txt')
        try:
            have=[q for q in (os.path.join(z,os.path.basename(p)[:-4]+'.txt.gz') for z in TEXT) if os.path.exists(q)]
            if have:
                x=gzip.open(have[0],'rt',encoding='utf-8',errors='ignore').read(); r['ocr']=os.path.basename(os.path.dirname(have[0])).startswith('ocr')
                if r['ocr']: x=spaced(x)
            else: subprocess.run([PDFTOTEXT,'-layout','-enc','UTF-8',p,t],capture_output=True,timeout=120); x=open(t,encoding='utf-8',errors='ignore').read()
        except Exception as e: r['s']='noread'; return r
        x=tidy(x); open(t,'w',encoding='utf-8').write(x)
        pg=x.split('\f'); r['c']=len(x); r['pg']=len(pg)
        if len(x)<8000 or len(x)/max(len(pg),1)<150: r['s']='scan'; r['cov']=re.sub(r'\s+',' ',x)[:200]; return r
        r['aud']=bool(re.search(r'independent\s+auditor|auditor.{0,3}s\s+report|we\s+have\s+audited',x,re.I)); r['d25']=C.Counter(m.lower() for m in re.findall(r'\b((?:January|February|March|April|May|June|July|August|September|October|November|December)\s+(?:28|29|30|31)),?\s*'+Y+r'\b',x,re.I)).most_common(3); r['stm']=sum(1 for q in pg if len(re.findall(r'\d,\d{3}',q))>=15 and re.search(r'balance\s+sheet|statements?\s+of\s+(net\s+position|assets|revenues|cash\s+receipts)|combined\s+statement',q[:900],re.I))
        r['cov']=re.sub(r'\s+',' ',x)[:420]; low=x[:150000].lower()
        r['stc']=C.Counter({s:len(re.findall(r'\b'+v+r'\b',low)) for s,v in STN.items()}).most_common(3)
        if 'washington' in name.lower() and st!='WA': r['stc']=[q for q in r['stc'] if q[0]!='WA']   # Washington County is not the state
        r['cty']=C.Counter(m.lower() for m in re.findall(r"\b((?:St\. |Saint |Van |De |La |Le |Du |Grand |Rock |Jo )?[A-Z][A-Za-z']+) (?:County|COUNTY|Parish)\b",x[:150000])).most_common(4)
        r['tw']=[len(re.findall(k,low)) for k in ('township','village of','city of','town of','county of')]
        r['alt']=alt(pg); r['part']=partial(x)
        try: r['T']=third.run(x)
        except Exception as e: r['T']={}
        try: r['F']=facing.run(pg)
        except Exception as e: r['F']=None
        r['cov']=cover(x,r['T'].get('pages') or ())
        try: o=statements.run(t)
        except Exception as e: r['s']='err '+repr(e)[:60]; return r
        r['s']=status(o); r['v']=o.get('v'); r['chk']=o.get('chk'); r['ok1']=checked(o)
        i=(o.get('snp') or {}).get('page',1)-1; w=' '.join(pg[:12]); r['cash']=[bool(re.search(r'modified\s+cash\s+basis|cash\s+basis\s+of\s+accounting|regulatory\s+basis|other\s+than\s+accounting\s+principles\s+generally|other\s+comprehensive\s+basis|prescribed\s+(or\s+permitted\s+)?by',z,re.I)) for z in (w,' '.join(pg[max(i,0):i+3]))]
        if any(r['cash']) and gaap(pg): r['cash']=[False,False]
        c=C.Counter()
        for q in pg[max(i,0):i+3]:
            for m in re.finditer(r'(january|february|march|april|may|june|july|august|september|october|november|december)\s+(\d{1,2}),?\s*(20\d\d)','\n'.join(q.split('\n')[:14]),re.I): c[(MN[m.group(1).lower()],int(m.group(2)),int(m.group(3)))]+=1
        r['fye']=c.most_common(3); r['pp']=[(o.get(k) or {}).get('page') for k in ('snp','soa','bs','sre')]
        unp=(r['T'].get('v') or {}).get('unp',(o.get('v') or {}).get('unp'))
        if unp is not None:
            try:
                z=liabilities.run(t,unp)
                if z: r['L']=dict(ltl=liabilities.total(z)*z['scale'],nar=z['nar']*z['scale'],clm=z['clm']*z['scale'],T=z['T']*z['scale'],tie=z['tie'],al=z.get('align'),cls=[(k,re.sub(r'\s+',' ',l)[:34],v) for k,l,v in z['cls'] if v])
            except Exception as e: r['L']=repr(e)[:50]
        try: B=simple.run(t); r['B']={k:B.get(k) for k in K+('snp','soa','bs','sre')}
        except Exception as e: r['B']={}
        so=[]
        for q in pg[max((o.get('soa') or {}).get('page',1)-1,0):][:2]:
            for l in q.split('\n'):
                if re.match(r'\s*(total\b|change in net|changes in net)',l,re.I) and re.search(r'\d,\d',l): so.append(re.sub(r'\s{2,}','  ',l).strip()[:110])
        r['so']=so[:9]
    return r
def main(root,out):
    E=json.load(open(REPO+STORE,encoding='utf-8')); done=set()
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
