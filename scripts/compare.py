"""Compare a year's scores with the year before and list the large changes to read by hand.

  python scripts/compare.py --year 2026 [--min 10] [--out FILE.csv]

Lists every government whose score moved by --min points or more, or whose figures moved in a way that suggests a reading error."""
import sys,os
if not sys.flags.utf8_mode:
    import subprocess; sys.exit(subprocess.call([sys.executable,'-X','utf8',*sys.argv]))
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import argparse,csv,json,statistics as S,weekly as w
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--min',type=float,default=10); ap.add_argument('--out'); a=ap.parse_args()
    B={(e['st'],e['name']):e for e in w.rj(f'data/fy{w.Z}.json')}; R=[]; new=0; other=0
    for e in w.rj(w.STORE):
        b=B.get((e['st'],e['name']))
        if not b: new+=1; continue
        if e.get('alt')!=b.get('alt'): other+=1; continue
        i,j=e['inp'],b['inp']; fl=[]
        for k in i:
            if k.startswith(('ZHVI','Employment','hv','e0','e1','psrc')) or not isinstance(i[k],(int,float)) or not isinstance(j.get(k),(int,float)): continue
            x,y=i[k],j[k]
            if min(abs(x),abs(y))>50000 and not .4<abs(x/y)<2.5 and k not in('GF assigned','GF committed'): fl.append(f'{k} {y:,.0f} to {x:,.0f}')
            if x and y and (.0008<abs(x/y)<.0013 or 800<abs(x/y)<1250): fl.append(f'{k}: possible missed thousands')
            if x==y and abs(x)>50000 and k!='GF committed' and k!='GF assigned': fl.append(f'{k} is the same as last year')
        g=[round(p-q,1) for p,q in zip(e['pts'],b['pts'])]; R.append((round(e['score']-b['score'],1),e,b,g,fl))
    d=[r[0] for r in R]
    print(f'{len(R)} compared with FY{w.Z}; {new} had no FY{w.Z} score, {other} changed scoring system')
    if d: print(f"median change {S.median(d):+.1f}; up {sum(x>0 for x in d)}, down {sum(x<0 for x in d)}, same {sum(x==0 for x in d)}; within 5 points {sum(abs(x)<=5 for x in d)}; {a.min:g} or more {sum(abs(x)>=a.min for x in d)}")
    L=sorted((r for r in R if abs(r[0])>=a.min or r[4]),key=lambda r:-abs(r[0]))
    print('to read by hand:',len(L))
    for c,e,b,g,fl in L[:40]: print(f"{e['st']} {e['name']}: {b['score']} to {e['score']} ({c:+}) points by indicator {g} {'; '.join(fl)}")
    if a.out:
        with open(a.out,'w',encoding='utf-8-sig',newline='') as o:
            q=csv.writer(o); q.writerow(['State','Government','Population',f'FY{w.Z}',f'FY{w.Y}','Change','Net position pts','Debt pts','General Fund pts','Home value pts','Employment pts','Figures to check'])
            for c,e,b,g,fl in sorted(R,key=lambda r:-abs(r[0])): q.writerow([e['st'],e['name'],e['pop'],b['score'],e['score'],c,*(g+['']*5)[:5],'; '.join(fl)])
if __name__=='__main__': main()
