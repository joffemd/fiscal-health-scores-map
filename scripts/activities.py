"""Do the published expenses and revenues agree with the statement of activities?

  python scripts/activities.py TEXT_FOLDER [TEXT_FOLDER ...]

Reads the total rows of each standard-method government's statement of activities by itself. A reading counts only if the statement
proves it: expenses less program revenues give the net expense, and net expense plus general revenues gives the change in net
position. It prints a government when the published figures differ, with the page. Some differences are not errors: published revenues
include special and extraordinary items when the report shows them outside general revenues, and this reading leaves them out.
TEXT_FOLDER holds one .txt.gz per report. It changes nothing."""
import re,gzip,os,json,sys
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'extract'))
from fy import STORE,per
from concurrent.futures import ProcessPoolExecutor
CS=[]   # text folders, from the command line
def fix(l):
    l=re.sub(r'[‘’`\'](?=\d)','',l); l=re.sub(r'(?<=\d)\s?[,.]\s?(?=\d{3}(?!\d))',',',l); l=re.sub(r'(?<=\d,\d)\s(?=\d\d(?!\d))','',l); l=re.sub(r'(?<![\d,])(\d{1,3}) (?=\d{3},\d{3}(?!\d))',r'\1,',l); return l
def nums(l):
    out=[]
    for m in re.finditer(r'(\(\s?\$?\s?|-\s?\$?\s?)?(?<![\d,])(\d{1,3}(?:,\d{3})+|\d{1,3}(?!\d))(?![\d,]*%)(\s?\))?',fix(l)):
        v=int(m.group(2).replace(',','')); out.append(-v if (m.group(1) or '').strip()[:1] in('(','-') and m.group(1) or m.group(3) else v)
    return out
def etie(n):
    """(expenses, net) if the row proves itself"""
    if len(n)<2 or not n[0]: return None
    E=abs(n[0])
    if E<1000 or n[0]<0 and all(abs(abs(x)-E)<=2 or abs(x)<100 for x in n): return None
    if n[0]<0 and len(n)>=3 and abs(n[0]+n[1]-n[2])<=2: return None   # net figures of the two columns and their total
    best=None
    for k in range(1,min(6,len(n))):      # k = first net figure
        s=sum(abs(x) for x in n[1:k])
        for x in n[k:][::-1]:
            if abs(x)>=100 and abs(abs(E-s)-abs(x))<=2: 
                # the total column is the last of the net figures that ties
                return E,s-E
    if n[0]>0 and n[-1]<0 and abs(-n[-1]-E)<=2: return E,-E
    return None
