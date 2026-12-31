"""Read the seven financial inputs from the text of an ACFR (pdftotext -layout) and tie them to statement totals."""
import re,sys,json
from fy import Y,Z
NUM=re.compile(r'(?<![\w.,/])(\$?\s?\(?\s?\$?\s?-?\d{1,3}(?:,\s?\d{3})+(?:\.\d\d?)?\s?\)?|\$?\s?\(?\$?-?\d+(?:\.\d\d)?\)?|\$?\s?[-–—]{1,3})(?=\s|$|\$)')
def toks(line):
    out=[]
    for m in NUM.finditer(line):
        s=m.group(1); c=re.sub(r'[\s$,]','',s)
        if m.start(1)<8 and not re.match(r'^\s*[\$(]*[\d]',line): 
            continue
        if re.fullmatch(r'[-–—]+',c): out.append((0.0,m.end(1),True)); continue
        neg='(' in c or c.startswith('-'); d=re.sub(r'[()\-]','',c)
        if not d: continue
        v=float(d)
        if ',' not in s and v<1000 and '$' not in s and '(' not in c and '.' not in s and v!=0:
            # small ints: note refs or real small values
            if re.search(r'\bnotes?\s*$',line[:m.start(1)],re.I): continue
        out.append((-v if neg else v,m.end(1),False))
    return out
def split(line):
    m=re.search(r'\s{2,}[\$(]*\s?\(?[\d\-–—]',line)
    lab=re.sub(r'[\s$]+$','',line[:m.start()]) if m else re.sub(r'\s+[\$(]*\d[\d,]+.*$','',line)
    t=toks(' '*0+line)
    st=m.start() if m else len(lab)
    t=[x for x in t if x[1]>st+1]
    # drop leading note-number tokens
    if len(t)>1 and abs(t[0][0])<60 and not t[0][2] and t[0][0]>0 and max(abs(x[0]) for x in t)>2000 and re.search(r'^\D*\s{2,}\d{1,2}\s{2,}',line): t=t[1:]
    return lab.strip(),t
def lines(txt): return [l for l in txt.split('\n') if l.strip()]
BAD=re.compile(r'proprietary|fiduciary|enterprise funds?\b|custodial|internal service funds?\s*$|combining|condensed|discretely presented component units?\s*$|reconciliation of',re.I)
def head(p,n=9): return '\n'.join(lines(p)[:n])
def isnarr(p):
    ls=lines(p); 
    if len(ls)<12: return True
    k=sum(1 for l in ls if len([t for t in toks(l) if abs(t[0])>999 or t[2]])>=1)
    return k<8
def near(ts,pos,tol=7):
    c=[t for t in ts if abs(t[1]-pos)<=tol]
    return min(c,key=lambda t:abs(t[1]-pos))[0] if c else None
def eq(a,b,tol=3): return a is not None and b is not None and abs(a-b)<=max(tol,1e-6*abs(b))
def find(L,rx,neg=None,last=False):
    r=[]
    for i,(lab,t,raw) in enumerate(L):
        if t and re.search(rx,lab,re.I) and not (neg and re.search(neg,lab,re.I)): r.append((i,lab,t))
    if not r: return None
    return r[-1] if last else r[0]
def scale(p):
    h=head(p,14).lower()
    if re.search(r'(in|of) thousands|000.?s omitted|thousands of dollars',h): return 1000.
    return 1.
def prep(txt):
    L=[]; ls=lines(txt)
    for k,l in enumerate(ls):
        lab,t=split(l); 
        L.append((lab,t,l))
    # join wrapped labels: label line w/o numbers followed by line with numbers
    J=[]
    for k,(lab,t,l) in enumerate(L):
        if t and k and not L[k-1][1] and re.match(r'^(total|net position|change|excess|net \(|general revenues)',L[k-1][0],re.I) and len(L[k-1][0])<75 and (lab=='' or lab[:1].islower() or lab[:1] in '(,') and not L[k-1][0].endswith(':'):
            lab=L[k-1][0]+' '+lab
        J.append((lab,t,l))
    return J
