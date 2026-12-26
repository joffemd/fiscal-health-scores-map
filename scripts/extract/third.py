"""A third, separate reader of the four main statements. A figure is returned only if it fits the arithmetic of its statement:
net position lines add to total net position; program plus general revenues less expenses equal the change in net position, and the
opening balance plus the change equals the closing balance; General Fund revenues less expenditures equal the excess; fund balance lines add to their total."""
import re,itertools
NUM=re.compile(r'(?<![\w.,])[\(\-–]?\s?\$?\s?[\(\-–]?\s?(\d{1,3}(?:,\d{3})+|\d{1,3})\)?(?![\d,.%]\d|%)|(?<=\s)(?:[-–—]+|\$\s*[-–—]+)(?=\s|$)')
def vals(l):
    """[(value, right edge)]"""
    o=[]; a=re.search(r'[A-Za-z]',l); c=re.search(r'(?<!\s)\s{2,}(?=[\$\(\-–—\d])|\s(?=\$)|\s(?=\(?\d{1,3},\d{3})',l[a.start():]) if a else None; c=(a.start()+c.start() if c else len(l)) if a else 0
    for m in NUM.finditer(l):
        if m.end()<=c or m.start()+1<c: continue
        s=m.group(); d=re.sub(r'\D','',s)
        if not d: o.append((0,m.end())); continue
        neg='(' in s or re.search(r'[-–]\s?\$?\s?\d',s); o.append((-int(d) if neg else int(d),m.end()))
    return o
def lab(l):
    m=re.search(r'(?<!\s)\s\s+(?:[\$\(\-–—]+\s*)?\d|\s\$|(?<!\s)\s{3,}[-–—]',l); s=(l[:m.start()] if m else l).strip().lower(); return re.sub(r'\s+',' ',re.sub(r'(\. ?){2,}|…',' ',s)).strip(' .:$')
def tcol(v):
    """position of the total column: the first figure that is the sum of two or more before it"""
    return next((k for k in range(2,min(len(v),5)) if abs(sum(v[:k])-v[k])<=2 and any(v[:k])),None)
def head(p,n=10): return ' '.join([l.strip() for l in p.split('\n') if l.strip()][:n])
def near(v,pos,tol=7):
    z=[x for x in v if abs(x[1]-pos)<=tol]; return min(z,key=lambda x:abs(x[1]-pos))[0] if z else None
OUT=r"management.{0,3}s discussion|condensed|required supplementary|combining|non-?major|fiduciary|budget|reconciliation of the|table of contents|statistical"
def scale(p): return 1000 if re.search(r'in thousands|\(thousands|000.?s omitted|amounts expressed in thousands',' '.join(p.split('\n')[:14]),re.I) else 1
def snp(pg):
    """unrestricted net position: total primary government column"""
    for i,p in enumerate(pg):
        h=head(p)
        if not re.search(r'net\s+position|net\s+assets|financial position',h,re.I) or re.search(OUT+r'|proprietary|statements? of activit|changes in (fund )?net|enterprise fund|internal service',h,re.I) or not re.search('liabilit',p,re.I) or re.search(r'md&a|financial analysis|position and operations|\btable (\d|[a-z]\b)|comparative|as noted earlier|component units?\b(?!.*(govern|activit))|component units? statement',head(p,7),re.I): continue
        L=(p+'\n'+(pg[i+1] if i+1<len(pg) and not re.search(r'total net (position|assets)',p,re.I) else '')).split('\n')
        for n,l in enumerate(L):
            if not re.match(r'(total )?net (position|assets)( \(deficit\)| \(deficiency\))?$|total net (position|assets)|total net \(?deficit',lab(l)) : continue
            v=vals(l)
            if not v: continue
            st=next((j for j in range(n-1,max(-1,n-40),-1) if re.match(r'^\W*net (position|assets|\(?deficit)',L[j].strip(),re.I) and not [x for x in vals(L[j]) if abs(x[0])>=100]),None)
            if st is None: continue
            k=tcol([x[0] for x in v]) or (0 if len(v)==1 or len(v)==2 and re.search(r'component|20\d\d\s+20\d\d',' '.join(L[:st][:16]),re.I) else None)
            if k is None and len(v)==2 and v[0][0]==v[1][0]: k=0
            if k is None: continue
            tot,pos=v[k]; s=0; u=None; un=0; one=len(v)==1 and all(len(vals(L[j]))<2 for j in range(st+1,n))
            for j in range(st+1,n):
                x=near(vals(L[j]),pos,99 if one else 7)   # a single-column statement may indent its totals
                if x is None: continue
                q=lab(L[j]); 
                if re.match(r'total',q): continue
                s+=x
                if re.match(r'\W*unrestricted|\W*unrestr|\W*\(?deficit\)?,? unrestricted',q): u=(u or 0)+x; un+=1
            c3=un==1 and abs(s-tot)>3 and k>=2 and [a[0] for a in v] and next((U for U in ([a[0] for a in vals(L[j])] for j in range(st+1,n) if re.match(r'\W*(total )?unrestricted',lab(L[j]))) if len(U)>k and tcol(U)==k and U[k]==u),None)
            if u is not None and (abs(s-tot)<=3 or c3 and i<len(pg)*.5) and un==1 and abs(tot)>100: sc=scale(p); return dict(unp=u*sc,np=tot*sc,page=i+1,col=k,sc=sc)
    return None
