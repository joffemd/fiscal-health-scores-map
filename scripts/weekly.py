"""Weekly update: read new annual reports, score the ones that check out, and take filers off the late list.

  python scripts/weekly.py ARCHIVE              look only: read new files, write weekly_report.md and weekly_review.json
  python scripts/weekly.py ARCHIVE --save       also update the map, workbook, page counts and late filers list
  python scripts/weekly.py --hand FILE [--save] add governments whose figures were read by hand (see WEEKLY.md)
  python scripts/weekly.py --filed "ST|Name" [--save]   take one government off the late list after looking at its report

ARCHIVE is the folder that holds "General Purpose". Files are remembered in data/reports_seen.csv by state and size, so a
renamed file is not read twice. Needs pdftotext and the Python package openpyxl. See WEEKLY.md."""
import sys,os
if not sys.flags.utf8_mode:
    import subprocess; sys.exit(subprocess.call([sys.executable,'-X','utf8',*sys.argv]))
import argparse,copy,csv,datetime,gzip,json,math,re,shutil,subprocess,urllib.request,collections as C
from multiprocessing import Pool
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HERE,'extract'))
def tool(name,*places):
    p=shutil.which(name)
    return p or next((q for q in places if os.path.exists(q)),None)
POP=[q for q in (r'C:\poppler\poppler-26.09.0\Library\bin\pdftotext.exe',r'C:\Program Files\poppler\Library\bin\pdftotext.exe') if os.path.exists(q)]
PDF=os.environ.get('PDFTOTEXT') or (POP+[None])[0] or tool('pdftotext')  # Poppler first: the pdftotext that comes with Git loses the columns
OFFICE=tool('soffice',r'C:\Program Files\LibreOffice\program\soffice.exe',r'C:\Program Files (x86)\LibreOffice\program\soffice.exe')
if PDF: os.environ['PDFTOTEXT']=PDF
from filenames import BAD,clean,special
from census import U,find,STN,REPO
from identify import ident,altok
import run_archive as ra
from fy import FY,PY,Y,Z,y2,z2,STORE,BOOK,NEW,per
REPO=os.path.normpath(REPO); D=lambda *a: os.path.join(REPO,*a)
K=('unp','exp','rev','ltl','gfx','asg','una','com')
LABEL=dict(unp='unrestricted net position',exp='expenses',rev='revenues',ltl='long-term liabilities',gfx='General Fund expenditures',asg='General Fund assigned',una='General Fund unassigned',com='General Fund committed')
INP=dict(unp='Unrestricted net position',exp='Gov-wide expenses',rev='Gov-wide revenues',ltl='Total long-term liabilities',gfx='GF expenditures',asg='GF assigned',una='GF unassigned',com='GF committed')
MO=['','January','February','March','April','May','June','July','August','September','October','November','December']
UP={u['pid']:u for u in U}; USED=set()
TODAY=datetime.date.today(); NICE=f'{MO[TODAY.month]} {TODAY.day}, {TODAY.year}'
rj=lambda f: json.load(open(D(f),encoding='utf-8'))

# ---------- reading ----------
def tied(r):
    """figures the first reader tied to statement totals"""
    v=dict(r.get('v') or {}); o={}
    ok=dict(r.get('ok1') or {})
    for k in K:
        if ok.get(k) and v.get(k) is not None: o[k]=v[k]
    a=altok(r)
    if a and any(re.match(r'\W*total\s+(general|taxes|rev|assets|net\b|component|liab)',l,re.I) and f'{round(a[0]):,}' in l for l in r.get('so') or []): a=None   # total general revenues is not an expense total
    if a and not('exp' in o and 'rev' in o): o['exp'],o['rev']=a[0],a[0]+a[1]
    L=r.get('L'); o.pop('ltl',None)
    if isinstance(L,dict) and L['tie'] and L['al']: o['ltl']=L['ltl']
    return o