def lab(l): return re.sub(r'[^a-z ]','',re.sub(r'\d.*','',l.lower())).strip()
def one(f):
    R=[]
    for c in CS:
        q=os.path.join(c,f[:-4]+'.txt.gz')
        if not os.path.exists(q): continue
        P=gzip.open(q,'rt',encoding='utf8',errors='ignore').read().split('\f')
        for i,p in enumerate(P[:80]):
            h=re.sub(r'\s+',' ',p[:2500]).lower()
            if not re.search(r'statement of activit',h) or 'budget' in h[:300] or re.search('condensed|discussion',h[:600]): continue
            L=p.split('\n')
            if not re.search('general revenue|change in net|changes? in net',p,re.I) or not re.search('(end|begin)',p,re.I): 
                L=L+(P[i+1].split('\n') if i+1<len(P) else [])
            t={}; cu=False
            for j,l in enumerate(L):
                a=lab(l); n=nums(l)
                if len(n)<1: 
                    continue
                if re.match(r'total component',a): cu=True; continue
                key='P' if re.match(r'total(s)? (primary|government$|governments$|functions|expenses$)|^totals?$',a) else 'G' if re.match(r'total governmental',a) else 'B' if re.match(r'total business',a) else None
                if key:
                    e=etie(n)
                    if e and key not in t: t[key]=e
                    elif key not in t: t[key+'x']=n
                    continue
                if re.match(r'total general rev',a): t.setdefault('gen',n)
                elif re.match(r'(total )?(changes?|increase|decrease)( decrease| increase| or)* in net',a): t.setdefault('chg',n)
                elif re.match(r'net (position|assets)[a-z ]*(begin|january|july|october|as previously)|(beginning )net pos|net position$',a) and 'chg' in t: t.setdefault('beg',n) if 'begin' in a or 'beg' not in t else t.setdefault('end',n)
                elif re.search(r'restate|prior period|adjust|change in accounting|correction',a) and 'chg' in t and 'as restated' not in a: t.setdefault('adj',n)
                if re.match(r'net (position|assets)[a-z ]*(end|december|june|september)',a): t['end']=n
                if re.search(r'as restated',a): t['beg']=n; t.pop('adj',None)
            biz='B' in t or 'Bx' in t or bool(re.search(r'business.?type',p,re.I) and re.search(r'(?im)^\W*(water|sewer|electric|gas|sanitation|utilit)[^\n]*\d,\d{3}',p))
            if 'P' in t: E,N=t['P']; how='P'
            elif 'G' in t and 'B' in t: E,N=t['G'][0]+t['B'][0],t['G'][1]+t['B'][1]; how='G+B'
            elif 'G' in t and not biz and 'Bx' not in t and 'Px' not in t: E,N=t['G']; how='G'
            else: continue
            if 'P' in t and 'G' in t and 'B' in t and abs(t['G'][0]+t['B'][0]-t['P'][0])>3: continue
            # change: total column
            ch=t.get('chg'); gen=t.get('gen'); got=None
            if ch:
                for x in ([ch[2]] if len(ch)>=3 and abs(ch[0]+ch[1]-ch[2])<=2 else ch[:1] if len(ch)<=2 and not biz else ch):
                    pr=[]
                    if gen and any(abs(N+g-x)<=3 for g in gen): pr.append('gen')
                    b,e,a=t.get('beg'),t.get('end'),t.get('adj') or [0]
                    if b and e and any(abs(q+x+z-y)<=3 for q in b for y in e for z in a+[0]): pr.append('bal')
                    if 'gen' in pr or ('bal' in pr and len(ch)>=3 and abs(ch[0]+ch[1]-ch[2])<=2 and x==ch[2]) or ('bal' in pr and not biz and len(ch)<=2): got=(x,pr); break
            if got: R.append((E,E+got[0],c,i+1,how,got[1]))
    if R:                                   # component units have their own statements further back; thousands
        R=[r for r in R if r[3]<=R[0][3]+2 or r[2]!=R[0][2]]
    return R
def settle(f):
    r=one(f); S=[]
    for a in r:
        if not any(abs(a[0]-b[0])<=2 and abs(a[1]-b[1])<=2 for b in S): S.append(a)
    return S[0] if len(S)==1 else None
def job(a):
    CS[:]=a[1]; return settle(a[0])
def main():
    if len(sys.argv)<2: sys.exit(__doc__)
    ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); J=lambda n: json.load(open(os.path.join(ROOT,n),encoding='utf-8')); F=J(per('report_links.json'))['files']
    E=[e for e in J(STORE) if not e.get('alt') and e['st']+'|'+e['name'] in F]; ok=no=0; bad=[]
    with ProcessPoolExecutor(max(1,(os.cpu_count() or 4)-3)) as p:
        for e,r in zip(E,p.map(job,[(F[e['st']+'|'+e['name']],sys.argv[1:]) for e in E],chunksize=20)):
            if not r or 'gen' not in r[5]: no+=1; continue
            x,y=e['inp']['Gov-wide expenses'],e['inp']['Gov-wide revenues']
            if any(abs(r[0]*m-x)<=max(3,.0005*x) and abs(r[1]*m-y)<=max(3,.0005*x) for m in(1,1000)): ok+=1
            else: bad.append(f"{e['st']} {e['name']} | published {x:,.0f} and {y:,.0f} | statement {r[0]:,} and {r[1]:,}, page {r[3]}")
    print(f'{ok} agree, {no} not proven by the statement text, {len(bad)} to look at'); print('\n'.join(bad))
if __name__=='__main__': main()
