"""Reader for cash and modified cash basis reports. Returns figures only when the arithmetic of the statements ties:
fb   General Fund assigned, unassigned and committed balances (the classes add to the total, which equals the ending balance on the operating statement)
gfx  General Fund expenditures (revenue less expenditures equals the next line, or beginning plus the change equals ending)
rev  revenue of all funds, without transfers or borrowing
debt long-term debt outstanding (beginning + additions - reductions = ending), or 0 when nothing in the report points to debt
pen  net pension liability (total liability - plan assets = net), or 0 when the report shows no pension plan"""
import re
from third import vals,lab,near,head,scale,tcol,soa,CAT
OUT=r"management.{0,3}s discussion|condensed|supplementary|supplemental|combining|non-?major|fiduciary|agency|budget|table of contents|statistical|proprietary|enterprise|\bwater\b(?! plant)|\bsewer\b"
REV=r'total (operating )?(revenues?|receipts|cash receipts)|total revenues? (received|collected)'
EXP=r'total (expenditures?|disbursements|cash disbursements|expenses)'
END=r'(total )?(fund (balances?|equity)|cash( and (cash equivalents|investments))?( basis)?( fund)?( balances?)?|balances?|net position|total fund balances?).*(end\b|ending|april 30|june 30|december 31|march 31|september 30)|ending|end of (the )?(fiscal )?year|total fund balance$'
def lines(pg,i,n=2): return [l for p in pg[i:i+n] for l in p.split('\n')]
BALROW=re.compile(r"(beginning |ending |total |cash basis |net )*(fund ?balances?|fund equity|cash ?balances?|cash|balances?|net position|cash and investments?|cash and cash equivalents)\b|begin|end(ing)? (of|bal)")
def oper(pg,scanned=False):
    """governmental funds operating statement, General Fund first. The first column must tie: revenue - expenditures = excess, and beginning + change = ending"""
    for i,p in enumerate(pg):
        L=[l for l in p.split('\n') if l.strip()]; h=' '.join(L[:16]); t=' '.join(L[:5]); k=next((j for j,l in enumerate(L) if re.match(REV,lab(l)) and vals(l)),None)
        if k is None or not re.search(r'expenditures?|disburse',h+p,re.I) or re.search(OUT,t,re.I) or re.search(r'budget|fiduciary|proprietary|\bactual\b|variance|financial analysis|percent|discussion',' '.join(L[:16]),re.I) or re.search('reconcil',t,re.I): continue
        if not re.search(r'\bgeneral\b|\btown\b|corporate',h,re.I): continue
        G=re.search(r'\bgeneral\b|\btown\b(?! of)|corporate',h,re.I)
        R=X=D=None; af=0; W=[]; BR=[]; loan=ds=False
        for l in lines(pg,i,2):
            q=lab(l); v=vals(l); af+=bool(X)
            if X and v and re.match(REV,q): break
            if not v: continue
            nz_=any(abs(z[0])>=100 for z in v)
            if nz_ and not R and re.search(r'proceeds|loan|borrow|debt issue',q): loan=True
            if nz_ and re.search(r'princip|debt service|interest expense|interest on|loan pay|lease pay|note pay|debt pay|proceeds from (loan|note|debt|borrow)|loan proceeds',q): ds=True
            if re.match(REV,q) and not X: R=R or v
            elif re.match(EXP,q): X=X or v
            elif X:
                if D is None and af<=8: D=v
                W.append(v)
                if BALROW.match(q): BR.append(v)
        if not(R and X) or X[0][0]<=0: continue
        if sum(1 for z in (R,X,*W) for q in z if q[0] and q[0]%1000==0)>.8*sum(1 for z in (R,X,*W) for q in z if q[0]): continue   # rounded figures are not the statement
        c=X[0][1]
        if scanned and sum(1 for l in lines(pg,i,2) for v in [vals(l)] if len(v)>1 and v[0][1]<c-9)>2: continue   # the General Fund column was not recognized in this row
        g=lambda z,t=9: near(z,c,t) if z else None; r0=g(R)
        if r0 is None: continue
        if scale(p)!=1: continue   # these reports are small; a page in thousands is the discussion, not the statement
        d=r0-X[0][0]; w0=[g(v) for v in W]
        if not any(z is not None and abs(z-d)<=2 for z in w0[:4]) and not any(m is not None and n is not None and abs(d+m-n)<=2 for j,m in enumerate(w0[:14]) for n in w0[j+1:j+4]): continue
        e0=None; bz=[g(v) for v in BR]; bz=[z for z in bz if z is not None]
        for m in range(len(bz)-1,0,-1):
            if any(abs(bz[n]+z-bz[m])<=2 and abs(z)!=abs(bz[m]) for n in range(m) for z in w0 if z is not None) and bz[m]!=0: e0=bz[m]; break
        if e0 is None: continue
        w=[x[0] for x in R]; one=len(w)==1; tot=w[-1] if one or abs(sum(w[:-1])-w[-1])<=2 else w[-2] if len(w)>2 and abs(sum(w[:-2])-w[-2])<=2 else None
        return dict(gfx=X[0][0],end=e0,gov=tot,one=one,loan=loan,ds=ds,page=i+1,sc=scale(p))
    return None