HY=re.compile(r'business|enterprise',re.I)
def snp(pages):
    return snp_(pages,True) or snp_(pages,False)
def snp_(pages,strict):
    best=None
    for i,p in enumerate(pages):
        h=head(p)
        if not re.search(r'statements?\s+of\s+(net\s+(position|assets)|financial position)',h,re.I): continue
        if BAD.search(h) or re.search(r'activities\s*$',h.split('\n')[0],re.I) and 0: continue
        if isnarr(p): continue
        if re.search(r'management.{0,3}s\s+discussion|assets\s+exceeded|as noted earlier|financial analysis',head(p,8),re.I) or re.search(r'(city|county|town|village|case of).{0,40}assets\s+exceeded',re.sub(r'\s+',' ',p),re.I): continue
        if re.search(r'highlights|table a-|dollar change|percent',head(p,12),re.I) or (re.search(Z,head(p,12)) and re.search('change|governmental activities.*total',head(p,12),re.I) and re.search(Y+r'\s+'+Z+'|'+Z+r'\s+'+Y,head(p,14))) or len(re.sub(r'\s+',' ',lines(p)[0]))>110: continue
        if strict and re.search(r'\bfunds?\b|\bauthority\b.*\bauthority\b|water|sewer',head(p,11),re.I) : continue
        for w in (1,2,3):
            if i+w>len(pages): break
            if w>1 and BAD.search(head(pages[i+w-1])): break
            txt='\n'.join(pages[i:i+w])
            L=prep(txt)
            tn=find(L,r'^total\s+(net\s+(position|assets)|primary government net position)',r'liabilit',True) or find(L,r'^(net\s+position|net assets),?\s*(end|$)',None,True)
            tl=find(L,r'^total\s+liabilities$|^total\s+liabilities\b(?!.*(deferred|net|inflow|and))')
            un=find(L,r'^unrestricted\b',r'cash|invest|grants|general rev|contrib',True) or find(L,r'unrestricted\s*(\(deficit\)|net position)?$','cash|invest',True)
            if tn and un: break
        else: continue
        if not(tn and un): continue
        r=dict(page=i+1,w=w,warn=[]); f=scale(p)
        T=[t for t in tn[2]]
        hdr='\n'.join(l for _,_,l in L[:14])
        n=len(T); mode=None
        if n>=3 and eq(T[0][0]+T[1][0],T[2][0]): col=T[2][1];mode='tot3'
        elif n==1: col=T[0][1];mode='single'
        elif n>=2 and re.search(r'component',hdr,re.I) and not HY.search(hdr): col=T[0][1];mode='gov+cu'
        elif n==2 and HY.search(hdr) and not re.search(r'\btotals?\b',hdr,re.I): col=None;mode='sum2'
        elif n>=2 and eq(T[0][0],T[1][0]): col=T[1][1];mode='equal'
        elif n==2 and re.search(r'20(24|25)\s+20(24|23)',hdr): col=T[0][1];mode='years'
        elif n>=2 and not HY.search(hdr): col=T[0][1];mode='first'
        else: col=None;mode='amb'
        r['mode']=mode
        if mode=='amb': r['warn'].append('snpcols'); best=best or r; continue
        def g(ts):
            if mode=='sum2':
                a=near(ts,T[0][1]);b=near(ts,T[1][1]); return None if a is None and b is None else (a or 0)+(b or 0)
            v=near(ts,col)
            if v is None and mode in('tot3','equal'):
                a=[near(ts,T[k][1]) for k in range(2 if mode=='tot3' else 1)]
                if any(x is not None for x in a): v=sum(x or 0 for x in a)
            return v
        G=lambda x:None if not x else g(x[2])
        r['tnp']=G(tn); r['unp']=G(un); r['urow']=[x[0] for x in un[2]]; r['tl']=G(tl)
        # multi-line unrestricted?
        ta=G(find(L,r'^total\s+assets$')); tado=G(find(L,r'^total\s+assets\s+and\s+deferred')); 
        do=G(find(L,r'^total\s+deferred\s+outflow')); di=G(find(L,r'^total\s+deferred\s+inflow'))
        tldi=G(find(L,r'^total\s+liabilities(,|\s+and)\s+deferred\s+inflows?(?!.*net position)'))
        A=[]
        def sect(start,end):
            s=0;on=False;any_=False
            for lab,t,raw in L:
                if re.match(start,lab,re.I): on=True; 
                elif re.match(end,lab,re.I) and on: break
                if on and t and not re.match('total',lab,re.I):
                    v=g(t); s+=v or 0; any_|=v is not None
            return s if any_ else None
        do_t,di_t=do,di
        if do is None: do=sect(r'deferred outflows?\b',r'^(total|liabilit|current liab)')
        if di is None: di=sect(r'deferred inflows?\b',r'^(total|net position|net assets)')
        ok=False
        if r['tl'] is not None and r['tnp'] is not None:
            for a in ([ta+(d or 0) for d in (do,0)] if ta is not None else [])+([tado] if tado is not None else []):
                for b in [r['tl']+(d or 0) for d in (di,0)]+([tldi] if tldi is not None else []):
                    if eq(a-b,r['tnp']): ok=True
                    if abs(a-b-r['tnp'])<=.01*abs(a): r['near']=True
        r['full']=ok
        if not ok and r['tnp'] is not None and r['unp'] is not None:
            # net position components add to the total (contiguous rows ending at the total)
            run_=0
            for lab,t,raw in reversed(L[max(0,tn[0]-14):tn[0]]):
                if re.match(r'^total',lab,re.I) and t: break
                v=g(t) if t else None
                if v: run_+=v
                if v and eq(run_,r['tnp'],4): ok=True; break
        r['bal']=ok
        # net position components
        # liabilities detail
        il=None
        for k,(lab,t,raw) in enumerate(L):
            if re.match(r'^(liabilities|current liabilities|liabilities and)\b',lab,re.I): il=k;break
        if il is not None and tl:
            items=[]
            for lab,t,raw in L[il:tl[0]]:
                if t and (not re.match(r'^total|^subtotal',lab,re.I) or re.match(r'^total (net )?(opeb|other post|pension|health|post)',lab,re.I)) and not re.match(r'deferred (out|in)flow',lab,re.I):
                    v=g(t)
                    if v: items.append((lab,v))
            # drop embedded subtotals
            k=len(items)-1
            while k>1 and not eq(sum(v for _,v in items),r['tl'],5):
                run_=0
                for j in range(k-1,-1,-1):
                    run_+=items[j][1]
                    if k-j>=2 and eq(run_,items[k][1],3) and not re.search('within|one year|more than',items[k][0],re.I): items.pop(k); break
                k-=1
            r['items']=items; r['gap']=(r['tl'] or 0)-sum(v for _,v in items)
            r['sumok']=eq(sum(v for _,v in items),r['tl'],5) or (r['tl'] and abs(r['gap'])<=.01*abs(r['tl']))
        r['scale']=f
        sc=(ok*4+bool(r.get('sumok'))*2+(r['tl'] is not None))
        r['q']=sc
        if best is None or sc>best.get('q',-1): best=r
        if sc>=4: break
    return best
