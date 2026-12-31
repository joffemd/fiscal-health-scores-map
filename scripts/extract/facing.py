"""Statement of activities printed over two facing pages: labels, expenses and program revenues on the left, net figures without labels on the
right. Returns expenses and revenues of the total primary government only if the two pages tie: expenses less program revenues equal a net
figure on the right, governmental plus business-type columns equal the total, and opening plus change equals closing net position."""
import re
from third import vals,lab,scale
def rows(p): return [(l,[v[0] for v in vals(l)] if re.search('[A-Za-z]',l) else [-int(re.sub(r'\D','',m)) if '(' in m else int(re.sub(r'\D','',m) or 0) for m in re.findall(r'\(?\$?\s?\d[\d,]*\)?|(?<=\s)[-–—](?=\s|$)',l)]) for l in p.split('\n') if l.strip()]
def closing(R,one):
    """(change, closing net position) of the total column"""
    k=0 if one else 2; n=1 if one else 3
    for e in range(len(R)-1,1,-1):
        for b in range(e-1,max(0,e-4),-1):
            for c in range(b-1,max(-1,b-6),-1):
                E,B,C=R[e],R[b],R[c]
                if min(len(E),len(B),len(C))<n or not E[k] or not C[k] or abs(E[k])<10000: continue
                if all(abs(B[q]+C[q]-E[q])<=2 for q in range(n)) and (one or abs(E[0]+E[1]-E[2])<=2 and abs(C[0]+C[1]-C[2])<=2): return C[k],E[k]
    return None
def run(pg):
    for j in range(len(pg)-1):
        h=' '.join([l.strip() for l in pg[j].split('\n') if l.strip()][:9]); h2=' '.join([l.strip() for l in pg[j+1].split('\n') if l.strip()][:9])
        if not re.search(r'statements? of activities',h+' '+h2,re.I) or re.search(r'discussion|condensed|budget|contents|reconcil|component units? *statement',h+' '+h2,re.I): continue
        T=G=Z=None
        for l,v in rows(pg[j]):
            if len(v)<2 or v[0]<=0: continue
            if re.search(r'total primary government|total government\b',l,re.I): T=T or v
            elif re.search(r'total governmental',l,re.I): G=G or v
            elif re.search(r'total business',l,re.I): Z=Z or v
        if not T and G and Z and len(G)==len(Z): T=[a+b for a,b in zip(G,Z)]
        one=not T or (G is not None and Z is None and T[0]==G[0]); L=T or G
        if not L: continue
        R=[v for l,v in rows(pg[j+1]) if v]
        if one and any(len(v)>=3 and v[1] and abs(v[0]+v[1]-v[2])<=2 for v in R): continue   # a business-type column that the left page does not total
        for o in ((True,False) if one else (False,)):
            c=closing(R,o)
            if not c: continue
            nets={v[0] for v in R} if o else {v[2] for v in R if len(v)>=3 and abs(v[0]+v[1]-v[2])<=2}
            if any(abs(sum(L[1:k])-L[0]-n)<=2 for k in (2,3,4,5) for n in nets if n): sc=max(scale(pg[j]),scale(pg[j+1])); return dict(exp=L[0]*sc,rev=(L[0]+c[0])*sc,page=j+2)
    return None