def bal(pg,end):
    """classes of the General Fund balance"""
    for i,p in enumerate(pg):
        h=head(p,12)
        if not re.search(r'balance\s+sheet|assets.{0,60}(fund\s+balance|liabilit|equity|net position)|fund\s+balances?|cash\s+balances?|financial position',h,re.I|re.S) or re.search(OUT,head(p,5),re.I): continue
        L=p.split('\n')
        for n,l in enumerate(L):
            v=vals(l)
            if not v or not re.match(r'total|ending|fund ?balance|cash basis fund|balance|unassigned',lab(l)) or abs(v[0][0]-end)>2: continue
            pos=v[0][1]; s=dict(nonsp=0,restr=0,com=0,asg=0,una=0); cur=None; un=0; hit=False
            st=next((j for j in range(n-1,max(-1,n-60),-1) if re.match(r'^\W*(cash basis |cash )?(fund\s+(balance|equit)|balances?\W*$|net position\W*$)',L[j].strip(),re.I) and near(vals(L[j]),pos) is None or re.match(r'^\W*total (liabilit|deferred inflow|assets)',L[j].strip(),re.I)),None)
            if st is None: continue
            for j in range(st+1,n):
                q=re.sub(r'^\W*(fund balances?\W*)','',lab(L[j])); x=near(vals(L[j]),pos)
                for c,rx in CAT:
                    if re.match(rx,q): cur=c; hit=True; break
                if re.match('total',q) or not x: continue
                if cur is None: un+=1; continue
                s[cur]+=x
            if hit and not un and abs(sum(s.values())-end)<=2: return dict(fb=s['com']+s['asg']+s['una'],parts=s,page=i+1)
    return None
