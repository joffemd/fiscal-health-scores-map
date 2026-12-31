"""Rebuild long-term liabilities by sorting every liability line and requiring the lines to add to total liabilities."""
import re,json,os,sys,collections as C
from fy import Y,Z
_C={}
def T(f):
    if f not in _C: _C.clear(); _C[f]=open(f,encoding='utf-8',errors='ignore').read().split('\f')
    return _C[f]
NUM=re.compile(r'\(?\{?\$?\s?(?<![\w.])\d{1,3}(?:,\s?\d{3})+(?![\d])\)?|(?<![\w,.%-])\(?\d{1,3}\)?(?![\w,.%])|(?<=\s)[-–—]+(?=\s|$)|(?<=\s)-0-(?=\s|$)')
def toks(l):
    o=[]
    for m in NUM.finditer(l):
        s=m.group(); d=re.sub(r'\D','',s)
        if s.strip() in('-0-',) or not d: v=0
        else: v=int(d)*(-1 if '(' in s or '{' in s else 1)
        o.append((m.end(),v,s,m.start()))
    return o
EXC=re.compile(r'claim|judg|landfill|closure|post-?closure|pollut|remediat|insurance|workers|self.?ins|litigat|arbitrage|asset retire|escheat|malprac|ibnr|settlement|incurred but|developer|impact fee|swap|derivat|environmental (?!protection)|unearned|deposit|due to|advance|retainage|account|tax|credits?\b|refund',re.I)
CLM=re.compile(r'worker.?.?s?.? comp|risk management|claim|judg|landfill|closure|post-?closure|pollut|remediat|insurance|workers|self.?ins|litigat|asset retire|malprac|ibnr|settlement|incurred but|environmental (?!protection)|grant/settle',re.I)
LT=re.compile(r'other amounts|net of (unamort|disc|prem|current)|premium|line of credit|\bbans\b|gerf|pepff|other post|compens ated|pens ion|vested empl|than one year|^one year|direct borrowing|certificates? of|bond|notes?\b(?! \d)|loan|lease|sbita|subscription|compensated|absence|vacation|sick|pension|opeb|post.?employ|postretire|financed? purch|financing|certificates|capital lease|long.?term|due (with)?(in|beyond|after) (more|one|1|less|a)|due beyond|payable (with|after|in more)|within one year|in more than|more than one|after one year|non.?current|installment|termination|retirement|severance|length of service|obligations?\b|sros|general obligation|mortgage|revolving|debt|purchase|contract.{0,12}(due|long)|current (portion|maturit)|losap|equipment|software|refunding',re.I)
ST=re.compile(r'anticipation|interest|accounts payable|accrued (liab|pay|sal|wag|exp)|salar|wages|payroll|unearned|deposit|due to|retainage|vouchers|accounts and|contracts? payable|deferred|overdraft|advance|internal bal|warrants|refund|tax|escrow|held|current liabilities payable|matured',re.I)
SUB=re.compile(r'^\s*(sub-?\s*)?total',re.I)
def block(t,i,st=None):
    """liability lines beginning on page i (may continue next page). returns list of raw lines"""
    out=[]; on=False
    for q in (i,i+1,i+2):
        if q>=len(t): break
        for l in t[q].split('\n'):
            if not on:
                if re.match(r'\s*(total\s+)?(current\s+)?liabilities\b(?!.*(net position|deferred inflow))',l,re.I) and not re.match(r'\s*total',l,re.I) : on=True; out.append(l)
                continue
            out.append(l)
            if re.match(r'\s*total\s+liabilities\b(?!\s*(and|,|&|\+|payable from))',l,re.I) and any(abs(x[1])>=100 or x[1]==0 for x in toks(l)): return out
        if not on: return None
    return None