ST=re.compile(r'overpay|unclaimed|abandon|construction|collections|unspent|unexpended|prepaid|legal|settle|to be paid from|payable from|restricted assets|contingen|decommission|reclamation|environmental|risk management|pass.?through|heart and hyper|derivative|swap|securities lending|other gov|undistrib|repaid|monies|disallow|over.?recover|account|vouchers|accrued|unearned|retent|^(other )?payables?$|deposit|due to|due (?:with)?in more than one year.*xx|intergov|retain|contracts? payable|interest|salar|wage|payroll|matured|claims|advance|overdraft|escrow|landfill|closure|judg|refund|other (current )?liab|custod|held (for|in)|deferred rev|cash|pollution|withh|taxes payable|tax.? payable|unredeem|trust|payable.{0,12}(restricted|current) assets|internal bal|insurance|self|sales tax|arbitrage|remediation|asset retire',re.I)
LTK=re.compile(r'\bbans?\b|borrowing|placement|right.?(of|to).?use|technology arr|commercial paper|benefit|in more tha|imrf|comp time|personal time|^due\W+with|pens ion|absens|subscr|availability|bond|note|loan|lease|sbita|subscription|compensat|absence|vacation|sick|pension|opeb|post.?employ|long.?term|debt|warrant|certificate|noncurrent|non-current|within one|more than one|beyond|after one|one year|obligation|financ|premium|mortgage|contract|capital|retire|leave|revolving|installment|severance|termination|portion|net other|health',re.I)
def ltl(r,st=''):
    if not r or not r.get('items'): return None,None
    s=0;unk=[]
    tl_=abs(r.get('tl') or 0)
    ow=any(re.search('within one year|due in one year|current portion',l,re.I) for l,_ in r['items']) and not any(re.search('more than one|noncurrent|non-current|due after',l,re.I) for l,_ in r['items'])
    for lab,v in r['items']:
        if ow and re.match(r'^other liabilities$',lab.strip(),re.I) and v>.25*tl_: s+=v; continue
        lab=re.sub(r'\(?\bnotes?\s*#?\s*[\dIVX]+[\w.,&\s-]*\)?','',lab,flags=re.I) if re.search(r'\bnotes?\s*#?\s*(\d|[IVX]+\b)',lab,re.I) else lab
        a=ST.search(lab) or (st!='AL' and re.search(r'warrants?\b',lab,re.I)) or re.search(r"worker'?s?'?\W*\s*comp",lab,re.I) or re.match(r'^(other )?payables?\b',lab,re.I);b=LTK.search(lab)
        if re.search('line of credit',lab,re.I): s+=v; continue
        if re.search(r"worker'?s?'?\W*\s*comp|early retirement incentive claims",lab,re.I) or (st!='AL' and re.search(r'^\W*(vouchers? and )?warrants? (and vouchers? )?payable',lab,re.I)): continue
        if re.search(r'\bbonds?\b|long.?term|more\s+th[ae]n|beyond|after one|non.?current|due with?in|within one',lab,re.I) and not re.search(r'landfill|closure|deposit|unearned|judg|interest|accounts pay|advance|grantor|remediat|pollution|retainage|premium due',lab,re.I) and not (re.search('claim',lab,re.I) and not re.search('bond|debt|long.?term liab',lab,re.I)): s+=v; continue
        if re.search(r'compensated|absence|vacation|sick|leave|pension|opeb|post.?employ|bond|note|loan|lease|sbita|subscription',lab,re.I) and not re.search(r'interest|deposit|claim|account',lab,re.I): s+=v
        elif a: pass
        elif b: s+=v
        elif re.match(r'^other amounts',lab,re.I): s+=v
        elif 0: pass
        else: unk.append((lab,v))
    if sum(abs(v) for _,v in unk)<=.015*tl_: unk=[]
    return s,unk