DEBT=re.compile(r'bonds? payable|notes? payable|loans? payable|general obligation|revenue bonds?|installment (contract|note|loan|purchase)|capital lease|lease (liabilit|payable|purchase)|long-?term debt|promissory|debt certificates?|principal|line of credit|financ(ed|ing) (purchase|agreement|lease)|loan (from|agreement|with)|mortgage|sbita|right.to.use',re.I)
def debt(pg,start):
    """roll-forward tables of long-term debt"""
    T=[]; hint=0; loose=[]
    for i in range(start,len(pg)):
        p=pg[i]; L=p.split('\n')
        for n,l in enumerate(L):
            q=lab(l); v=[x[0] for x in vals(l)]
            if DEBT.search(l) and not re.search(r'no (long|debt|outstanding|bond)|did not have|does not have|not have any|not recorded|not reported|policy|restricted for',' '.join(L[max(0,n-1):n+2]),re.I):
                near_=' '.join(L[max(0,n-2):n+3])
                if re.search(r'\$\s?[1-9]|(?<![\d,])[1-9]\d{0,2},\d{3}',near_) and not re.search(r'debt (limit|margin|capacity)|legal (debt|limit)|assessed val|equalized|governmental securities|insured|federal deposit|treasury|agency',near_,re.I): hint+=1
            if len(v)==3 and re.search(r'\btotals?\b',q) and re.search('govern|business|proprietary|enterprise',q) or len(v)==4 and re.search(r'\btotals?\b',q) and re.search('govern|business|proprietary|enterprise',q) and v[3]<v[2] and abs(v[0]+v[1]-abs(v[2])-v[3])>2:   # the additions or the reductions column is empty
                z=v[2] if min(abs(v[0]-abs(v[1])-v[2]),abs(v[0]+v[1]-v[2]))<=2 else None
                if z is not None: v=[v[0],0,v[0]-z,z] if v[0]>=z else [v[0],z-v[0],0,z]
            if len(v)<4 or not re.search(r'begin|balance|july 1|january 1|may 1|april 1|october 1',' '.join(L[max(0,n-25):n+1]),re.I) or not re.search(r'addition|issue|increase|proceeds|new|borrow',' '.join(L[max(0,n-25):n]),re.I) or not re.search(DEBT,' '.join(L[max(0,n-25):n+1])): continue
            if re.search(r'capital asset|depreciat|pension|building|vehicle|equipment(?!.*(loan|note|lease))',' '.join(L[max(0,n-12):n+1]),re.I) and not re.search(DEBT,l) and not re.match('total',q): continue
            b=v[0]; ok=None
            if len(v)>=4 and abs(b+v[1]-abs(v[2])-v[3])<=2: ok=v[3]
            if ok is not None: T.append((i+1,n,bool(re.search(r'\btotals?\b',q)),q,b,ok))
            elif re.search(r'\btotals?\b',q) and re.search('govern|business|proprietary|enterprise',q): loose.append((i+1,n,q))
    if T and any(abs(l[0]-t[0])<=1 for l in loose for t in T): return None,'a second total does not tie',[t[0] for t in T]
    if not T: return (0,'none',[]) if not hint else (None,'hint %d'%hint,[])
    # grand totals first, otherwise totals of separate tables, otherwise single rows
    tot=[t for t in T if t[2]]; rows=[t for t in T if not t[2]]
    G=[t for t in tot if re.search('govern',t[3])]; B=[t for t in tot if re.search('business|proprietary|enterprise',t[3])]
    if len(G)==1 and len(B)<=1 and len(tot)==1+len(B):
        g=[t for t in rows if t[1]<G[0][1] and t[0]<=G[0][0]]; o=[t for t in rows if t not in g]
        if B and B[0][5]==G[0][5]: return None,'equal totals',[t[0] for t in tot]
        if B: return G[0][5]+B[0][5],'two totals',[t[0] for t in tot]
        if len(o)==1: return G[0][5]+o[0][5],'total and a business-type row',[t[0] for t in tot]
        if not o: return G[0][5],'total',[t[0] for t in tot]
        return None,'business-type rows without a total',[t[0] for t in tot]
    if tot:
        e=[t[5] for t in tot]; m=max(e)
        if len(e)==1 or abs(sum(e)-2*m)<=5 or len(set(e))==1:
            s=sum(t[5] for t in rows)
            if s and abs(s-m)<=3 or len(tot)>1 or not rows: return m,'total',[t[0] for t in tot]
            return None,'rows %d and total %d differ'%(s,m),[t[0] for t in T]
        if len(tot)==2 and 'govern' in tot[0][3] and 'business' in tot[1][3]: return sum(e),'two totals',[t[0] for t in tot]
        return None,'several totals',[t[0] for t in tot]
    if len(rows)==1: return rows[0][5],'one row',[rows[0][0]]
    if len({t[0] for t in rows})==1 and all(b[1]-a[1]<=3 for a,b in zip(rows,rows[1:])):
        L=pg[rows[0][0]-1].split('\n'); ns={t[1] for t in rows}
        if not any(len(vals(L[n]))>=3 for n in range(max(0,rows[0][1]-4),min(len(L),rows[-1][1]+6)) if n not in ns):
            acc=[]   # a row equal to the sum of the rows just above it is a subtotal
            for t in rows:
                k=next((j for j in range(len(acc)-1,-1,-1) if acc[j:] and abs(sum(acc[j:])-t[5])<=2 and abs(sum(q[4] for q in rows[:rows.index(t)][j:])-t[4])<=2 and (len(acc)-j>1 or not t[3])),None)
                if k is None: acc.append(t[5])
            if len(acc)<len(rows) or any(not t[3] for t in rows): return None,'unlabeled totals',[rows[0][0]]
            return sum(acc),'all rows',[rows[0][0]]
    return None,'no total row',[t[0] for t in rows]
