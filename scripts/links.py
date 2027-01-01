"""Link each scored government to its report in the shared OneDrive folder.

  python scripts/links.py ARCHIVE [--minutes N] [--again]

ARCHIVE is the folder that holds "General Purpose". Writes report_links.json, which the map page uses for its
"View the financial report" button. A file is linked only if at least two of the government's published figures
appear in it, so a renamed or misfiled report is not linked. data/reports_needed.csv lists the governments without a link.
Links already checked are kept while the file still
exists; --again checks everything. Run it after weekly.py and after any renaming. Needs pdftotext; uses tesseract and pdftoppm for
scanned pages if they are installed. REPORT_OCR can name folders (separated by ;) of text recognized earlier."""
import sys,os
if not sys.flags.utf8_mode:
    import subprocess; sys.exit(subprocess.call([sys.executable,'-X','utf8',*sys.argv]))
import argparse,csv,gzip,json,re,shutil,subprocess,tempfile,time,collections as C
from multiprocessing import Pool
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import weekly as w
# The view-only OneDrive share of the General Purpose folder, and that folder's path. If the share is replaced, change SHARE and run again.
SHARES={2023:'https://1drv.ms/f/c/d5650a072ef63a6f/IgAplULuTG7zS67HESIiE3V0ARoFzmUfJJkLXSRZJdUvF1s?e=2KghcD',2024:'https://1drv.ms/f/c/d5650a072ef63a6f/IgD9iMpPF_XeT5nLhXB5jLEvATpXm-B2OgAD1r56l4xXXW0?e=Oo8jKG',2025:'https://1drv.ms/f/c/d5650a072ef63a6f/IgCszl9i9TSYTJmS3BA-mRmvAcyzALAaCxGXmOjIaQnNMUs?e=9nBh4W',2026:'https://1drv.ms/f/c/d5650a072ef63a6f/IgCt_ux0U0z2Qqr8ZXpFAGiSAfLLPZYU6P2mwr0HudkKu18?e=v9AKpK'}   # add a year when its General Purpose folder is shared by link; until then its reports get no button
SHARE=SHARES.get(w.FY,'')
FOLDER='/personal/d5650a072ef63a6f/Documents/ACFR_'+w.Y+'/General Purpose'
SKIP={'e0','e1','hv0','hv1','ev0','ev1','coll','psrc','Employment start','Employment end','ZHVI start','ZHVI end','Gov-wide revenues','Total long-term liabilities'}
def text(p,a=None,b=None):
    try: return subprocess.run([w.PDF,'-layout','-enc','UTF-8',*(['-f',str(a),'-l',str(b)] if a else []),p,'-'],capture_output=True,timeout=120).stdout.decode('utf-8','ignore')
    except Exception: return ''
def hits(t,vals):
    s={re.sub(r'[., ]',',',x) for p in (r'\d{1,3}(?:,\d{3})+',r'\d{1,3}(?:[.,]\d{3})+',r'(?<!\d)(?<!\d )\d{1,3}(?: \d{3})+(?!\d)') for x in re.findall(p,t)}; n=0   # some reports print 351 318 39 or 13.464,949
    for v in vals:
        f={f'{v:,}',f'{v-1:,}'}
        if v>=10**6 and v%1000==0: f.add(f'{v//1000:,}')
        n+=bool(f&s)
    return n
TESS=shutil.which('tesseract'); PPM=shutil.which('pdftoppm')
def ocr(p,pages,vals,need):
    """for reports whose text layer is missing or garbled: read page images one at a time until enough figures are found"""
    P=text(p).split('\f'); N=len(P)-1; o=''; L=range(1,N+1)
    if pages and pages[1]-pages[0]<=24 and pages[1]<=N: L=range(pages[0],pages[1]+1)
    L=[i for i in L if len(re.findall(r'\d,\d{3}\b',P[i-1]))<6][:30]
    t0=time.time()
    with tempfile.TemporaryDirectory() as d:
        for i in L:
            if time.time()-t0>70: break
            try:
                subprocess.run([PPM,'-gray','-r','150','-singlefile','-f',str(i),'-l',str(i),p,os.path.join(d,'p')],capture_output=True,timeout=60)
                o+=subprocess.run([TESS,os.path.join(d,'p.pgm'),'-','--psm','6'],capture_output=True,timeout=60,env={**os.environ,'OMP_THREAD_LIMIT':'1'}).stdout.decode('utf-8','ignore')
            except Exception: continue
            if hits(re.sub(r'(?<=\d)[,.] ?(?=\d{3}\b)',',',o),vals)>=need: return True
    return False
def check(job):
    """returns (id, file, how) for the first candidate that holds the government's figures"""
    i,root,vals,pages,named,cands=job; scan=None; need=min(2,len(vals))
    for f in cands:
        p=os.path.join(root,f)
        if pages and pages[1]-pages[0]<=14 and need and hits(text(p,*pages),vals)>=need: return i,f,'figures'
        t=text(p)
        if need and hits(t,vals)>=need: return i,f,'figures'
        if len(re.sub(r'\s','',t))<3000 and f==named: scan=f
    for d in filter(None,os.environ.get('REPORT_OCR','').split(';')):      # text recognized earlier, one NAME.txt.gz a report
        for f in cands:
            q=os.path.join(d,os.path.basename(f)[:-4]+'.txt.gz')
            if need and os.path.exists(q) and hits(re.sub(r'(?<=\d) ?[,.] ?(?=\d{3}\b)',',',gzip.open(q,'rt',encoding='utf8').read()),vals)>=need: return i,f,'figures (OCR)'
    if TESS and PPM and need:
        for f in cands[:1]:
            if ocr(os.path.join(root,f),pages,vals,need): return i,f,'figures (OCR)'
    return (i,scan,'scan') if scan else (i,None,'no match' if cands else 'no file')