NP_=re.compile(r'\s*(net\s+(position|assets)|deferred\s+inflows?.*)\s*:?\s*$|\s*net\s+investment\s+in|\s*(net\s+)?invest(ed|ment)\s+in\s+capital',re.I)
def bigs(l): return [x for x in toks(l) if abs(x[1])>=100 or x[1]==0]
def synth(t,i):
    """statement with no 'total liabilities' line: derive it as assets + deferred outflows - deferred inflows - net position"""
    G=[l for q in (i,i+1) if q<len(t) for l in t[q].split('\n')]; ta=do=di=tn=None; st=en=None
    for j,l in enumerate(G):
        b=bigs(l)
        if re.match(r'\s*total\s+assets\b(?!.*deferred)',l,re.I) and b and ta is None: ta=b
        elif re.match(r'\s*total\s+deferred\s+outflows',l,re.I) and b and do is None: do=b
        elif re.match(r'\s*total\s+deferred\s+inflows',l,re.I) and b and di is None: di=b
        elif re.match(r'\s*total\s+net\s+(position|assets)',l,re.I) and b and tn is None: tn=b; end=j
        if ta and st is None and re.match(r'\s*(current\s+)?liabilities\s*:?\s*$',l,re.I): st=j
        elif st is not None and en is None and NP_.match(l): en=j
    if not ta or not tn or st is None or en is None or len(ta)!=len(tn): return None
    z=lambda a,k: a[k][1] if a and k<len(a) else 0
    T=[(ta[k][1]+z(do,k)-z(di,k)-tn[k][1],tn[k][0]) for k in range(len(tn))]
    if any(x[0]<0 for x in T): return None
    line=' Total liabilities'
    for v,e in T:
        q=f'{v:,}' if v else '-'; line=line.ljust(max(len(line)+3,e-len(q)))+q
    return [l for l in G[st:en] if not re.match(r'\s*total\s+(noncurrent\s+|current\s+)?liabilities\s*$',l,re.I)]+[line]