def soa(pg,np_=None):
    """expenses and revenues, total primary government"""
    for i,p in enumerate(pg):
        h=head(p,12)
        if not re.search(r'statements?\s+of\s+activit',h,re.I) or re.search(OUT+r'|as noted earlier|financial analysis',h,re.I): continue
        for w in ((0,1),(0,1,2),(0,)):
            L=[l for q in w if i+q<len(pg) and (q==0 or not re.search(r'balance sheet',head(pg[i+q],8),re.I)) for l in pg[i+q].split('\n')]
            g=b=t=None; ch=be=en=None; gr=[]; rs=[]
            for n,l in enumerate(L):
                q=re.sub(r'\b(modified )?cash basis (of )?','',lab(l)).replace('cash balances','net position').replace('cash balance','net position'); v=[x[0] for x in vals(l)]
                if not v or not any(abs(x)>=100 for x in v): continue
                if re.match(r'total gov\w+ activit',q): g=g or v
                elif re.match(r'total business',q): b=b or v
                elif re.match(r'total (primary|government$|functions|city|town|village|township|county|expenses$|activities)|totals?$',q): t=t or v
                elif re.match(r'(total )?(change|changes|increase|decrease|\(decrease)\b.*(net (position|assets)|in net$)|change$|net change',q) and ch is None: ch=v
                elif re.match(r'(total )?net (position|assets|\(?deficit).*(begin|january|july 1|april 1|october 1|start|restated)|(begin|beginning)\b|net (position|assets).{0,4}as (previously|restated)',q): be=(be or [])+[v]
                elif re.match(r'(total )?net (position|assets|\(?deficit).*(end|june 30|december 31|march 31|sept|\bclos)|(ending|end of)\b',q): en=en or v
                elif re.match(r'total (general|taxes)|total.*(general revenue|transfers|special item)',q): gr.append(v)
                elif re.match(r'prior period|restate|cumulative|adjust|correction|change in accounting|error',q): rs.append(v)
            if not(ch and en and be and (g or t)): continue
            k=tcol(en) or 0
            if k>=len(ch) or k==0 and (b or re.search('business',head(p,22),re.I)): continue
            sc=scale(p); 
            if np_ is not None and abs(en[k]*sc-np_)>2*sc: continue
            roll=any(k<len(x) and abs(x[k]+ch[k]-en[k])<=2 for x in be) or any(k<len(x) and k<len(z) and abs(x[k]+ch[k]+z[k]-en[k])<=2 for x in be for z in rs)
            if not roll: continue
            row=t if t and k else None
            if k and not row:
                if not(g and b): continue
                n=min(len(g),len(b)); row=[g[0]+b[0]]+[None]*0; parts=[[abs(x) for x in g[1:5]],[abs(x) for x in b[1:5]]]
            elif k==0: row=g or t
            if row[0]<0 and len(row)<=4 and tcol(row)==2: continue     # net cost by column on a continuation page, not expenses
            X=abs(row[0]); 
            if k==0 and t and g and abs(t[0])-abs(g[0])>3: continue     # a business-type column without a total column
            if X<100: continue
            if k and t and g and b and abs(abs(g[0])+abs(b[0])-X)>3: continue
            tg=[x[k if k<len(x) else -1] for x in gr]
            if k and not t: S={0}; [S.update({s+a+c for a in (sum(parts[0][:m]) for m in range(5)) for c in (sum(parts[1][:m]) for m in range(5))}) for s in (0,)]
            else: S={sum(abs(x) for x in row[1:1+m]) for m in range(1,5)}
            if any(abs(s+a-X-ch[k])<=3 for s in S for a in tg): return dict(exp=X*sc,rev=(X+ch[k])*sc,page=i+1)
    return None