def judge(r):
    """returns (values, problems). A figure is used only if it ties to a statement total, and never if two tied readings disagree.
    The third reader (third.py) checks more arithmetic than the other two, so it settles a figure the second one reads differently."""
    a=tied(r); b={k:x for k,x in (r.get('B') or {}).items() if k in K and x is not None}; v={}; bad=[]; t={k:x for k,x in ((r.get('T') or {}).get('v') or {}).items() if k in K}
    if r.get('F') and not any(k in q for q in (a,b,t) for k in ('exp','rev')): t|={k:r['F'][k] for k in ('exp','rev')}   # statement of activities over two facing pages
    same=lambda x,y: x is None or abs(x-y)<=2
    th=[k for k in K if a.get(k) and b.get(k) and (a[k]==1000*b[k] or b[k]==1000*a[k])]
    if len(th)>=3 and len({abs(a[k])>abs(b[k]) for k in th})==1:   # one reader missed 'in thousands' throughout: use the other one's figures
        big,small=(a,b) if abs(a[th[0]])>abs(b[th[0]]) else (b,a)
        for k in list(small):
            if k not in big and small[k]: bad.append(f'{LABEL[k]} was read only without the thousands')
            small.pop(k)
    for k in K:
        x,y,w=a.get(k),b.get(k),t.get(k)
        if w is not None:
            for q in (x,y):
                if q is not None and abs(q)==1000*abs(w) and w: w=q   # one reading missed 'in thousands'
            if same(x,w) or x*1000==w: v[k]=w
            else: bad.append(f'two readings of {LABEL[k]} differ ({x:,.0f} and {w:,.0f})')
            continue
        if x is not None and y is not None and abs(x-y)>2: bad.append(f'two readings of {LABEL[k]} differ ({x:,.0f} and {y:,.0f})')
        z=x if x is not None else y
        if z is None: bad.append(f'{LABEL[k]} did not tie to a statement total')
        else: v[k]=z
    if isinstance(r.get('L'),dict) and any(k in 'LB' and re.match(r'total (current|liabil)',l,re.I) for k,l,_ in r['L'].get('cls') or []): bad.append('current liabilities could not be split from long-term liabilities')
    if r['s'].startswith('mode') and not('unp' in t and 'exp' in t): bad.append('the statement layout is unusual')
    if r.get('F') and v.get('exp') and r['F']['exp']>v['exp']+2 and v['exp'] in ((r.get('part') or {}).get('gov') or []): v['exp'],v['rev']=r['F']['exp'],r['F']['rev']; t['exp']=v['exp']   # the reading left out business-type activities
    q=r.get('part') or {}; near=lambda k,name: v.get(k) is not None and any(abs(x*m-v[k])<=2*m for x in q.get(name) or [] for m in (1,1000))
    if 'exp' in t: pass
    elif near('exp','mda') or q.get('biz') and near('exp','gov'): bad.append('expenses may leave out business-type activities')
    if near('gfx','bud') and 'gfx' not in t: bad.append('General Fund expenditures may be a budget figure')
    if not bad:
        if min(v['exp'],v['gfx'],v['rev'])<=0: bad.append('a total that must be above zero is not')
        elif not .4<v['rev']/v['exp']<2.5: bad.append('revenues and expenses are far apart')
        elif v['ltl']/v['rev']>5 or v['ltl']<0 or abs(v['unp'])/v['exp']>8 or (v['asg']+v['una']+v['com'])/v['gfx']>10 or v['exp']<v['gfx']*.5: bad.append('a ratio is far outside the usual range')
    return v,bad
def read(a):
    try: return ra.one(a)
    except Exception as e: return dict(f=os.path.basename(a[0]),st=a[1],n=a[2],p=a[3],s='err '+repr(e)[:80])
def fye(r):
    q=[tuple(x[0]) for x in r.get('fye') or [] if x[0][2]==FY and x[0][1]>=28]
    if q: return q[0]
    if r.get('d25'):
        m,d=r['d25'][0][0].split()[:2]
        if r['d25'][0][1]>=5: return (ra.MN[m],int(d),FY)
    return None
def is_audit(r,why): return bool(r.get('aud') and fye(r) and r.get('pg',0)>=25 and r.get('stm',0)>=2 and why in('ok','nocover'))

