"""second, simpler reader: each value is kept only if its statement adds up"""
import re,os,sys,json,collections as C
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import liabilities
from fy import Y
NUM=re.compile(r'\(?\s?\$?\s?\(?-?\d{1,3}(?:\s?,\s?\d{3})+(?:\.\d\d)?\)?|\(?-?\d+(?:\.\d\d)?\)?|(?<=\s)[-–—]+(?=\s|$)')
def split(l):
    """label, [(value,end)]"""
    m=re.search(r'\s{2,}\(?\$?\s*\(?[-–—\d]|\s\$\s*\(?[-\d]|\s\(?\d{1,3},\d{3}',l)
    if not m: return l,[]
    lab,rest=l[:m.start()],l[m.start():]; out=[]
    for x in NUM.finditer(rest):
        s=x.group(0); d=re.sub(r'[^\d.]','',s)
        if not d: v=0.
        else:
            try: v=float(d)
            except: continue
            if '(' in s or re.search(r'-\s*\$?\s*\d',s): v=-v
        out.append((v,m.start()+x.end()))
    return lab,out
def toks_(l):
    a,b=split('x   '+l); return b
def k(s): return re.sub(r'[^a-z]','',s.lower())
def near(row,e,w=9):
    c=[(abs(x[1]-e),x[0]) for x in row]; 
    return min(c)[1] if c and min(c)[0]<=w else 0.
def head(p,n=14): return k(' '.join([l for l in p.split('\n') if l.strip()][:n]))
def cols(row):
    v=[x[0] for x in row]
    if len(v)==1: return 0
    if len(v)>=3 and abs(v[0]+v[1]-v[2])<=2 and v[2]: return 2
    return None