def pension(pg,start):
    """net pension liability of the one plan in the report"""
    x='\n'.join(pg[start:]); plan=re.search(r'\bimrf\b|municipal retirement|retirement (system|plan|fund|program)|pension (plan|fund|benefit|liab|trust)|deferred compensation plan|\bpers\b|\blagers\b|\bipers\b',x,re.I)
    if not plan: return 0,'no plan',[]
    # shared state plans: "the City reported a liability of $X for its proportionate share"
    y=re.sub(r'\s+',' ',x); S=[]
    for m in re.finditer(r"(?:reported|had|has|recognized|recorded)[^.$]{0,40}(liability|asset|\(asset\))[^.$]{0,60}(?:of|was|totaling|:)\s*\$\s?([\d,]{4,})[^.]{0,120}(?:proportionate|share)|proportionate share of the (?:collective )?net pension (liability|asset)[^.$]{0,60}(?:was|of|:)\s*\$\s?([\d,]{4,})",y,re.I):
        k=(m.group(1) or m.group(3)).lower(); q=int(re.sub(r'\D','',m.group(2) or m.group(4)) or 0); w=y[max(0,m.start()-160):m.end()+60]
        if re.search(r'opeb|other post|health',w,re.I): continue
        if q and (k,q) not in S: S.append((k,q))
    if S:
        if len(S)>1 and len(re.findall(r'(?i)(police|fire|public safety|mfprsi|psprs|leoff|slep)[^.]{0,40}(pension|retirement)',y))==0: return None,'several plan shares',[]
        return sum(q for k,q in S if k=='liability'),'share %d'%len(S),[]
    # each plan's own table: total liability, plan assets, net liability; opening row, changes, closing row
    T=[]
    for i in range(start,len(pg)):
        L=pg[i].split('\n')
        if not re.search('pension|imrf',pg[i],re.I) or re.search('budget',head(pg[i],8),re.I): continue
        op=None
        for n,l in enumerate(L):
            q=lab(l); v=[a[0] for a in vals(l)]
            if len(v)>=3 and re.search(r'balance|beginning|ending|total.{0,30}20\d\d',q) and v[0]>v[1]>0 or len(v)>=3 and re.match(r'(balances?|ending|beginning)',q) and v[0]>0 and v[1]>0:
                if abs(v[0]-v[1]-v[2])>1: continue
                if op is not None and 4<=n-op<=30: T.append((i+1,n,v[2])); op=None
                else: op=n
    # ten-year schedules: latest year first
    for i in range(start,len(pg)):
        A=B=None
        for n,l in enumerate(pg[i].split('\n')):
            q=lab(l); v=[a[0] for a in vals(l)]
            if not v: continue
            if re.search(r'total pension liab.{0,30}end',q): A=v; B=None
            elif A and re.search(r'(fiduciary|plan) net position.{0,30}end',q): B=v
            elif A and B and re.search(r'net pension (liab|\(?asset)',q):
                if abs(A[0]-B[0]-v[0])<=1 and v[0] not in [t[2] for t in T]: T.append((i+1,n,v[0]))
                A=B=None
    n_=lambda rx: len(re.findall(rx,x,re.I)); plans=(n_(r'\bimrf\b|illinois municipal retirement|lagers|omrf|municipal retirement')>0)+(n_(r'police pension|police retirement')>2)+(n_(r"fire(fighters?|men).{0,3} (pension|retirement)|fire pension")>2)+(n_(r'\bslep\b|sheriff.s law enforcement')>5)+(n_(r'elected county official|\becos?\b')>5)
    if T and len(T)==max(1,plans): return sum(max(0,t[2]) for t in T),'table %d'%len(T),[t[0] for t in T]
    return None,'tables %d, plans %d'%(len(T),plans),[]