def solve(L,want=None,al=False,force=None):
    tl=toks(L[-1]); tl=[x for x in tl if not(abs(x[1])<100 and x[1] and len(x[2].strip('() '))<=2)]
    if not tl: return None
    vals=[x[1] for x in tl]; c=None
    if len(vals)>=3 and abs(vals[0]+vals[1]-vals[2])<=3: c=2
    elif len(vals)>=1: c=0
    if force is not None:
        if force>=len(vals): return None
        c=force
    res=[]
    for cc in ([c]+[k for k in range(len(vals)) if k!=c][:0]):
        edge=tl[cc][0]; Ttot=tl[cc][1]
        left=tl[cc-1][0] if cc else None; right=tl[cc+1][0] if cc+1<len(tl) else None
        rows=[]; pend='';ctx='';sec='';aft=False
        for l in L:
            tk=toks(l); lab=re.split(r'\s{3,}|\$|(?<=\s)\d{1,3},\d{3}|(?<=\s)[-–—](?=\s)',l.strip())[0].strip(' .:$_')
            fst=min([x[3] for x in tk if abs(x[1])>=1000 or x[1]==0] or [10**6])
            if not re.search('[A-Za-z]',lab): lab=''
            big=[x for x in tk if (abs(x[1])>=100 or x[1]==0 or x[3]>len(l)*.4)]
            if not big:
                if lab:
                    if re.match(r'(long.?term|non.?current)[\w\s,/()&-]*(liabilit|obligation|debt)?',lab,re.I) and not re.match('current',lab,re.I): sec='LT'
                    elif re.match(r'current liabilit|liabilities\b|(current )?liabilities payable|payable from',lab,re.I): sec='CUR' if 'urrent' in lab else ''
                    if aft: pend=''
                    aft=False; pend=(pend+' '+lab).strip()[-90:]; ctx=lab
                continue
            aft=True
            # choose token for the column
            if cc==2 and len(big)>=3:
                v=None
                a=[x for x in big if min(abs(x[0]-e) for e in (tl[0][0],tl[1][0],edge))<=6]
                if len(a)>=3 and a[0][1]+a[1][1]==a[2][1]: v=a[2][1]
                elif big[0][1]+big[1][1]==big[2][1]: v=big[2][1]
                else:
                    z=[x for x in big if abs(x[0]-edge)<=6]; v=z[0][1] if z else None
            else:
                z=sorted([x for x in big if abs(x[0]-edge)<=(7)],key=lambda x:abs(x[0]-edge)); v=z[0][1] if z else None
                if v is None and cc==0 and len(tl)==1: v=big[-1][1]
            if v is None: 
                if cc==2 and len(big) and max(x[0] for x in big)<edge-6: v=None; rows.append((lab or pend,None,sec,ctx,pend)); 
                continue
            rows.append((lab,v,sec,ctx,pend)); pend='' if lab and not re.match(r'(due|payable|current|long|portion|noncurr|within|in more|after|non)',lab,re.I) else pend
            if lab and re.match(r'total (current )',lab,re.I): sec=''
        res.append((Ttot,rows,cc))
    Ttot,rows,cc=res[0]
    body=rows[:-1]; acc=[]; 
    for lab,v,sec,ctx,pend in body:
        if v is None: continue
        vals_=[a[1] for a in acc]
        if (SUB.match(lab) or lab=='') and v:
            s=0;hit=False
            for k in range(len(vals_)-1,-1,-1):
                s+=vals_[k]
                if abs(s-v)<=3 and len(vals_)-k>=1 and (len(vals_)-k>=2 or SUB.match(lab)): hit=True;break
            if hit and not (re.search(r'opeb|pension|post',lab,re.I) and len(vals_)-k<2): continue
        acc.append((lab,v,sec,ctx,pend))
    tie=abs(sum(a[1] for a in acc)-Ttot)<=max(5,len(acc))
    nar=cl=0; cls=[]
    for lab,v,sec,ctx,pend in acc:
        full=(lab+' | '+(pend if not lab or re.match(r'(due|payable|current|long|portion|noncurr|within|in more|after|non|less|amount)',lab,re.I) or lab[:1].islower() else '')).strip()
        core=lab if lab else pend
        if re.search(r'(cash|bail|performance|bid|surety|contractor.?s?|bond|court|civil|maintenance|subdivision|escrow|developer.?s?|road|construction) (bonds?|deposits?)\b(?!.*(note|payable, net))|bonds? held|due to bondholders|arbitrage|securities lending|retention|sureties',core,re.I) and not re.search('compensated|loans?\\b|notes?\\b',core,re.I): k='S'
        elif re.search(r'(matured|accrued).{0,12}(compensated|leave|vacation|sick)|right.?(of|to).?use',core,re.I) and not re.search('interest|wage|salar|payroll',core,re.I): k='L'
        elif al and re.search('warrants?',full,re.I) and not re.search('interest',core,re.I): k='L'
        elif CLM.search(full) and not re.search(r'noncurrent liabilities, inc|loans?\b|bonds?\b|notes?\b|leases?\b|compensated|absences|opeb|pension|debt',core if core==lab and not re.match(r'(due|payable|within|in more)',lab,re.I) else full,re.I): k='C'
        elif re.search('anticipation',full,re.I) and re.search('tax|revenue',full,re.I) and not re.search('bond',full,re.I): k='S'
        elif re.search('anticipation',full,re.I) and not re.search('interest|premium',core,re.I): k='B'
        elif sec=='LT' and not re.search(r'unearned|deposit|due to (?!.*year)|advance|retainage|accounts pay|accrued interest|developer|refund|deferred|swap|derivat|escrow',full,re.I): k='L'
        elif LT.search(full) and not ST.search(core) : k='L'
        elif LT.search(core) and re.search(r'compensated|bond|note|loan|lease|pension|opeb|certificates? of (part|obl)|direct borrow|line of credit|bans\b|premium|other amounts|gerf|other post|net of|than one year|one year|vested|compens ated',core,re.I) and not re.search(r'interest|anticipation|due to |deposit|accounts pay|warrants|matured',core,re.I): k='L'
        else: k='S'
        cls.append((k,full[:80],v))
        if k in 'LB': nar+=v
        if k=='C': cl+=v
    return dict(T=Ttot,ban=sum(v for k,_,v in cls if k=='B'),tie=tie,nar=nar,clm=cl,cls=cls,col=cc,ncol=len(vals),edge=tl[cc][0],T0=vals)
POL=re.compile(r'pollut|remediat|asset retire|environmental',re.I)
LF=re.compile(r'landfill|closure',re.I)
VEND=re.compile(r'grant/settle|(accounts?|vouchers?|warrants?|contracts?|invoices|trade|vendor)\b.{0,25}claims|claims.{0,6}(and|&|/).{0,12}(accounts|vouchers|warrants|contracts|accrued)|insurance (withh|premium|deduct)|prepaid|tax|refund|deposit|due (to|from) |unearned|payroll|accrued exp|accrued liab|health insurance payable|escrow|interest|settlements? (payable )?to|cost settlement|cost report',re.I)
def other(z):
    """sort the claim-type lines of solve(): claims, landfill closure, pollution cleanup and asset retirement count as long-term liabilities, vendor claims do not.
    A plain "claims payable" line is money owed to vendors when the statement has no accounts payable line."""
    ap=any(re.search(r'accounts?.{0,12}pay|^payables|vouchers|accrued (liab|exp)|warrants',l,re.I) for k,l,v in z['cls'] if k!='C'); o=dict(claims=0,landfill=0,pollution=0,vendor=0)
    for c,l,v in z['cls']:
        if c!='C': continue
        l0=l.split(' | ')[0]; core=l0 if len(l0)>3 and not re.match(r'(due|payable|within|in more|current|long|noncurr|portion|after|non)',l0,re.I) else l
        t='landfill' if LF.search(core) else 'pollution' if POL.search(core) else 'vendor' if VEND.search(core) or not ap and re.match(r'^\W*claims?( payable)?\W*$',l0,re.I) else 'claims'
        o[t]+=v
    return o
