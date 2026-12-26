"""Mark scores that rest on unaudited data.

  python scripts/opinions.py ARCHIVE [--save] [--minutes N]

Run it after links.py. It looks in each linked report for an independent auditor's opinion and remembers the answer in
data/opinion_check.json, so later runs read only new reports. With --save it sets "una" in entities.json, which makes the site show a
note: "label" if the report calls its own statements unaudited or only compiled, "none" if it has no auditor's opinion.
"look" means that no opinion was found in the text but some pages are pictures, so the opinion may be on one of them. Those get no
note until a person looks and changes the answer in data/opinion_check.json to "opinion (by hand)", "none (by hand)" or "label (by hand)"."""
import sys,os
if not sys.flags.utf8_mode:
    import subprocess; sys.exit(subprocess.call([sys.executable,'-X','utf8',*sys.argv]))
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import re,json,time,argparse,subprocess,collections as C
from multiprocessing import Pool
import weekly as w
OP=re.compile(r"\b(?:we|i) (?:have )?audited\b|engaged to audit|in (?:our|my) opinion|disclaimer of opinion|do not express an opinion on the (?:accompanying )?financial|basis for (?:our |the )?(?:(?:un)?modified|qualified|adverse|disclaimer|opinion)|\b(?:our|my) (?:audit|opinions?)\b|auditors?.{0,3}s? responsibilit",re.I)
UN=re.compile(r"(?:basis|statements?|balance sheet|balances?|position|activities)[^.]{0,60}\(unaudited\)|compilation report|have compiled the accompanying|have not audited or reviewed the accompanying",re.I)
def text(p,*a): return subprocess.run([w.PDF,*a,p,'-'],capture_output=True,timeout=120).stdout.decode('utf8','replace')
def words(t): return len({m.group(0).lower() for m in OP.finditer(re.sub(r'\s+',' ',t))})
def check(a):
    k,p=a
    try:
        t=text(p,'-l','16'); n=words(t); pages=t.split('\f')[:-1]
        if n<2: t+=text(p,'-f','17'); n=words(t)
        if n>=2: return k,'opinion'
        x=re.sub(r'\s+',' ',t)
        says=re.search(r"independent\s+auditor",x,re.I)      # then "unaudited" is only about the supplementary tables
        if not says and len(x)>5000 and len(UN.findall(x))>=5 or re.search('have compiled the accompanying',x,re.I): return k,'label'
        blank=sum(len(re.findall('[A-Za-z]{3,}',q))<15 for q in pages[1:])   # pictures, and fonts that come out as symbols
        return k,'look' if len(x)<5000 or blank or n or says or re.search(r'\ufffd{3}|\x03',x) else 'none'
    except Exception as e: return k,'look'
def main():
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('archive'); ap.add_argument('--save',action='store_true'); ap.add_argument('--minutes',type=float,default=600); ap.add_argument('--jobs',type=int,default=max(1,(os.cpu_count() or 2)-1)); a=ap.parse_args()
    cp=w.D('data','opinion_check.json'); old=w.rj('data/opinion_check.json') if os.path.exists(cp) else {}; L=w.rj('report_links.json')['files']; t0=time.time()
    done={k:v for k,v in old.items() if L.get(k)==v[0]}; todo=[(k,os.path.join(a.archive,'General Purpose',k[:2],f)) for k,f in L.items() if k not in done]; print('to check:',len(todo),flush=True)
    def keep():
        with open(cp,'w',encoding='utf-8',newline='\n') as o: o.write('{\n'+',\n'.join(json.dumps(k,ensure_ascii=False)+':'+json.dumps(v,ensure_ascii=False) for k,v in sorted(done.items()))+'\n}\n')
    with Pool(a.jobs) as pool:
        for i,(k,r) in enumerate(pool.imap_unordered(check,todo,4),1):
            done[k]=[L[k],r]
            if i%200==0: keep(); print('  checked',i,flush=True)
            if time.time()-t0>a.minutes*60: pool.terminate(); break
    keep(); print(dict(C.Counter(v[1] for v in done.values()))); print('look at by hand:',[k for k,v in done.items() if v[1]=='look'][:60])
    if a.save:
        E=w.rj('entities.json')
        for e in E:
            r=(done.get(f"{e['st']}|{e['name']}") or ['',''])[1].split(' ')[0]; e.pop('una',None)
            if r in('label','none'): e['una']=r
        with open(w.D('entities.json'),'w',encoding='utf-8',newline='\n') as o: o.write('[\n'+',\n'.join(json.dumps(e,separators=(',',':')) for e in E)+'\n]\n')
        print('marked unaudited:',sum('una' in e for e in E))
if __name__=='__main__': main()