def business(pg):
    """receipts of the enterprise funds, without transfers and borrowing; 0 when there are none, None when they cannot be read"""
    seen=False
    for i,p in enumerate(pg):
        h=head(p,12)
        if not re.search(r'proprietary|enterprise|business.type',h,re.I) or re.search(r'discussion|table of|combining|non-?major enterprise|budget|cash flows|net position$|activities and net|as noted',head(p,6),re.I) or re.search(r'governmental activities|governmental funds',h,re.I): continue
        O=None; add=0; k=None; one=None
        for l in lines(pg,i,2):
            q=lab(l); v=vals(l)
            if not v: continue
            if re.match(r'total (operating )?(receipts|revenues?)',q) and O is None:
                O=v; k=tcol([a[0] for a in v]); k=k if k is not None else 0 if len(v)==1 or len(v)==2 and re.search('internal service',h,re.I) else 1 if len(v)==2 and v[0][0]==v[1][0] else None
                if k is None: return None
                seen=True; continue
            if O and re.match(r'(total )?(operating )?(disbursements|expenses|expenditures)',q): continue
            if O and re.match(r'(change|net (change|increase|income)|increase|cash balance|fund balance|net position)',q): break
            if O and re.search(r'interest (income|on inv|earn|rev|receiv)|^interest$|investment (income|earn)|intergovernmental|grant|miscellaneous|property tax|rent|assessment|contribution|use of money',q) and not re.search('expens|paid|princip|proceeds|transfer',q):
                x=near(v,O[k][1],8)
                if x and x>0: add+=x
        if O: return O[k][0]+add
    return None if seen else -1
DROP=lambda q: re.search(r'proceeds|premium|loan|borrow|debt issue|bonds? issue|transfer|issuance of',q) and not re.search('sale of|princip|interest|payment|service|^total|insurance|^general',q)
def wide(pg):
    """all revenue from the government-wide statement of activities without borrowing and transfers. Tied: program revenue less cost = net, and net plus general revenue = change.
    The statement may be split over two facing pages: labels on the left, the last columns on the right in the same order"""
    for i,p in enumerate(pg):
        h=head(p,14)
        if not re.search('activit|receipts|function',h,re.I) or re.search('discussion|condensed|budget|combining',head(p,6),re.I) or not re.search('governmental activities|total governmental',p,re.I): continue
        rows=[]; keep=''
        for l in p.split('\n'):
            if not l.strip(): continue
            v=[a[0] for a in vals(l)]; q=lab(l)
            if v: rows.append(((keep+' '+q).strip() if re.match('total',keep) and not re.match('total',q) else q,v)); keep=''
            else: rows.append((q,[])); keep=q
        g=b=t=None
        for n,(q,v) in enumerate(rows):
            if len(v)<3: continue
            if re.match(r'total govern',q) and not re.match('total government$',q): g=g or v
            elif re.match(r'total (business|proprietary)',q): b=b or v
            elif re.match(r'total( primary government| government)?\W*$',q) and g and not t: t=v; nt=n
        c=t or g
        if not c or (b and not t): continue
        if not t: nt=next(n for n,r in enumerate(rows) if r[1] is g)
        E=abs(c[0]); pr=None
        for k in (4,3,2,1):
            if len(c)>k+1 and any(abs(sum(c[1:1+k])-E-z)<=2 or abs(sum(c[1:1+k])-E+z)<=2 and sum(c[1:1+k])<E for z in c[1+k:]): pr=sum(c[1:1+k]); break
        if pr is not None:
            G=C_=None; drop=0
            for q,v in rows[nt+1:]:
                if re.match(r'total general',q) and v: G=G or v
                elif G is None and v and DROP(q) and not(len(v)>1 and v[-1]==-v[-2]): drop+=v[-1]
                elif re.match(r'(net )?(change|increase|decrease|excess)',q) and G and v and C_ is None: C_=v
            if not G or not C_ or abs(pr-E+G[-1]-C_[-1])>2: continue
            return dict(rev=pr+G[-1]-drop,page=i+1,drop=drop,cost=E)
        # facing pages
        if i+1>=len(pg) or not 2<=len(c)<=4 or not re.search('net|change',head(pg[i+1],12),re.I): continue
        pr=sum(c[1:]); N=[[a[0] for a in vals(l)] for l in pg[i+1].split('\n')]; N=[v for v in N if v]
        at=next((n for n,v in enumerate(N) if abs(v[-1]-(pr-E))<=2),None)
        if at is None or pr==E: continue
        k=next((k for k in range(at+2,len(N)) if abs(N[k][-1]-N[k-1][-1]-N[at][-1])<=2),None)
        if k is None: continue
        G=N[k-1]; it=N[at+1:k-1]
        if abs(sum(v[-1] for v in it)-G[-1])>2 and not any(abs(sum(v[-1] for v in it[m:])-G[-1])<=2 for m in range(1,min(4,len(it)))): continue
        lt=next((n for n in range(nt+1,len(rows)) if re.match(r'total general',rows[n][0])),None)
        if lt is None: continue
        LB=[q for q,v in rows[nt+1:lt]]; drop=0; ok=True
        for m in range(1,len(LB)+1):
            if DROP(LB[-m]):
                if m>len(it): ok=False; break
                drop+=0 if len(it[-m])>1 and it[-m][-1]==-it[-m][-2] else it[-m][-1]
        if ok: return dict(rev=pr+G[-1]-drop,page=i+1,drop=drop,cost=E,facing=True)
    return None