def face(pages,i,s):
    tnp=s['tnp']; best=None
    for w in (1,2,3):
        if i+w>len(pages) : break
        if w>1 and re.search(r'balance sheet|reconcil|governmental funds',head(pages[i+w-1],6),re.I): break
        L=prep('\n'.join(pages[i:i+w]))
        tp=None
        for rx in (r'^(grand\s+)?totals?\s*[-,–—]*\s*(all\s+|the\s+)?(primary\s+gov|government\s*(-?wide)?[\s.]*$|government-?wide|(city|county|town|village|borough|parish|township)\b(?!.*(rev|exp|net)))',r'^totals?[\W]*$'):
            tp=tp or find(L,rx)
        ga=find(L,r'^total\s+governmental(\s+activities)?\W*$')
        if tp and ga and tp[0]<ga[0]: tp=None
        if not tp and ga:
            bt=find(L,r'^total\s+business.?type(\s+activities)?\W*$')
            if bt and abs(bt[2][0][0])>0: continue
            tp=ga
        if not tp: continue
        t=[x[0] for x in tp[2]]; ex=abs(t[0])
        allv=set(round(x[0]) for _,x,_ in L for x in x)
        E=[(k,x[1]) for k,(lab,ts,raw) in enumerate(L) for x in ts if eq(x[0],tnp)]
        for k,pos in reversed(E):
            col=[(j,x[0]) for j in range(tp[0],k) for x in L[j][1] if (abs(x[1]-pos)<=9 or s['mode']=='single') and not x[2]]
            col=col[-40:]
            for jb,b in reversed(col):
                for jc,c in reversed(col):
                    if jc<jb and eq(b+c,tnp) and abs(b)>0 and c!=0:
                        prog=False
                        for a in range(1,min(5,len(t))):
                            n=sum(t[1:1+a])-ex
                            if any(round(n)+q in allv for q in (-1,0,1,2)): prog=n
                        tie=prog is not False and any(abs(prog+g-c)<=3 for g in allv if g)
                        r=dict(page=i+1,w=w,exp=ex,chg=c,rev=ex+c,roll=True,endok=True,crow=[x[0] for x in L[jc][1]],biz=bool(re.search('business.?type',' '.join(l for _,_,l in L),re.I)),sp=[x[0] for lab,xs,_ in L if re.search(r'special item|extraordinary',lab,re.I) for x in xs if x[0]],erow=[x[0] for lab,xs,_ in L if re.match('total',lab,re.I) for x in xs[:1]],progok=prog is not False,tie=tie,lab='face')
                        if prog is not False: return r
                        best=best or r
    return best
