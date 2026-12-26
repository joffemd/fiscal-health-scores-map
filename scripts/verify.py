"""Check that every map score follows from its own figures and equals the workbook's score.

  python scripts/verify.py CALCULATED_WORKBOOK.xlsx

The workbook must have been calculated by Excel or LibreOffice first (scripts/recalc.ps1). Exits with 1 if anything differs."""
import sys,os,json,openpyxl
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0]=[os.path.join(ROOT,'scripts'),os.path.join(ROOT,'scripts','extract')]
def main():
    if len(sys.argv)<2: sys.exit(__doc__)
    import correct as c
    L=json.load(open(os.path.join(ROOT,'entities.json'),encoding='utf-8')); E={(e['st'],e['name'],e['region']):e for e in L}; bad=[]; seen=set(); err=0
    for e in L:
        if not e.get('alt'): e['inp'].setdefault('GF committed',0)
        s=c.rescore(e)[2]
        if abs(s-e['score'])>.1001: bad.append(('own figures',e['st'],e['name'],s,e['score']))
    for s in openpyxl.load_workbook(sys.argv[1],read_only=True,data_only=True).worksheets:
        H=None
        for n,r in enumerate(s.iter_rows(values_only=True),1):
            if n==4: H={v:i for i,v in enumerate(r) if v}
            if n<5 or not H or 'SCORE' not in H or 'Entity' not in H or not r[H['Entity']]: continue
            k=(r[H['State']] if 'State' in H else 'CA',r[H['Entity']],r[H.get('Employment region',H.get('County (employment region)'))]); v=r[H['SCORE']]
            err+=any(isinstance(x,str) and x.startswith('#') for x in r)
            if k not in E: bad.append(('not on the map',s.title)+k); continue
            seen.add(k)
            if not isinstance(v,(int,float)) or abs(round(v,1)-E[k]['score'])>.11: bad.append(('workbook',s.title)+k+(v,E[k]['score']))
    miss=[k for k in E if k not in seen]
    print(f'{len(L)} on the map, {len(seen)} in the workbook; {len(bad)} differences, {len(miss)} missing, {err} formula errors')
    for x in bad[:20]+miss[:20]: print(x)
    sys.exit(bool(bad or miss or err))
if __name__=='__main__': main()