CELL=re.compile(r'(?<=\s\s)\S(?:\S| (?=\S))*'); FIX=str.maketrans('OoIl|','00111')
WORD=((r'ex(?!c)[a-z.\-]*','expenditures'),(r'd[il1]s[a-z.\-]*','disbursements'),(r'rev[a-z.\-]*','revenues'),(r'rec(?!on)[a-z.\-]*','receipts'))
def similar(printed,needed):
    """the same digits but for one lost, added or changed, or only the last group was read"""
    a,b=str(abs(int(printed))),str(abs(int(needed)))
    if needed<=0: return False
    if len(b)>len(a) and len(a)>=3 and b.endswith(a): return True
    if len(a)==len(b): return sum(x!=y for x,y in zip(a,b))<=1
    if abs(len(a)-len(b))!=1: return False
    l,k=(a,b) if len(a)>len(b) else (b,a); return any(l[:i]+l[i+1:]==k for i in range(len(l)))
DATE=re.compile(r'((?:january|february|march|april|may|june|july|august|september|october|november|december)\b)[ ,.]{0,4}[\dIlOoi]{1,2}(?!\d|,\d{3})(?:[ ,.]{1,4}(?:20|2\(\))\d\d)?(?!\d|,\d{3})',re.I)
def scan(x):
    """text recognition: figures without a comma, with a period for a comma or with a lost parenthesis, and misspelled totals. Positions are kept"""
    def num(m):
        s=m.group(); t=re.sub(r'^[\$_sS=.\- ]+(?=[\dOoIl(])','',s).translate(FIX)
        if re.search(r'[A-Za-z]',t) or not re.search(r'\d',t): return s
        d=re.sub(r'\D','',t); neg='(' in t or t.endswith(')')
        if re.fullmatch(r'\(?\d{1,3}(?:[ .,]\s?\d{3})+\)?',t) or re.fullmatch(r'\(?\d{4,7}\)?',t) and not 1985<=int(d)<=2040 or neg and re.fullmatch(r'\(?\d{1,3}\)?',t): return (f'({int(d):,})' if neg else f'{int(d):,}').rjust(len(s))
        return s
    o=[]
    for l in x.split('\n'):
        l=DATE.sub(lambda m:m.group(1).ljust(len(m.group())),l)
        for a,b in WORD: l=re.sub(r'(?i)^(\s*)tota[l1i][\s_]{1,3}'+a,lambda m:m.group(1)+'Total '+b,l)
        o.append(CELL.sub(num,l) if re.search(r'\d',l) else l)
    return '\n'.join(o)