def soa2(pg,np_=None):
    """the same figures when a total could not be read. Expenses are proven by program revenue less expenses = the printed net total, and the change in
    net position by its columns (governmental + business-type = total), by the opening and closing balances, or by net total + general revenue"""
    for i,p in enumerate(pg):
        h=head(p,12)
        if not re.search(r'statements?\s+of\s+act',h,re.I) or re.search(OUT+r'|as noted earlier|financial analysis',h,re.I): continue
        for w in ((0,),(0,1)):
            L=[l for q in w if i+q<len(pg) and (q==0 or not re.search(r'balance sheet',head(pg[i+q],8),re.I)) for l in pg[i+q].split('\n')]; g=b=t=ch=None; be=[]; en=[]; gr=[]; al=[]
            for l in L:
                q=lab(l); v=[x[0] for x in vals(l)]
                if not v or not any(abs(x)>=100 for x in v): continue
                if not gr and ch is None: al.append(v)
                if re.match(r'total gov\w+ activit',q): g=g or v
                elif re.match(r'total business',q): b=b or v
                elif re.match(r'total (primary|government$|functions|city|town|village|township|county|activities)|totals?$',q): t=t or v
                elif re.match(r'(total )?(change|changes|increase|decrease|\(decrease)\b.*(net (position|assets)|in net$)|change$|net change',q) and ch is None: ch=v
                elif re.search(r'begin|january|july 1|april 1|october 1',q): be.append(v)
                elif re.search(r'\bend|june 30|december 31|march 31|sept',q): en.append(v)
                elif re.match(r'total general|total.*(general revenue|transfers)',q): gr.append(v)
            biz=bool(b) or bool(re.search(r'business.?type',p,re.I)); row=t or (None if biz else g)
            if ch and not row and gr:      # the total line has no label: it is the largest line whose net cost plus general revenue is the change
                c0=ch[tcol(ch) or 0]; q=[v for v in al if len(v)>2 and abs(v[0])>=100 and any(abs(sum(abs(y) for y in v[1:1+m])-abs(v[0])-z)<=2 and any(abs(z+x[-1]-c0)<=2 for x in gr) for m in range(1,5) if len(v)>m+1 for z in v[m+1:])]
                q=[v for v in q if not biz or v[0]>0 and (not g or v[0]>abs(g[0]))]; row=max(q,key=lambda v:abs(v[0])) if q and (tcol(ch) or not biz) else None
                if row: g=b=None; biz=False
            if not ch or not row or abs(row[0])<100: continue
            if row[0]<0 and (biz or re.search('continued',h,re.I)): continue      # the net cost columns on a continuation page, not expenses
            X=abs(row[0]); net=next((z for m in range(4,0,-1) if len(row)>m+1 for z in reversed(row[m+1:]) if abs(sum(abs(y) for y in row[1:1+m])-X-z)<=2),None)
            if net is None or biz and (not g or not b or abs(abs(g[0])+abs(b[0])-X)>3): continue
            k=tcol(ch)
            if k is not None: C=ch[k]
            elif biz or g and t and abs(abs(t[0])-abs(g[0]))>3: continue
            else: C=ch[0]
            z=[any(len(x)>(k or 0) and len(y)>(k or 0) and abs(x[k or 0]+C-y[k or 0])<=2 for x in be for y in en), any(abs(net+x[-1 if len(x)<=(k or 0) else (k or 0)]-C)<=2 for x in gr)]
            if not any(z) and (k is None or be and en or any(len(x)>(k or 0) for x in gr)): continue
            sc=scale(p); e=[y[k or 0] for y in en if len(y)>(k or 0)]
            if np_ is not None and e and not any(z) and all(abs(y*sc-np_)>2*sc for y in e): continue
            return dict(exp=X*sc,rev=(X+C)*sc,page=i+1,alt=True)
    return None