# ---------- reference data ----------
def reference():
    j=json.loads(gzip.open(D('data','reference_unscored.json.gz' if FY==2025 else 'reference_all.json.gz')).read().decode())
    if FY!=2025:                                    # this file starts in 2022: cut out the 24 months of FY-1 and FY
        i=(PY-int(j['first'][:4]))*12
        for x in j['governments']+[c[2] for c in j['counties']]:
            if x.get('hv'): x['hv']=(x['hv'][i:i+24]+[0]*24)[:24]
    for g in j['governments']:                      # the Census list leaves out a "City" that is part of these names
        if (g['st'],g['name']) in (('TX','Gun Barrel'),('CA','Sand'),('OH','Grove')): g['name']+=' City'
    for g in j['governments']:                      # the Census crosswalk puts Pomfret in the wrong planning region
        if g['pid']=='207643': g['region'],g['fips']='Northeastern Connecticut Planning Region','09150'
    CO={(a,b):x for a,b,x in j['counties']}; ZP={}
    for e in rj('entities.json'): ZP.setdefault((e['st'],e['region']),[]).append((e['lat'],e['lon']))
    for k,c in CO.items():                          # Connecticut's planning regions have no position of their own
        if not c.get('loc') and len(ZP.get(k,()))>2: c['loc']=[round(sum(p[i] for p in ZP[k])/len(ZP[k]),4) for i in (0,1)]
    return {g['pid']:g for g in j['governments']},CO
def named(st,f):
    """(name, possible Census governments) for a file name"""
    f1=re.sub(r'\s*\(Report \d+\)|(?<='+Y+r') \(\d\) '+Y+r'(?=\.pdf)','',f); s,n=clean(f1); q=re.match(r'^(.+?) \(([^)]+? (?:County|Parish|Region))\)',f1[3:]); m=re.match(r'^(.*\b(?:township|town|city|village)\b),\s*(.+ county)$',n,re.I); h=find(st,q.group(1),q.group(2)) if q else find(s,m.group(1),m.group(2)) if m else find(s,n)
    return n,h
def jobs(need):
    """county employment for (fips, month), from data/county_jobs.csv, then the BLS public API"""
    p=D('data',per('county_jobs.csv')); J={(x['fips'],int(x['month'])):(int(x['jobs_'+Z]),int(x['jobs_'+Y])) for x in csv.DictReader(open(p,encoding='utf-8'))}
    miss=sorted({f for f,m in need if (f,m) not in J}); new=0
    for i in range(0,len(miss),25):
        body=json.dumps(dict(seriesid=[f'LAUCN{f}0000000005' for f in miss[i:i+25]],startyear=Z,endyear=Y)).encode()
        try: z=json.loads(urllib.request.urlopen(urllib.request.Request('https://api.bls.gov/publicAPI/v1/timeseries/data/',body,{'Content-Type':'application/json'}),timeout=60).read())
        except Exception as e: print('BLS request failed:',repr(e)[:90]); break
        if z.get('status')!='REQUEST_SUCCEEDED': print('BLS:',z.get('message')); break
        for s in z['Results']['series']:
            f=s['seriesID'][5:10]; q={(x['year'],x['period']):x['value'].replace(',','') for x in s['data']}
            for m in range(1,13):
                a,b=q.get((Z,f'M{m:02d}')),q.get((Y,f'M{m:02d}'))
                if a and b and a.isdigit() and b.isdigit() and (f,m) not in J: J[(f,m)]=(int(a),int(b)); new+=1
    if new:
        with open(p,'w',encoding='utf-8',newline='\n') as o: o.write(f'fips,month,jobs_{Z},jobs_{Y}\n'+''.join(f'{f},{m},{a},{b}\n' for (f,m),(a,b) in sorted(J.items())))
    return J

# ---------- scoring ----------
PRM=[(20,-.2,1),(30,2.5,.5),(30,.02,.32),(10,-.07,.03),(10,-.1,0)]
# General Fund reserves: no points at, and full points at, by population (GFOA: the largest governments may need less than two months)
TIERS=((0,.02,.32),(250001,.018,.29),(500001,.016,.26),(750001,.014,.23),(1000000,.012,.20))
def reserve(pop): return [t for t in TIERS if (pop or 0)>=t[0]][-1][1:]
def score(v,hv,em,pop):
    rt=[v['unp']/v['exp'],v['ltl']/v['rev'],(v['asg']+v['una']+(v.get('com') or 0))/v['gfx'],hv[1]/hv[0]-1,em[1]/em[0]-1]
    pt=[min(max(0,(q-lo)/((hi-lo)/w)),w) for q,(w,lo,hi) in zip(rt,PRM[:2]+[(PRM[2][0],*reserve(pop))]+PRM[3:])]
    return rt,pt,round(sum(pt),1)
