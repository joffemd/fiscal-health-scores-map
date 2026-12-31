"""Did a figure come from the wrong column of its statement?

  python scripts/columns.py TEXT_FOLDER [TEXT_FOLDER ...]

Compares the published figures of every standard-method government with the rows of its own report in which two columns add to a
third: unrestricted net position, change in net position and the long-term lines. It prints a government when the published figure is
one column (governmental activities without business-type activities) or the sum that takes in a component unit, and when the General
Fund balance is stored as zero. A flag is a reason to look at the page, not proof of an error: a component unit may sit beside the
primary government, and a few balances really are zero. TEXT_FOLDER holds one .txt.gz per report. It changes nothing."""
import sys,os,re,json,gzip
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'extract'))
from fy import STORE,per
from concurrent.futures import ProcessPoolExecutor
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def nums(l):
    l=re.sub(r'(?<=\d)\s?[,.]\s?(?=\d{3}(?!\d))',',',l); l=re.sub(r'(?<=\d) (?=\d{3}(,\d{3})*(\s{2}|$|\)))',',',l)
    return [(-1 if m.group(1) else 1)*int(m.group(2).replace(',','')) for m in re.finditer(r'(\(|-)?\s?\$?\s?(\d{1,3}(?:,\d{3})+|\d{4,})',l)]
def one(a):
    nm,f,unp,chg,ltl,gf,dirs=a; out=set()
    if not gf: out.add('General Fund balance is zero')
    for d in dirs:
        q=os.path.join(d,f[:-4]+'.txt.gz')
        if not os.path.exists(q): continue
        for i,p in enumerate(gzip.open(q,'rt',encoding='utf8',errors='ignore').read().split('\f')[:75],1):
            low=re.sub(r'\s+',' ',p.lower())
            if 'net position' not in low: continue
            S=[0,0,0]; act='general revenue' in low and 'program' in low
            for l in p.split('\n'):
                s=l.strip(' $|_'); n=nums(l)
                if len(n)<3 or abs(n[0]+n[1]-n[2])>2 or not n[1]: continue
                x=unp if re.match('unrestricted',s,re.I) else chg if act and re.match(r'(total )?(change|increase|decrease)[a-z() /]*net position',s,re.I) else None
                if x is not None:
                    k='Unrestricted net position' if x is unp else 'Revenues less expenses'
                    if abs(n[2]-x)>max(3,.002*abs(x)) and any(abs(y-x)<=2 for y in n[:2]): out.add(f'{k} is one column, page {i}: {n[:3]}')
                    elif abs(n[2]-x)<=2 and 'component' in low[:2500] and 'business' not in low[:2500]: out.add(f'{k} includes a component unit, page {i}: {n[:3]}')
                elif len(n)==3 and re.search(r'due (with)?in (one|more|greater)|more than one year',s,re.I): S=[a+b for a,b in zip(S,n)]
            if S[0]>0 and abs(S[0]-ltl)<=2 and abs(S[2]-ltl)>.02*abs(ltl): out.add(f'Long-term liabilities are one column, page {i}: {S}')
    return nm,sorted(out)
def main():
    if len(sys.argv)<2: sys.exit(__doc__)
    J=lambda n: json.load(open(os.path.join(ROOT,n),encoding='utf-8')); F=J(per('report_links.json'))['files']; Q=[]
    for e in J(STORE):
        k=e['st']+'|'+e['name']; i=e['inp']
        if e.get('alt') or k not in F: continue
        Q.append((e['st']+' '+e['name'],F[k],i['Unrestricted net position'],i['Gov-wide revenues']-i['Gov-wide expenses'],i['Total long-term liabilities'],(i['GF assigned'] or 0) or (i['GF unassigned'] or 0) or (i.get('GF committed') or 0),sys.argv[1:]))
    with ProcessPoolExecutor(min(8,os.cpu_count() or 2)) as p: R=[r for r in p.map(one,Q,chunksize=20) if r[1]]
    print(len(Q),'checked,',len(R),'to look at')
    for n,o in R: print(n,'|',' ; '.join(o))
if __name__=='__main__': main()