def soa(pages,s,start):
    c=[]
    for i in range(max(0,start-1),min(len(pages),start+7)):
        p=pages[i]
        if re.search(r'statements?\s+of\s+(changes\s+in\s+net|activit)',head(p,10),re.I) and not BAD.search(head(p,6)) and not isnarr(p): c.append(i)
    if not c: return None
    i=c[0]; res=None
    for w in (1,2,3):
        L=prep('\n'.join(pages[i:i+w]))
        ch=find(L,r'^(total\s+|net\s+)?(changes?|increase|decrease|\(decrease)[^:]*(net\s+(position|assets))|^change in net',r'beginning|fund net|restate|total net position|^total general|before')
        en=find(L,r'^(total\s+)?net\s+(position|assets).*(end|june|sept|dec|april|march|at )',r'begin|restat|as previously|start',True)
        be=find(L,r'^(total\s+)?net\s+(position|assets).*(begin|restat|start)',None,True)
        tp=find(L,r'^(grand\s+)?totals?\s*[-,–—]*\s*(all\s+|the\s+)?(primary\s+gov|government\s*(-?wide)?$|government-?wide|(city|county|town|village|borough|parish|township)\b(?!.*(rev|exp|net)))') or find(L,r'^totals?\W*$')
        ga=find(L,r'^total\s+governmental(\s+activities)?\W*$'); bt=find(L,r'^total\s+business.?type(\s+activities)?\W*$') 
        if tp and ga and tp[0]<ga[0]: tp=None
        if tp and ga and eq(abs(tp[2][0][0]),abs(ga[2][0][0])) and bt and abs(bt[2][0][0])>0: tp=None
        if not tp and ga:
            if bt and abs(bt[2][0][0])>0:
                P={}
                for x in ga[2]+bt[2]:
                    k=next((q for q in P if abs(q-x[1])<=5),x[1]); P[k]=P.get(k,0)+x[0]
                tp=(ga[0],'sum',[(P[k],k,False) for k in sorted(P)])
            elif s['mode'] in('single','first','gov+cu','years','equal') or not re.search('business',' '.join(l for l,_,_ in L[:60]),re.I): tp=ga
        if not tp: tp=find(L,r'^total\s+(functions|expenses|program|activities)')
        if ch and tp: break
    if not (ch and tp): return dict(page=i+1,w=w)
    r=dict(page=i+1,w=w); tnp=s['tnp']
    def cols(x): return [t[0] for t in x[2]]
    E,C_=cols(en) if en else [],cols(ch); B=cols(be) if be else []
    chg=None
    if tnp is not None and E:
        k=[j for j,v in enumerate(E) if eq(v,tnp)]
        if k:
            pos=en[2][k[-1] if s['mode'] in('tot3','equal') and k[-1]<=2 else k[0]][1]; chg=near(ch[2],pos,9); b=near(be[2],pos,9) if be else None
            if chg is None and s['mode'] in('single','first') and C_: chg=C_[0]
            r['endok']=True; r['roll']=(b is not None and chg is not None and eq(b+chg,tnp))
        elif s['mode']=='sum2' and len(E)>=2 and eq(E[0]+E[1],tnp): chg=C_[0]+C_[1] if len(C_)>1 else None; r['endok']=True; r['roll']=len(B)>1 and chg is not None and eq(B[0]+B[1]+chg,tnp)
    elif C_: chg=C_[2] if len(C_)>=3 and eq(C_[0]+C_[1],C_[2]) else (C_[0] if len(C_)==1 else None)
    r['chg']=chg; r['crow']=C_; r['biz']=bool(re.search('business.?type',' '.join(l for _,_,l in L),re.I)); r['sp']=[x[0] for lab,xs,_ in L if re.search(r'special item|extraordinary|contributions? to (permanent|endow)|gain|loss|transfer of',lab,re.I) for x in xs if x[0]]
    r['erow']=[x[0] for lab,xs,_ in L if re.match('total',lab,re.I) for x in xs[:1]]
    t=[v for v in cols(tp)]
    if t:
        ex=abs(t[0]); r['exp']=ex
        # program check: exp - sum(rev cols) = net
        ok=False
        for a in range(1,min(6,len(t))):
            rv=sum(t[1:1+a])
            for v in t[1+a:]:
                if eq(rv-ex,v): ok=True
        r['progok']=ok; r['lab']=tp[1]
        if chg is not None:
            r['rev']=ex+chg
            gr=[x for lab,x,_ in L if x and re.match(r'^(total\s+)?general\s+revenues|^total\s+(gen|rev|taxes)|^total general',lab,re.I)]
            nets=t[1:]
            r['tie']=any(eq(n+g[0],chg) for n in nets if n for x in gr for g in x if g[0])
    return r