def prepare(rows,G,CO):
    """add population, place, home values and jobs. Returns ready rows and [(row, reason)]"""
    J=jobs([(G[r['pid']]['fips'],r['fye'][0]) for r in rows if r['pid'] in G]); ok=[]; held=[]
    for r in rows:
        g=G.get(r['pid'])
        if not g: held.append((r,'no reference data for this government')); continue
        m=r['fye'][0]; c=CO.get((g['st'],g['region'])) or {}; own=g.get('hv') or (c.get('hv') if g['type']=='County' else None)
        pick=lambda h: (h[m-1],h[m+11]) if h and h[m-1] and h[m+11] else None
        hv=pick(own); src='Own ZHVI series'
        if not hv: hv=pick(c.get('hv')); src=f"County ZHVI fallback ({g['region']})"
        em=J.get((g['fips'],m)); loc=g.get('loc') or c.get('loc')
        w=[n for n,x in (('home values',hv),('county jobs',em),('a map position',loc),('a population',g['pop'])) if not x]
        if w: held.append((r,'figures are ready, but there is no '+' or '.join(w))); continue
        rt,pt,sc=score(r['v'],hv,em,g['pop']); ok.append(dict(r,g=g,hv=hv,src=src,em=em,loc=loc,approx=not g.get('loc') and g['type']!='County',rt=rt,pt=pt,score=sc))
    return ok,held
def add(rows):
    import openpyxl
    E=rj(STORE); have={(e['st'],e['name'].lower()) for e in E}; X=D('data',BOOK)
    wb=openpyxl.load_workbook(X); ws=wb[NEW]; H={ws.cell(4,c).value:c for c in range(1,ws.max_column+1)}; F0=ws.max_row
    while ws.cell(F0,1).value is None: F0-=1
    T0=max(F0,5)   # row 5 of a new year's sheet holds the formulas and no government yet
    if F0<5: F0=4
    P=wb['Parameters']; prm=[tuple(P.cell(r,c).value for c in(2,3,4)) for r in range(4,9)]; assert all(abs(a-b)<1e-9 for x,y in zip(prm,PRM) for a,b in zip(x,y)),'the workbook parameters differ from PRM in weekly.py'; assert tuple(tuple(P.cell(r,c).value for c in(2,3,4)) for r in range(15,20))==TIERS,'the reserve scales in the workbook differ from TIERS in weekly.py'
    k=F0; added=[]
    for r in sorted(rows,key=lambda r:(r['g']['st'],r['g']['name'])):
        g=r['g']
        if (g['st'],g['name'].lower()) in have: print('already on the map:',g['st'],g['name']); continue
        have.add((g['st'],g['name'].lower())); k+=1; v={q:None if r['v'].get(q) is None else round(r['v'][q]) for q in K}; m,d,_=r['fye']; mon=f'{MO[m][:3]} {Z} to {MO[m][:3]} {Y}'; hand=r.get('hand')
        z={INP[q]:v[q] for q in K}|{'ZHVI start':r['hv'][0],'ZHVI end':r['hv'][1],'Employment start':r['em'][0],'Employment end':r['em'][1]}
        val={'State':g['st'],'Entity':g['name'],'Type':g['type'],'Population':g['pop'],'Employment region':g['region'],'Fiscal year end':f'{MO[m]} {d}, {Y}','FYE month':f'{Y}-{m:02d}','Change months':mon,'LTL method':'snp_line_items_direct' if hand else 'snp_line_items_recheck','Source ACFR file':r['file'],'ACFR pages used':r['pages'],'Home value source':r['src']}|z
        for h,q in val.items(): ws.cell(k,H[h]).value=q
        for c in range(1,ws.max_column+1):
            a,b=ws.cell(T0,c),ws.cell(k,c)
            if isinstance(a.value,str) and a.value.startswith('='): b.value=re.sub(r'(?<![\$\d])([A-Z]{1,2})'+str(T0)+r'\b',lambda q:q.group(1)+str(k),a.value)
            b.number_format=a.number_format; b.font=copy.copy(a.font); b.alignment=copy.copy(a.alignment); b.border=copy.copy(a.border)
        how='Figures taken from the statements by an automated reader' if hand else 'Extracted by script; every figure tied out to statement totals'
        wb['Audit'].append([g['st'],g['name'],ws.title,k,'Added','',f'Added {NICE}. {how}',None,r['score']])
        nt=f"{'Read' if hand else 'Extracted by script'} from FY{Y} ACFR ({r['file']}). Long-term liabilities taken from the long-term lines of the Statement of Net Position. "+(r.get('note','').strip()+' ' if r.get('note') else '')+('' if r['src'].startswith('Own') else f"Home value source: {r['src']}. ")+f"No figure was checked by a person. Added {NICE}."+(' Map position is approximate.' if r['approx'] else '')
        E.append({'id':len(E),'sample':f'FY{Y} ACFR additions','cat':'County' if g['type']=='County' else 'Township' if g['type']=='Township' else 'Big City' if g['pop']>=100000 else 'Small City','pop':g['pop'],'st':g['st'],'name':g['name'],'type':g['type'],'region':g['region'],'fye':val['Fiscal year end'],'months':mon,'lat':r['loc'][0],'lon':r['loc'][1],'inp':z,'ratio':r['rt'],'pts':r['pt'],'score':r['score'],'notes':nt,'pages':r['pages']})
        added.append(r)
    if not added: return []
    if ws.auto_filter.ref: ws.auto_filter.ref=re.sub(r'\d+$',str(k),ws.auto_filter.ref)
    ws['A1'].value=re.sub(r': \d+ new',f': {k-4} new',ws['A1'].value); wb['Sources'].append([f'{NICE}: {len(added)} governments added to {NEW} by the weekly update.'])
    wb.save(X); recalc(X,E); save(E); return added