def total(z):
    """long-term liabilities: bonds, loans, leases, pensions, OPEB, compensated absences, claims, landfill closure, pollution cleanup and asset retirement, with current portions"""
    o=other(z); return z['nar']+o['claims']+o['landfill']+o['pollution']
def snp(t,exp=None):
    c=[]
    for i,p in enumerate(t):
        h='\n'.join(p.split('\n')[:14])
        if re.search(r'statements?\s+of\s+net\s+(position|assets)',h,re.I) and not re.search(r'proprietary|fiduciary|enterprise|internal service|component units?\s*$|reconcil|agency|custodial',h,re.I) and not re.search(r'^\s*table|in (millions|thousands of)\b.*condensed',h,re.I): c.append(i)
    return c
def cands(t,unp):
    c=snp(t); u=f"{abs(int(unp)):,}" if unp else '~~'
    x=[i for i,p in enumerate(t) if u in p and re.search(r'total\s+liabilities',p,re.I) and re.search('unrestricted',p,re.I) and not re.search(r'proprietary|fiduciary|enterprise',p[:1500],re.I)]
    for i in x:
        for q in (i,i-1):
            if q>=0 and q not in c: c.append(q)
    return c
def run(f,unp=None):
    t=T(f); best=None
    for i in cands(t,unp):
        L=block(t,i)
        if not L or len(L)>140 or any(NP_.match(l) for l in L[1:-1]) : L=synth(t,i)
        if not L or len(L)<3 or len(L)>140: continue
        txt='\n'.join(t[i:i+3])
        r=None
        if unp:
            # column whose unrestricted figure is the one in the workbook
            hit=[]
            for q in range(i,min(i+3,len(t))):
                for l in t[q].split('\n'):
                    if not re.search('unrestrict|deficit',l,re.I) : continue
                    tk=[x for x in toks(l) if abs(x[1])>=100 or x[1]==0]
                    for j,x in enumerate(tk):
                        if abs(x[1])==abs(int(unp)) or (int(unp)%1000==0 and abs(x[1])*1000==abs(int(unp))): hit.append((j,x[0],len(tk)))
            for force in [None,0,2,1,3]:
                z=solve(L,al=os.path.basename(f).startswith('AL '),force=force)
                if not z: continue
                good=[h for h in hit if abs(h[1]-z['edge'])<=8 or (h[0]==z['col'] and h[2]==z['ncol'])]
                z['align']=bool(good)
                if r is None or (z['align'],z['tie'])>(r['align'],r['tie']): r=z
                if z['align'] and z['tie']: break
        else: r=solve(L,al=os.path.basename(f).startswith('AL '))
        if not r: continue
        if not re.search(r'accompanying|integral part|notes to|see (independent|note)',t[i]+(t[i+1] if i+1<len(t) else ''),re.I) and sum(1 for a in r['cls'] if a[2])<8: continue
        if sum(1 for a in r['cls'] if a[2])<4 and re.search(r'\b'+Z+r'\b.*\b'+Y+r'\b|\b'+Y+r'\b.*\b'+Z+r'\b|table\s+\d|million',t[i],re.I): continue
        if re.search(r'long.?term liab',' '.join(a[1] for a in r['cls']),re.I) and sum(1 for a in r['cls'] if a[2])<=4 and re.search(Z,t[i]): continue
        k=1
        if unp is not None:
            u=f"{abs(int(unp)):,}"; u2=f"{abs(round(unp/1000)):,}"
            if u in txt: r['scale']=1
            elif int(unp)%1000==0 and u2 in txt: r['scale']=1000
            else: continue
        r['page']=i+1
        if best is None or (r.get('align',False),r['tie'])>(best.get('align',False),best['tie']): best=r
        if r['tie'] and r.get('align',True): break
    return best