def gfcol(L):
    return None
def bs(pages,start):
    for i in range(max(0,start),min(len(pages),start+12)):
        p=pages[i]; h=head(p,10)
        if re.search(r'balance\s+sheet',h,re.I) and not re.search(r'proprietary|reconcil|combining',head(p,5),re.I) and not isnarr(p):
            for w in (1,2,3):
                if w>1 and re.search('reconciliation',head(pages[i+w-1],5),re.I) : break
                L=prep('\n'.join(pages[i:i+w]))
                tf=find(L,r'^total\s+fund\s+(balance|equit)',r'liabilit')
                if tf: break
            if not tf: continue
            r=dict(page=i+1,w=w); T=tf[2]; pos=T[0][1]; r['fb']=T[0][0]
            r['arow']=[x[0] for lab,x,_ in L[:tf[0]] if re.search('assigned',lab,re.I) for x in x]; r['gen']=bool(re.search('general',head(p,14),re.I))
            S=dict(nonsp=0,restr=0,comm=0,asg=0,una=0);cur=None;un_seen=False
            j=[k for k,(lab,t,raw) in enumerate(L[:tf[0]+1]) if re.match(r'^fund\s+(balance|equit)',lab,re.I)]
            a=j[-1] if j else max(0,tf[0]-25)
            for lab,t,raw in L[a:tf[0]]:
                l=re.sub(r'^(fund balances?(?:\s*\(deficits?\))?\s*[:,\-–]?\s*)','',lab,flags=re.I).lower()
                l=re.sub(r'^(un)?restricted\s*[,:/-]\s*(?=(un)?assigned|committed)','',l)
                if re.match(r'^\W*(un.?assigned|unreserved|undesignated|unrestricted)',l): cur='una'
                elif re.match(r'^\W*assigned',l): cur='asg'
                elif re.match(r'^\W*commit',l): cur='comm'
                elif re.match(r'^\W*restricted|reserved',l): cur='restr'
                elif re.match(r'^\W*non.?spendable',l): cur='nonsp'
                elif re.match('^total',l): continue
                v=near(t,pos,8)
                if v and cur: S[cur]+=v
            r.update(S); r['ok']=eq(sum(S.values()),r['fb'],1.5) and r['gen'] and (abs(r['fb'])>=1000 or r['fb']==0) and not re.search(r'\d\.\d{3}\b.*\d\.\d{3}\b',tf[1]+L[tf[0]][2])
            return r
    return None