def save(E):
    """write one year's records, then rebuild what the site shows"""
    import latest
    with open(D(STORE),'w',encoding='utf-8',newline='\n') as o: o.write('[\n'+',\n'.join(json.dumps(e,separators=(',',':')) for e in E)+'\n]\n')
    n0=len(rj('entities.json')); counts(n0,latest.build())
def recalc(X,E):
    """with LibreOffice, store the computed values and check that every workbook score equals the map score"""
    if not OFFICE: print('LibreOffice was not found: the workbook formulas will calculate when it is opened in Excel.'); return
    import openpyxl,tempfile
    with tempfile.TemporaryDirectory() as t:
        subprocess.run([OFFICE,'--headless','--convert-to','xlsx:Calc MS Excel 2007 XML','--outdir',t,X],check=True,capture_output=True,timeout=900); p=os.path.join(t,os.path.basename(X)); a=openpyxl.load_workbook(p,data_only=True); M=C.defaultdict(list)
        for e in E: M[(e['st'],e['name'])].append(e['score'])
        n=bad=0
        for s in a.sheetnames:
            h=[c.value for c in a[s][4]] if a[s].max_row>4 else []
            if 'SCORE' not in h or 'Entity' not in h: continue
            for q in a[s].iter_rows(min_row=5,values_only=True):
                d=dict(zip(h,q))
                if q[0] is None or d['Entity'] is None: continue
                n+=1; m=M.get((d.get('State') or 'CA',d['Entity'])); 
                if d['SCORE'] is None or not m or min(abs(x-float(d['SCORE'])) for x in m)>.06: bad+=1; print('workbook and map differ:',s,d['Entity'],d['SCORE'],m)
        print(f'workbook rows {n}, map {len(E)}, differences {bad}')
        if bad or n!=len(E): sys.exit('STOPPED: the workbook and the map do not agree. Undo with: git checkout -- data')
        shutil.copy(p,X)
ALT=re.compile(r'(We score |The |cannot be computed\. )[\d,]+(?= (?:of these governments with four|governments that do not report|governments are scored on four))')
CBST=dict(IN='Indiana',SD='South Dakota',WA='Washington',AR='Arkansas',IA='Iowa',OH='Ohio',IL='Illinois')
def altcounts(t,E,page):
    """numbers of cash-basis governments by state, in the text of index.html (page) or README.md"""
    a=C.Counter(e.get('alt') for e in E); s=C.Counter(e['st'] for e in E if e.get('alt')=='CB')
    R=[(r'[\d,]+ in Kansas, [\d,]+ in New Jersey and [\d,]+ in \d+ other states',f"{a['KS']:,} in Kansas, {a['NJ']:,} in New Jersey and {a['CB']:,} in {len(s)} other states")]
    for k,n in CBST.items(): R.append((rf'\b[\d,]+ in {n}\b',f'{s[k]:,} in {n}') if page else (rf'\b{n} \([\d,]+(?=[,)])',f'{n} ({s[k]:,}'))
    m=re.search(r'(?m)^- \*\*Other states\.\*\* Liabilities.*$|^.*<strong>Other states\.</strong>.*$',t)   # only this paragraph: dated entries keep their numbers
    for i,(p,q) in enumerate(R):
        if i and m: x,k=re.subn(p,q,m.group(0)); t=t.replace(m.group(0),x); m=re.search(re.escape(x),t)
        else: t,k=re.subn(p,q,t) if not i else (t,0)
        if k!=1: print('CHECK the state counts by hand:',q,'found',k,'times')
    return t