def oper_scan(pg):
    """like oper for scanned pages, where a figure or two of the General Fund column may be misread. A missing figure is derived only when the rest of the column proves it:
    revenue - expenditures = excess, and beginning + change = ending. "soft" means the ending balance is not printed legibly and the balance sheet has to show it"""
    for i,p in enumerate(pg):
        L=[l for l in p.split('\n') if l.strip()]; h=' '.join(L[:16]); t=' '.join(L[:5]); k=next((j for j,l in enumerate(L) if re.match(REV,lab(l)) and vals(l)),None)
        if k is None or re.search(OUT.replace('|non-?major',''),t,re.I) or re.search(r'budget|fiduciary|proprietary|\bactual\b|variance|financial analysis|percent|discussion',h,re.I) or re.search('reconcil',t,re.I) or not re.search(r'\bgeneral\b|\btown\b|corporate',h,re.I) or scale(p)!=1: continue
        R=X=None; W=[]; BR=[]; loan=ds=False; al=[]
        for l in lines(pg,i,2):
            q=lab(l); v=vals(l)
            if X and v and re.match(REV,q): break
            if not v: continue
            nz_=any(abs(z[0])>=100 for z in v)
            if nz_ and not R and re.search(r'proceeds|loan|borrow|debt issue',q): loan=True
            if nz_ and re.search(r'princip|debt service|interest expense|interest on|loan pay|lease pay|note pay|debt pay|proceeds from (loan|note|debt|borrow)|loan proceeds',q): ds=True
            if re.match(REV,q) and not X: R=R or v
            elif re.match(EXP,q): X=X or v
            elif X:
                W.append(v)
                if BALROW.match(q): BR.append((q,v))
            al.append(v)
        if not(R and X) or len(R)<2 and len(X)<2: continue
        c=min(z[0][1] for z in (R,X,*[b for _,b in BR])) if BR else min(R[0][1],X[0][1]); first=[z[0][1] for z in al if len(z)>1]
        if sum(a<c-9 for a in first)>2: continue
        g=lambda z: near(z,c+3,9); r,e=g(R),g(X); w=[g(v) for v in W]; b=[g(v) for _,v in BR]
        near2=lambda x,y: x is not None and y is not None and abs(x-y)<=2; CH=r'change|increase|decrease|excess|deficien|over \(?under|differ'
        Q=[(lab(l),g(vals(l))) for l in lines(pg,i,2) if vals(l)]; n0=next((n for n,(q,_) in enumerate(Q) if re.match(EXP,q)),0); Q=Q[n0+1:]
        kb=next((n for n,(q,x) in enumerate(Q) if BALROW.match(q) and not re.search(CH,q)),None)
        if kb is None: continue
        ke=next((n for n in range(kb+1,min(len(Q),kb+5)) if BALROW.match(Q[n][0]) and not re.search(CH+'|adjust|restate',Q[n][0])),None)
        beg=Q[kb][1]; end=Q[ke][1] if ke is not None else None; adj=sum(x or 0 for q,x in Q[kb+1:ke or kb+1] if re.search('adjust|restate|prior',q)); pre=[(q,x) for q,x in Q[:kb] if x is not None]
        d=pre[0][1] if pre else None; chg=pre[-1][1] if pre and (len(pre)==1 or re.search(CH,pre[-1][0])) else None
        oth=[x for q,x in pre[1:-1]]; e2=near2(chg,d) and not any(oth) or d is not None and chg is not None and (any(near2(d+x,chg) for x in oth) or bool(oth) and near2(d+sum(oth),chg)); e3=beg is not None and chg is not None and near2(beg+chg+adj,end); soft=False; how=''
        if r is not None and e is not None and e2 and e3 and not near2(r-e,d):   # one of the two totals is misread: it must be nearly the figure the column calls for
            r1,e1=e+d,r-d; A=similar(r,r1); B_=similar(e,e1)
            if A!=B_: r,e=(r1,e) if A else (r,e1)
        if r is not None and e is not None and e>0:
            dd=r-e
            if beg is not None and end is not None and (e3 and (near2(dd,d) or e2 and near2(dd,chg)) or not oth and near2(beg+dd+adj,end)): how='all'
            elif near2(dd,d) and e2 and (beg is None)!=(end is None): end=beg+chg+adj if end is None else end; soft=True; how='one balance missing'
        elif (r is None)!=(e is None) and e2 and e3: e,r=(r-d,r) if e is None else (e,e+d); how='derived from the rest of the column'
        if not how or not e or e<=0: continue
        n=[x[0] for x in R]; one=len(n)==1; tot=n[-1] if one or abs(sum(n[:-1])-n[-1])<=2 else n[-2] if len(n)>2 and abs(sum(n[:-2])-n[-2])<=2 else None
        if tot is None:   # the total column proves itself
            z=X[-1]; dd=n[-1]-z[0]
            if abs(R[-1][1]-z[1])<=9 and any(abs(near(v,z[1],9)-dd)<=2 for v in W[:3] if near(v,z[1],9) is not None): tot=n[-1]
        return dict(gfx=e,end=end,gov=tot,one=one,loan=loan,ds=ds,page=i+1,sc=1,soft=soft,how=how)
    return None
