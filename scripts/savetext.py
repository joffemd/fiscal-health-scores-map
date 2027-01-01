"""Save the text of linked reports that have none yet, so that columns.py and activities.py can check new governments.

  python scripts/savetext.py ARCHIVE TEXT_FOLDER [OTHER_TEXT_FOLDER ...]

Text goes to TEXT_FOLDER as NAME.txt.gz. A report that has text in any of the folders is skipped. Run links.py first."""
import sys,os,json,gzip,subprocess
from concurrent.futures import ThreadPoolExecutor
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0,os.path.join(ROOT,'scripts','extract'))
from fy import per
EXE=os.environ.get('PDFTOTEXT') or r'C:\poppler\poppler-26.09.0\Library\bin\pdftotext.exe'
def main():
    if len(sys.argv)<3: sys.exit(__doc__)
    arc,out=sys.argv[1:3]; F=json.load(open(os.path.join(ROOT,per('report_links.json')),encoding='utf-8'))['files']; W={}
    for d,_,fs in os.walk(arc):
        for f in fs: W.setdefault(f,os.path.join(d,f))
    names=sorted({os.path.basename(f) for f in F.values()}); T=lambda d,f: os.path.join(d,f[:-4]+'.txt.gz')
    need=[f for f in names if not any(os.path.exists(T(d,f)) for d in sys.argv[2:])]
    def one(f):
        if f not in W: return f+': not in the archive'
        r=subprocess.run([EXE,'-layout','-enc','UTF-8',W[f],'-'],capture_output=True)
        if r.returncode or not r.stdout.strip(): return f+': no text (scanned)'
        with gzip.open(T(out,f),'wb') as g: g.write(r.stdout)
    with ThreadPoolExecutor(5) as p: R=list(p.map(one,need))
    print(len(names),'linked reports;',len(need),'had no text;',R.count(None),'saved')
    for x in R:
        if x: print(x)
if __name__=='__main__': main()