def counts(n0,E):
    n=len(E); c=C.Counter(e['cat'] for e in E); k=sum(bool(e.get('alt')) for e in E); alt=lambda t: ALT.sub(lambda m:f'{m.group(1)}{k:,}',t)
    h=alt(open(D('index.html'),encoding='utf-8').read().replace(f'{n0:,}',f'{n:,}')); h=altcounts(h,E,1); open(D('index.html'),'w',encoding='utf-8',newline='\n').write(h)
    r=altcounts(alt(open(D('README.md'),encoding='utf-8').read()),E,0)
    r=re.sub(r'scores for \d+ US states, cities, towns, villages, boroughs, counties, parishes and townships \(\d+ States, \d+ Cities, Towns and Villages, \d+ Counties and \d+ Townships\)',f"scores for {n} US states, cities, towns, villages, boroughs, counties, parishes and townships ({c['State']} States, {c['Big City']+c['Small City']} Cities, Towns and Villages, {c['County']} Counties and {c['Township']} Townships)",r); open(D('README.md'),'w',encoding='utf-8',newline='\n').write(r)

# ---------- late filers ----------
def latepid(x):
    n=x[0].replace('ʻ',''); z=find(x[1],n) or find(x[1],n+' County') or [u for u in U if u['st']==x[1] and u['pop'] and u['base'].lower().startswith(n.lower().split('-')[0].split(' county')[0])]
    z=[u for u in z if (u['t']=='1')==(x[2]=='County')] or z
    return z[0]['pid'] if z else x[0]+'|'+x[1]
def unlate(gone,save):
    """gone: {pid: reason}. returns removed names"""
    if FY!=2025: return []   # the late filers page is about 2025 reports
    j=rj('late-filers.json'); out=[x for x in j['rows'] if latepid(x) in gone]
    if save:
        if out: j['rows']=[x for x in j['rows'] if x not in out]; j['removed']+=[[x[0],x[1],TODAY.isoformat(),gone[latepid(x)]] for x in out]
        j['updated']=TODAY.isoformat()
        with open(D('late-filers.json'),'w',encoding='utf-8',newline='\n') as o: o.write(json.dumps(j,ensure_ascii=False,separators=(',',':')).replace('],[','],\n[').replace('"rows":[[','"rows":[\n[')+'\n')
    return [f'{x[0]}, {x[1]}' for x in out]

# ---------- main ----------
def scored():
    E=rj(STORE); s=set()
    for e in E:
        for u in find(e['st'],e['name'],e['region'])[:1]: s.add(u['pid'])
    global USED; USED={m for e in E for m in re.findall(r'\b[A-Z]{2} [^/;:]*?\.pdf',str(e['notes'])+' '+str(e['pages']))}
    return s,{(e['st'],e['name'].lower()) for e in E}