def run(x,scanned=False):
    if scanned: x=scan(x)
    pg=x.split('\f'); o=dict(v={},why=[]); a=oper(pg,scanned) or (scanned and oper_scan(pg) or None)
    if not a: o['why'].append('operating statement'); return o
    sc=a['sc']; b=bal(pg,a['end']); o['oper']=a.get('how')
    if a.get('soft') and not b: o['why'].append('ending balance not confirmed by the balance sheet'); return o
    o['v']['gfx']=a['gfx']*sc
    if b and not (scanned and b['fb']==0): o['v']['fb']=b['fb']*sc; o['parts']=b['parts']   # a blank cell in a scan reads as zero
    else: o['why'].append('fund balance classes')
    prop=any(re.search(r'proprietary fund|enterprise fund|business.type',head(p,8),re.I) and len(re.findall(r'\d,\d{3}',p))>8 for p in pg); s=soa(pg)
    loan=lambda i: any(re.search(r'proceeds|loan|borrow|debt issue|bond',lab(l)) and not re.search('sale of|princip|interest|payment|service',lab(l)) and any(abs(v[0])>=100 for v in vals(l)) for l in pg[i-1].split('\n'))
    if s and not loan(s['page']) and not (s['page']<len(pg) and re.search('activit',head(pg[s['page']],8),re.I) and loan(s['page']+1)): o['v']['rev']=s['rev']; o['sexp']=s['exp']
    if 'rev' not in o['v'] and sc==1:
        z=wide(pg)
        # never less than the governmental funds alone, unless borrowing or transfers explain it
        if z and (a['gov'] is None or a['loan'] or z['rev']>=.97*a['gov']): o['v']['rev']=z['rev']; o['wide']=z
    if 'rev' not in o['v'] and prop and a['gov'] is not None and not a['loan']:
        z=business(pg)
        w=next(([abs(x[0]) for x in vals(l)] for p in pg[:a['page']] if re.search('activit',head(p,14),re.I) and not re.search('discussion|condensed|as noted',head(p,6),re.I) for l in p.split('\n') if re.match(r'total business.?type',lab(l)) and len(vals(l))>2),None)
        # program receipts of business-type activities on the government-wide statement: one of the running sums must be close
        if z and not(w and any(abs(sum(w[1:1+m])-z)<=.03*z for m in (1,2,3))): z=None
        if z is not None and z>=0: o['v']['rev']=(a['gov']+z)*sc; o['biz']=z
    if a['one'] and not s and 'rev' not in o['v']: o['why'].append('revenue: one column only')
    elif a['gov'] is not None and not prop and not a['loan']:
        g=a['gov']*sc
        if s and abs(g-s['rev'])>max(2,.02*abs(g)): o['why'].append('revenue: funds %d, activities %d'%(g,s['rev'])); o['v'].pop('rev',0)
        else: o['v']['rev']=g
    if 'rev' not in o['v'] and not any('revenue' in w for w in o['why']): o['why'].append('revenue of all funds')
    n0=max(a['page'],b['page'] if b else 0); d,w,dp=debt(pg,n0)
    if d==0 and w=='none' and a['ds']: d,w=None,'debt payments but no debt table'
    if d is None: o['why'].append('debt: '+w)
    else: o['v']['debt']=d*sc
    q,w2,pp=pension(pg,n0)
    if q is None: o['why'].append('pension: '+w2)
    else: o['v']['pen']=max(0,q)*sc
    o['pages']=[b and b['page'],a['page']]+dp+pp; o['how']=(w,w2); o['prop']=prop
    return o