NOT=re.compile(r'school|college|hospital|medical|library|housing|water|sewer|fire|metro dist|university|district',re.I)
def sq(x): return re.sub(r'\W','',x.lower())
def unit(f):
    """Census units a file name could mean, read the same way as weekly.py"""
    st=f[:2]; f1=re.sub(r'\s*\(Report \d+\)|(?<='+w.Y+r') \(\d\) '+w.Y+r'(?=\.pdf)','',f); s,n=w.clean(f1); q=re.match(r'^(.+?) \(([^)]*?(?:County|Parish|Region))\)',f1[3:]); m=re.match(r'^(.*\b(?:township|town|city|village)\b),\s*(.+ county)$',n,re.I)
    return w.find(st,q[1],q[2]) if q else w.find(s,m[1],m[2]) if m else w.find(s,n)
def main():
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('archive'); ap.add_argument('--minutes',type=float,default=600); ap.add_argument('--again',action='store_true'); ap.add_argument('--jobs',type=int,default=max(1,(os.cpu_count() or 2)-1)); a=ap.parse_args()
    if not w.PDF: sys.exit('pdftotext was not found. See WEEKLY.md')
    t0=time.time(); E=w.rj(w.STORE); P=w.D(w.per('report_links.json'))
    cp=w.D('data',w.per('link_check.json')); done=json.load(open(cp,encoding='utf-8')) if os.path.exists(cp) and not a.again else {}
    root=os.path.join(a.archive,'General Purpose'); F={st:[f for f in os.listdir(os.path.join(root,st)) if f.lower().endswith('.pdf')] for st in sorted(os.listdir(root)) if os.path.isdir(os.path.join(root,st))}
    BY=C.defaultdict(list)
    for st,L in F.items():
        for f in sorted(L,key=lambda f:(len(f),f)):
            if w.BAD.search(f[3:]): continue
            for u in unit(f)[:12]: BY[u['pid']].append(f)
    jobs=[]
    for e in E:
        have=set(F.get(e['st'],[])); r=done.get(f"{e['st']}|{e['name']}")
        if r and r[0] and r[0] in have: continue
        m=re.search(r'\b'+e['st']+r' [^/;:]*?\.pdf',str(e['notes'])+' '+str(e['pages'])); named=m[0] if m else None
        z=w.find(e['st'],e['name'],e['region'])[:1]; base=re.sub(r' \(.*','',e['name'])
        c=[named,f"{e['st']} {e['name']} {w.Y}.pdf",f"{e['st']} {base} {w.Y}.pdf",f"{e['st']} {base} ({e['region']}) {w.Y}.pdf",f"{e['st']} {base} County {w.Y}.pdf",f"{e['st']} City of {base} {w.Y}.pdf"]+(BY[z[0]['pid']] if z else [])
        k=sq(re.sub(r' (County|Township|Parish|Borough|Town|Village)$','',base)); near=sorted((f for f in have if len(k)>3 and k in sq(f[3:]) and not NOT.search(f)),key=len)
        c=[f for f in dict.fromkeys(c+near) if f in have][:8]
        if r and r[1]==len(c) and not r[0]: continue
        v=sorted({abs(round(x)) for k,x in e['inp'].items() if k not in SKIP and isinstance(x,(int,float)) and abs(x)>=1000})
        g=[int(x) for x in re.findall(r'\d+',re.sub(r'LTL.*','',str(e['pages'] or '')))] ; g=(min(g),max(g)) if g and min(g)>0 else None
        jobs.append((e['id'],os.path.join(root,e['st']),v,g,named,c))
    jobs.sort(key=lambda j:len(j[5])>0)   # governments without a candidate file finish at once
    print('to check:',len(jobs),flush=True); n=0
    def save():
        with open(w.D('data',w.per('reports_needed.csv')),'w',encoding='utf-8-sig',newline='') as o:
            q=csv.writer(o); q.writerow(['State','Government','Type','Population','Problem'])
            for e in sorted(E,key=lambda e:-(e['pop'] or 0)):
                r=done.get(f"{e['st']}|{e['name']}")
                if r and not r[0]: q.writerow([e['st'],e['name'],e['cat'],e['pop'],'No matching file in General Purpose' if r[2]=='no file' else 'The file found does not contain the published figures: wrong report, partial report, or unreadable scan'])
        with open(cp,'w',encoding='utf-8',newline='\n') as o: json.dump(done,o,ensure_ascii=False,separators=(',',':'))
        links={k:r[0] for k,r in done.items() if r[0]}
        with open(P,'w',encoding='utf-8',newline='\n') as o: o.write(json.dumps({'share':SHARE,'folder':FOLDER,'files':dict(sorted(links.items()))},ensure_ascii=False,separators=(',\n',':'))+'\n')
        return len(links)
    L={j[0]:len(j[5]) for j in jobs}
    with Pool(a.jobs) as pool:
        for i,f,how in pool.imap_unordered(check,jobs,1):
            done[f"{E[i]['st']}|{E[i]['name']}"]=[f,L[i],how]; n+=1
            if n%5==0: save()
            if time.time()-t0>a.minutes*60: break
        if n<len(jobs): pool.terminate()
    k={f"{e['st']}|{e['name']}" for e in E}; done={x:r for x,r in done.items() if x in k and not(r[0] and r[0] not in F.get(x[:2],[]))}
    t=save(); print('checked',n,'of',len(jobs),'| linked',t,'of',len(E),'|',dict(C.Counter(r[2] for r in done.values())))
if __name__=='__main__': main()