def run(f):
    pg=open(f,encoding='utf-8',errors='ignore').read().split('\f'); o={}
    # net position
    for i,p in enumerate(pg):
        h=head(p)
        if not re.search('statementofnet(position|assets)|netposition',h) or re.search('proprietary|fiduciary|enterprise|internalservice|reconcil|condensed|managementsdisc',h): continue
        G=[split(l) for l in (p+'\n'+(pg[i+1] if i+1<len(pg) else '')).split('\n')]
        u=t=None
        for lab,r in G:
            q=k(lab)
            if not r: continue
            if re.match('unrestricted|undesignated|unassigned',q) and u is None: u=r
            if re.match('totalnet(position|assets)',q) and t is None and u: t=r; break
        if not u or not t: continue
        c=cols(t)
        if c is None:
            z=k(p[:2500])
            if len(t)==2 and ('component' in z) and not re.search('business|enterprise',z): c=0
            else: continue
        if not re.search('governmental|primary|government',k(p[:2500])): continue
        o['unp']=near(u,t[c][1]); o['tnp']=t[c][0]; o['snp']=i+1; 
        if c==2 and len(u)>=3 and abs(u[0][0]+u[1][0]-u[2][0])>2: o.pop('unp'); continue
        break
    # activities
    for i,p in enumerate(pg):
        h=head(p)
        if not re.search('statementofactivit',h) or re.search('reconcil|condensed|managementsdisc|analysisof',h) : continue
        G=[split(l) for l in (p+'\n'+(pg[i+1] if i+1<len(pg) else '')).split('\n')]; g=b=T=ch=be=en=None; rs=[]; post=[]
        for lab,r in G:
            q=k(lab)
            if not r: continue
            if re.match('totalgovernmental',q) and not g: g=r
            elif re.match('totalbusiness',q) and not b: b=r
            elif re.match('total(primary|government$|functions|expenses|city|village|town|township|county|$)',q) and not T: T=r
            elif re.match('(total)?(net)?(change|increase|decrease)s?.*net(position|assets)|^changeinnet|^changesinnet',q) and not ch: ch=r; post=[]
            elif ch and o.get('tnp') is not None and not en and any(abs(x[0]-o['tnp'])<=2 for x in r): en=r
            elif ch and not en and len(post)<7 and not re.match('netposition.*(end|june30|dec|march31|sept)|^endof|^ending|^netposition$|^totalnetposition',q): post.append(r); rs.append(r); be=be or r
            elif re.match('netpositi?on.*(begin|restated|january|july1|april1|october1|march1|start|asprev)|^beginning(of|net)|^netpositionas',q): be=be or r; rs.append(r)
            elif re.match('(prior|restatement|cumulative|changeinacc|adjust|errorcorr)',q): rs.append(r)
            elif re.match('netpositi?on.*(end|june30|dec|march31|sept)|^endof|^ending|^netposition$|^totalnetposition',q) and not en: en=r
        if (not ch or not en or not be) and o.get('tnp') and T and i+1<len(pg):
            for q in (i+1,i):
                H=[split('   '+l) for l in pg[q].split('\n')]; H=[toks_(l) for l in pg[q].split('\n')]
                for n,r in enumerate(H):
                    z=[x for x in r if abs(x[0]-o['tnp'])<=2]
                    if not z: continue
                    col=[near(w,z[0][1],5) for w in H[max(0,n-14):n] if w]; col=[x for x in col if x][-5:]; E0=z[0][0]; C_=None
                    if len(col)>=2 and abs(col[-1]+col[-2]-E0)<=2: C_=col[-2]
                    elif len(col)>=4 and abs(col[-1]+col[-4]-E0)<=2 and abs(col[-3]+col[-2]-col[-1])<=2: C_=col[-4]
                    elif len(col)>=3 and abs(col[-1]+col[-2]+col[-3]-E0)<=2: C_=col[-3]
                    ex=abs(T[0][0]); 
                    if g and b and abs(abs(g[0][0])+abs(b[0][0])-ex)>2: C_=None
                    if g and not b and abs(g[0][0])>ex: C_=None
                    if C_ and abs(C_)<ex*3: o['exp']=ex; o['rev']=ex+C_; o['soa']=i+1; o['tied']=True; o['facing']=1
                    break
                if 'exp' in o: break
            if 'exp' in o: break
        if not ch or not en or not be: continue
        for c in ([2] if cols(ch)==2 else [0]):
            if c>=len(ch) or c>=len(en): continue
            E=en[c]; e=E[1]; 
            if o.get('tnp') is not None and abs(E[0]-o['tnp'])>2: 
                z=[x for x in en if abs(x[0]-o['tnp'])<=2]
                if not z: continue
                e=z[0][1]; E=z[0]
            C_=near(ch,e,6); cand=[near(r,e,6) for r in rs]
            ok=any(abs(x+C_-E[0])<=2 for x in cand) or (len(cand)>=2 and any(abs(cand[a]+cand[d]+C_-E[0])<=2 for a in range(len(cand)) for d in range(a)))
            if not ok or not C_: continue
            ex=None
            if g and b: 
                ex=abs(g[0][0])+abs(b[0][0])
                if T and abs(abs(T[0][0])-ex)>2: ex=None
            elif T: ex=abs(T[0][0]); 
            elif g and c==0: ex=abs(g[0][0])
            if g and not b and T and c==2 and abs(T[0][0])<=abs(g[0][0]): ex=None
            if not ex: continue
            if g and not b and T and c==0 and abs(abs(T[0][0])-abs(g[0][0]))>2: continue
            o['exp']=ex; o['rev']=ex+C_; o['soa']=i+1; o['tied']=o.get('tnp') is not None
        if 'exp' in o: break
    # balance sheet
    tf=None
    for i,p in enumerate(pg):
        h=head(p,16)
        z=k(p); full='totalassets' in z and 'totalliabilities' in z
        if not re.search('balancesheet|assetsliabilitiesand',h) or re.search('proprietary|nonmajorgovernmentalfundscomb|combiningbalancesheetnonmajor|fiduciary|managementsdisc|componentunit',h) or (not full and re.search('reconcil|combining',h)) or ('combining' in h and not re.search('general',h)): continue
        G=[split(l) for l in (p+'\n'+(pg[i+1] if i+1<len(pg) else '')).split('\n')]
        if not re.search('general',k(p[:3000])): continue
        j=[n for n,(lab,r) in enumerate(G) if r and re.match('totalfundbalances?|totalfundequity',k(lab))]
        if not j: continue
        t=G[j[0]][1]; e=t[0][1]; st=[n for n,(lab,r) in enumerate(G[:j[0]]) if re.match('fundbalance|total(liabilities|deferredinflows)|nonspendable',k(lab))]
        if not st: continue
        s0=[n for n in range(j[0]) if re.match('fundbalance|fundequity|nonspendable',k(G[n][0]))]; s0=s0[0] if s0 else st[-1]+1
        while s0 and False: pass
        cat=None; S=dict(asg=0.,una=0.,com=0.); tot=0.
        for lab,r in G[s0:j[0]]:
            q=k(lab); m=re.match('(?:fundbalances?)?(nonspend|restrict|commit|assign|unassign|unreserved|undesignated)',q)
            if m: cat=m.group(1)
            if not r or re.match('total',q): continue
            v=near(r,e,7) if len(r)>1 or abs(r[0][1]-e)<=7 else 0.
            if cat is None: v=0 if not v else 9e99
            tot+=v
            if cat=='assign': S['asg']+=v
            if cat=='commit': S['com']+=v
            if cat in('unassign','unreserved','undesignated'): S['una']+=v
        if abs(tot-t[0][0])<=2: o['asg'],o['una'],o['com'],tf=S['asg'],S['una'],S['com'],t[0][0]; o['bs']=i+1; break
    # governmental fund expenditures
    if 1:
      for i,p in enumerate(pg):
        h=head(p,18)
        if not re.search('statementofreven|reven[ue]+sexpen|expend?itures',h) or re.search('proprietary|nonmajorgovernmentalfundscomb|managementsdisc|schedule|componentunit',h) or not re.search('general',k(p[:3500])): continue
        bud='budget' in h or 'reconcil' in h or 'combining' in h
        G=[split(l) for l in (p+'\n'+(pg[i+1] if i+1<len(pg) else '')).split('\n')]; x=None; ok=False; R=X=None; Tt=[]
        for lab,r in G:
            q=k(lab)
            if not r: continue
            if re.match('totalexpenditures|totalcurrentexpenditures$',q) and x is None: x=abs(r[0][0])
            if re.match('totalrevenues?|total$|totaloperatingrevenue',q) and R is None: R=r[0][0]
            if re.match('(excess|revenuesover|deficiency|over)',q) and X is None: X=r[0][0]
            if re.match('fundbalances?.*|.*endofyear|ending|.*end(of)?|.*'+Y,q) and tf is not None and abs(r[0][0]-tf)<=2: ok=True
            if q.startswith('total') and R is not None and r[0][0]!=R: Tt.append(abs(r[0][0]))
        if not x and ok and R and X is not None:
            z=[y for y in Tt if abs(R-y-X)<=2 and y>0]; x=z[0] if z else None
        if x and not ok and not bud and R and X and abs(abs(R-x)-abs(X))<=2 and 'governmentalfund' in h: ok=True
        if bud and (not ok or re.search('budget',h) and 'original' in k(p[:3500])): continue
        if x and ok and (R is None or X is None or abs(abs(R-x)-abs(X))<=2): o['gfx']=x; o['sre']=i+1; break
    if o.get('unp') is not None:
        try:
            z=liabilities.run(f,o['unp'])
            if z and z['tie'] and z['align']: o['ltl']=liabilities.total(z)
            if z: o['T']=z['T']; o['cls']=z['cls']
        except Exception as e: pass
    return o
def one(f):
    try: return dict(f=f[:-4],o=run('lt/'+f))
    except Exception as e: return dict(f=f[:-4],o={},e=repr(e))
if __name__=='__main__':
    print(json.dumps(run(sys.argv[1]),default=str))