def main():
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('archive',nargs='?'); ap.add_argument('--save',action='store_true'); ap.add_argument('--hand'); ap.add_argument('--filed',action='append',default=[]); ap.add_argument('--only',help='read only files whose name contains this'); ap.add_argument('--again',action='store_true',help='read files again even if seen before'); ap.add_argument('--limit',type=int); ap.add_argument('--jobs',type=int,default=max(1,(os.cpu_count() or 2)-1)); a=ap.parse_args()
    if not(a.archive or a.hand or a.filed): ap.print_help(); return
    done,names=scored(); G,CO=reference(); good=[]; held=[]; gone={}; seen=[]; sp=D('data',per('reports_seen.csv')); old={}
    if os.path.exists(sp): old={(x['state'],x['size']):x for x in csv.DictReader(open(sp,encoding='utf-8'))}
    lp={latepid(x):x for x in rj('late-filers.json')['rows']}
    for f in a.filed:
        st,n=f.split('|',1); z=[p for p,x in lp.items() if x[1]==st.strip() and x[0].replace('ʻ','').lower()==n.strip().replace('ʻ','').lower()]
        if z: gone[z[0]]=f'{Y} report confirmed by hand'
        else: print('not on the late list:',f)
    if a.hand:
        for x in json.load(open(a.hand,encoding='utf-8')):
            z=[g for g in G.values() if g['st']==x['st'] and g['name'].lower()==x['name'].lower()]
            if len(z)!=1: print('no single match on the Census list for',x['st'],x['name'],[g['name'] for g in G.values() if g['st']==x['st'] and x['name'].lower().split()[0] in g['name'].lower()][:8]); continue
            if z[0]['pid'] in done or (x['st'],x['name'].lower()) in names: print('already scored:',x['st'],x['name']); continue
            lack=[k for k in K if not isinstance(x.get(k),(int,float))]+[k for k in('file','pages','fye') if not x.get(k)]
            if lack: print(x['name'],'is missing',', '.join(lack)); continue
            d=datetime.date.fromisoformat(x['fye']); assert d.year==FY,f'fye must be in {Y}'
            good.append(dict(pid=z[0]['pid'],v={k:x[k] for k in K},fye=(d.month,d.day,FY),file=x['file'],pages=x['pages'],note=x.get('note',''),hand=True)); gone[z[0]['pid']]='scored'
    if a.archive:
        if not PDF: sys.exit('pdftotext was not found. Install poppler, or set PDFTOTEXT to the full path of pdftotext.exe')
        root=os.path.join(a.archive,'General Purpose'); L=[]; c=C.Counter()
        for st in sorted(os.listdir(root)):
            if st not in STN: continue
            for f in sorted(os.listdir(os.path.join(root,st))):
                if not f.lower().endswith('.pdf') or (a.only and a.only.lower() not in f.lower()): continue
                p=os.path.join(root,st,f); size=str(os.path.getsize(p))
                if (st,size) in old and not a.again: c['seen before']+=1; continue
                if special(f): c['special-purpose']+=1; continue
                n,h=named(st,f)
                if f in USED or h and all(u['pid'] in done for u in h): c['already on the map']+=1; continue
                L.append(((p,st,n,[u['pid'] for u in h if u['pid'] not in done][:12]),size))
        L=L[:a.limit]; print(dict(c),'files to read:',len(L),flush=True); size={os.path.basename(x[0][0])+x[0][1]:x[1] for x in L}; R=[]
        with Pool(a.jobs) as pool:
            for i,r in enumerate(pool.imap_unordered(read,[x[0] for x in L],2),1):
                R.append(r)
                if i%50==0: print(f'  read {i} of {len(L)}',flush=True)
        best={}; ON={(e['st'],)+tuple(round(e['inp'].get(INP[k]) or 0) for k in('unp','exp','gfx')):e['name'] for e in rj(STORE)}   # one report, one government
        for r in sorted(R,key=lambda r:(r['st'],r['f'])):
            def out(status,why,u=None):
                nm=(G.get(u['pid']) or {}).get('name') or u['base'].title() if u else r['n']
                seen.append(dict(state=r['st'],size=size[r['f']+r['st']],file=r['f'],government=nm,status=status,reason=why,date=TODAY.isoformat()))
                if status=='review': held.append(dict(st=r['st'],name=nm,pop=(u or {}).get('pop') or max([UP[p]['pop'] or 0 for p in r['p']] or [0]),file=r['f'],why=why,late=bool(u and u['pid'] in lp) or any(p in lp for p in r['p']),read={k:x for k,x in tied(r).items()} if r.get('v') else {},pages=[p for p in r.get('pp') or [] if p]))
            if r['s'] in('scan','noread') or r['s'].startswith('err'): out('review',{'scan':'scanned pages with no text: read by hand or with text recognition','noread':'the file could not be opened'}.get(r['s'],'the reader failed on this file'),UP[r['p'][0]] if len(r['p'])==1 else None); continue
            u,w=ident(r)
            if not u: out('review','could not tell which government this is ('+w+')'); continue
            if u['pid'] in done or u['pid'] not in G: out('skip','already on the map',u); continue
            if is_audit(r,w) and w=='ok' and u['pid'] in lp: gone[u['pid']]=f'{Y} report in the archive'
            if re.search(r'\b(township|twp)\b',r['f'],re.I) and u['t']!='3': out('review','the file name says township but the report was matched to another kind of government',u); continue
            fy=fye(r)
            if w!='ok': out('review','the name on the cover does not match the file name',u); continue
            if not fy: out('review',f'no {Y} fiscal year end found on the statements',u); continue
            if any(r['cash']) : out('review','cash or state-rules basis: needs the different scoring system',u); continue
            v,bad=judge(r)
            if bad: out('review','; '.join(bad[:3]),u); continue
            twin=ON.get((u['st'],round(v['unp']),round(v['exp']),round(v['gfx'])))
            if twin: out('skip','same figures as '+twin+', already on the map',u); continue
            if u['pid'] in best:
                if best[u['pid']]['v']!=v: out('review','another file for this government gives different figures',u)
                else: out('skip','second copy',u)
                continue
            best[u['pid']]=dict(pid=u['pid'],v=v,fye=fy,file=r['f'],pages=', '.join(str(p) for p in dict.fromkeys((r.get('pp') or [])) if p)); out('scored','',u)
        good+=best.values()
    ready,h2=prepare(good,G,CO)
    for r,why in h2:
        held.append(dict(st=UP[r['pid']]['st'],name=(G.get(r['pid']) or {}).get('name') or UP[r['pid']]['base'],pop=UP[r['pid']]['pop'],file=r['file'],why=why,late=r['pid'] in lp,read=r['v'],pages=r['pages']))
        for s in seen:
            if s['file']==r['file']: s['status'],s['reason']='review',why
    for r in ready:
        if r['pid'] in lp: gone[r['pid']]='scored'
    if a.save and a.archive and FY!=2025:           # reports in hand that could not be scored: the site says that a newer report exists
        now={(r['g']['st'],r['g']['name']) for r in ready}|{(e['st'],e['name']) for e in rj(STORE)}; p=D('data',f'waiting_{Y}.json'); was={tuple(x) for x in json.load(open(p,encoding='utf-8'))} if os.path.exists(p) else set()
        hold={(x['st'],x['name']) for x in held if 'cover does not match' not in x['why'] and 'could not tell' not in x['why'] and 'fiscal year end' not in x['why']}
        with open(p,'w',encoding='utf-8',newline='\n') as o: json.dump(sorted((was|hold)-now),o,ensure_ascii=False,indent=0)
        if not ready: save(rj(STORE))
    if a.save:
        ready=add(ready)
        if a.archive:
            for s in seen:
                if not s['reason'].startswith('figures are ready'): old[(s['state'],s['size'])]=s
            with open(sp,'w',encoding='utf-8',newline='') as o:
                w=csv.DictWriter(o,['state','size','file','government','status','reason','date'],lineterminator='\n'); w.writeheader(); w.writerows(sorted(old.values(),key=lambda x:(x['state'],x['file'],x['size'])))
    off=unlate(gone,a.save) if a.archive or a.filed or a.hand else []
    held.sort(key=lambda x:(not x['late'],-(x['pop'] or 0))); json.dump(held,open(D(per('weekly_review.json')),'w',encoding='utf-8'),indent=1,ensure_ascii=False,default=str)
    T=[f'# Weekly update, {NICE}'+('' if FY==2025 else f', fiscal year {Y}'),'',('Saved.' if a.save else 'Look only: nothing was changed.'),'',f'## Scored ({len(ready)})','']+[f"- {r['g']['name']}, {r['g']['st']}: {r['score']} (population {r['g']['pop']:,}; {r['file']})" for r in sorted(ready,key=lambda r:-r['g']['pop'])]+['',f'## Off the late filers list ({len(off)})','']+[f'- {x}' for x in off]+['',f'## For review ({len(held)})','','Late filers first, then by population. Details are in weekly_review.json.','']+[f"- {'LATE FILER: ' if x['late'] else ''}{x['name']}, {x['st']} (population {x['pop'] or 0:,}): {x['why']}. File: {x['file']}" for x in held[:200]]+([f'- and {len(held)-200} more'] if len(held)>200 else [])
    open(D(per('weekly_report.md')),'w',encoding='utf-8').write('\n'.join(T)+'\n'); print('\n'.join(T[:60]))
if __name__=='__main__': main()