def sre(pages,start,fb):
    for i in range(start,min(len(pages),start+9)):
        p=pages[i]; h=head(p,10)
        if re.search(r'revenues?,?\s*(received,?\s*)?(and\s+)?ex\s?pen(ditures|ses)',h,re.I) and re.search('fund',h,re.I) and not re.search('net position',h,re.I) and not re.search(r'proprietary|reconcil|combining|budget',head(p,7),re.I) and not isnarr(p):
            for w in (1,2,3):
                L=prep('\n'.join(pages[i:i+w]))
                te=find(L,r'^total\s+(ex\s?penditures|expenses)(?!.*other)')
                en=find(L,r'^fund\s+balances?.*(end|june|sept|dec|april|march|at )',r'begin|restat|start',True)
                if te and (en or any(t and eq(t[0][0],fb) for _,t,_ in L[te[0]+1:])): break
            if not te: continue
            r=dict(page=i+1,w=w); r['gfx']=te[2][0][0]; r['xrow']=[x[0] for x in te[2]]
            tr=find(L,r'^total\s+revenues?(?!.*other)'); xs=find(L,r'^(excess|revenues?\s+(over|in excess)|\(?deficiency|net change|over)')
            r['fbok']=any(t and eq(t[0][0],fb) for _,t,_ in L[te[0]+1:])
            r['xok']=False
            if tr:
                d=tr[2][0][0]-r['gfx']
                r['xok']=any(t and eq(t[0][0],d) for _,t,_ in L[te[0]+1:te[0]+7])
            return r
    return None
def run(path):
    st=path.split('/')[-1][:2]
    txt=open(path,encoding='utf-8',errors='ignore').read(); pages=txt.split('\f')
    o={'n':len(pages),'chars':len(txt)}
    s=snp(pages); o['snp']=s
    if not s or 'tnp' not in s: return o
    l,u=ltl(s,st); o['ltl']=l;o['unk']=u
    a=soa(pages,s,s['page'])
    if not (a and a.get('rev') is not None and a.get('progok') and (a.get('roll') or a.get('tie'))):
        for i in range(max(0,s['page']-1),min(len(pages),s['page']+6)):
            if re.search(r'statements?\s+of\s+(changes\s+in\s+net|activit)',head(pages[i],10),re.I) and not BAD.search(head(pages[i],6)):
                f_=face(pages,i,s)
                if f_ and (f_['progok'] or not a or a.get('rev') is None): a=f_
                if f_: break
    o['soa']=a
    b=bs(pages,s['page']); o['bs']=b
    if b: o['sre']=sre(pages,b['page']-1,b['fb'])
    f=s.get('scale',1.)
    o['v']=dict(unp=s['unp'],exp=(a or {}).get('exp'),rev=(a or {}).get('rev'),ltl=l,gfx=(o.get('sre') or {}).get('gfx'),asg=(b or {}).get('asg'),una=(b or {}).get('una'),com=(b or {}).get('comm'))
    o['v']={k:(v*f if v is not None else None) for k,v in o['v'].items()}
    e=(a or {});x=o.get('sre') or {}
    o['chk']=dict(unp=bool(s.get('bal')),exp=bool(e.get('progok') and (e.get('tie') or e.get('roll'))),rev=bool(e.get('progok') and (e.get('roll') or e.get('tie'))),ltl=bool(s.get('sumok') and not u and (s.get('full') or s.get('near'))),gfx=bool(x.get('xok') and x.get('fbok')),asg=bool(b and b['ok']),una=bool(b and b['ok']),com=bool(b and b['ok']))
    return o
if __name__=='__main__': print(json.dumps(run(sys.argv[1]),indent=1,default=str)[:6000])