CAT=(('nonsp',r'\W*(non.?spend|unspend|not in spend|reserved)'),('restr',r'\W*restrict'),('com',r'\W*commit(?!tee|ments)'),('asg',r'\W*assign'),('una',r'\W*(unassign|un-assign|unreserved|undesignated|unrestricted)'))
def bs(pg,late=lambda i:False):
    """General Fund assigned, unassigned and committed balances, first column of the governmental funds balance sheet"""
    for i,p in enumerate(pg):
        h=head(p,9)
        if not re.search(r'balance\s+sheet',h,re.I) or re.search(OUT+'|proprietary|enterprise|internal service',head(p,4),re.I) or late(i) or not re.search(r'\bgeneral\b',' '.join(p.split('\n')[:22]),re.I): continue
        L=p.split('\n')
        if not re.search(r'total fund (balance|equit)',p,re.I) and i+1<len(pg): L+=pg[i+1].split('\n')
        for n,l in enumerate(L):
            if not re.match(r'(total )?fund (balances?|equity)|total fund|total (municipal )?equity',lab(l)) or re.search('liabilit',l,re.I): continue
            v=vals(l)
            if not v or abs(v[0][0])<100 and not (len(v)>2): continue
            if not re.match('total',lab(l)): continue
            pos=v[0][1]; tot=v[0][0]; st=next((j for j in range(n-1,max(-1,n-70),-1) if re.match(r'^\W*(fund\s+(balance|equit)|municipal equity)',L[j].strip(),re.I) and near(vals(L[j]),pos) is None and not re.search('cont',L[j],re.I) or re.match(r'^\W*total (liabilit|deferred inflow)',L[j].strip(),re.I)),None)
            if st is None: continue
            s=dict(nonsp=0,restr=0,com=0,asg=0,una=0); cur=None; un=0
            for j in range(st+1,n):
                q=re.sub(r'^\W*(fund balances?\W*(\(deficits?\))?\W*)','',lab(L[j])); x=near(vals(L[j]),pos)
                for c,rx in CAT:
                    if re.match(rx,q): cur=c; break
                if re.match('total',q) or not x: continue
                if cur is None: un+=1; continue
                s[cur]+=x
            if not un and abs(sum(s.values())-tot)<=2: sc=scale(p); return dict({c:s[c]*sc for c in('com','asg','una')},fb=tot*sc,page=i+1)
    return None
def sre(pg,fb=None,late=lambda i:False):
    """General Fund expenditures"""
    for i,p in enumerate(pg):
        h=head(p,9)
        if not re.search(r'revenues?,?\s+(and\s+)?expenditures',h,re.I) or re.search(OUT+'|proprietary|enterprise',head(p,4),re.I) or re.search(r'budget|\bactual\b|variance|\boriginal\b|\bfinal\b',head(p,20),re.I) or late(i): continue
        L=p.split('\n')
        if not re.search(r'end of|ending|june 30|december 31',p[len(p)//2:],re.I) and i+1<len(pg): L+=pg[i+1].split('\n')
        R=X=D=E=None; after=0
        for l in L:
            q=lab(l); v=vals(l); after+=bool(X)
            if not v: continue
            if re.match(r'total revenue',q): R=R or v
            elif re.match(r'total expenditure',q): X=X or v
            elif X and D is None and after<=8 and R and re.search(r'exc|defic|over|under|before|net change|expenditures|revenues',q) and near(R,X[0][1],9) is not None and near(v,X[0][1],9)==near(R,X[0][1],9)-X[0][0]: D=v
            elif re.match(r'(total )?fund (balances?|equity).*(end|june 30|december 31|march 31|sept|april 30)|(ending|end of year)|balances?.*(end\b|ending|june 30|december 31)',q): E=v
        if not(R and X and X[0][0]>100): continue
        sc=scale(p); a=near(R,X[0][1]) ; e=E and near(E,X[0][1],9); d=D and near(D,X[0][1],9)
        if a is None: a=R[0][0]
        if d is None and D: d=D[0][0]
        if e is None and E: e=E[0][0]
        if fb is not None and d is not None and abs(a-X[0][0]-d)<=2 and e is not None and abs(e*sc-fb)<=2*sc: return dict(gfx=X[0][0]*sc,page=i+1)
    return None
def run(x):
    pg=x.split('\f'); o={}; P=[None]*4
    a=snp(pg); order=lambda c,b: c and (not a or -2<=c['page']-a['page']<=6) and (a or not b or c['page']<=b['page']) and c['page']<=max(len(pg)*(.55 if a or b else .35),25)
    c=soa(pg,a and a['np']) or soa2(pg,a and a['np'])
    if a:   # a component unit's own statements later in the report must not be taken for the government's
        c0=soa(pg) or soa2(pg)
        if c0 and c0['page']<a['page']-3: a,c=None,c0
    if a and not c and a['page']>len(pg)*.55: a=None
    if a: o['unp']=a['unp']; P[0]=a['page']
    if c: o['exp'],o['rev']=c['exp'],c['rev']; P[1]=c['page']
    lim=a and a['page']+14; late=lambda i: i>(lim or len(pg)*.45)
    b=bs(pg,late)
    if c and (c.get('alt') or not a) and not order(c,b): c=None; [o.pop(q,None) for q in('exp','rev')]; P[1]=None
    if b: o.update({k:b[k] for k in('asg','una','com')}); P[2]=b['page']
    s=sre(pg,b and b['fb'],late)
    if s: o['gfx']=s['gfx']; P[3]=s['page']
    return dict(v=o,pages=P,tied=bool(a and c),fund=bool(b and s))
