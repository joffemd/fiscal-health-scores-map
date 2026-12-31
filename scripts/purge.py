"""Drop old workbook versions from the repository's history, and delete branches already merged into main.

  python scripts/purge.py         say what would be done, changing nothing
  python scripts/purge.py --go    do it

Needs git-filter-repo (pip install git-filter-repo). Keeps the workbook as it is now and the last version of each week. Every other file and
every commit stays. Before anything changes, all branches are backed up to a bundle in the folder fiscal-health-backups beside the repository,
where the newest four are kept (all are kept if that folder is in OneDrive). To restore one: git clone FILE.bundle.
Stops without changing anything if this copy has unsaved or unpushed work, if a branch holds work that is not in main, if the current files or
the number of commits would change, or if someone pushes in the meantime. Other copies must afterwards be reset (step 2 of WEEKLY.md)."""
import sys,os,subprocess,tempfile,shutil,datetime,glob,importlib.util
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); BOOKS=['data/FY2025_Fiscal_Health_Scores.xlsx','data/FY2026_Fiscal_Health_Scores.xlsx']; KEEP=4
def git(*a,d=ROOT,ok=False):
    r=subprocess.run(['git',*a],cwd=d,capture_output=True,text=True,encoding='utf-8',errors='replace')
    if r.returncode and not ok: sys.exit(f"STOPPED: git {' '.join(a[:3])} failed.\n{r.stderr.strip()}")
    return r.stdout.strip() if not ok else (r.returncode,r.stdout.strip())
def stop(x): sys.exit('STOPPED, nothing was changed: '+x)
def size(d): return sum(int(l.split(': ')[1]) for l in git('count-objects','-v',d=d).splitlines() if l.startswith(('size:','size-pack:')))/1024
def main():
    go='--go' in sys.argv
    if not importlib.util.find_spec('git_filter_repo'): stop('git-filter-repo is missing. Run: pip install git-filter-repo')
    git('fetch','--prune','origin'); old=git('rev-parse','origin/main')
    if git('status','--porcelain'): stop('this copy has unsaved changes.')
    if git('rev-parse','HEAD')!=old: stop('this copy is not the same as main on GitHub. Pull or push first.')
    tmp=tempfile.mkdtemp(prefix='purge-'); m=os.path.join(tmp,'m.git')
    try:
        git('clone','--mirror',git('remote','get-url','origin'),m)
        if git('rev-parse','refs/heads/main',d=m)!=old: stop('someone just pushed to main. Try again.')
        B=[b for b in git('for-each-ref','--format=%(refname:short)','refs/heads',d=m).splitlines() if b!='main']
        un=[b for b in B if git('merge-base','--is-ancestor',b,'main',d=m,ok=True)[0]]
        strip=set(); kept={}
        for f in BOOKS:
            weeks=set(); keep=set(); every=set()
            for l in git('log','main','--format=%H %cs','--',f,d=m).splitlines():
                c,day=l.split(); e,b=git('rev-parse','-q','--verify',f'{c}:{f}',d=m,ok=True)
                if e: continue
                w=datetime.date.fromisoformat(day).isocalendar()[:2]; every.add(b)
                if w not in weeks: weeks.add(w); keep.add(b)
            keep.add(git('rev-parse',f'main:{f}',d=m)); kept[f]=(len(keep),len(every-keep)); strip|=every-keep
        for f,(k,s) in kept.items(): print(f'{f}: keep {k} versions, drop {s}')
        print('Merged branches to delete:',', '.join(b for b in B if b not in un) or 'none')
        if un: stop('these branches hold work that is not in main. Merge them, or ask Marc whether to delete them: '+', '.join(un))
        if not strip and not B: print('Nothing to do.'); return
        if not go: print('Look only: nothing was changed. Add --go to do it.'); return
        bk=os.path.join(os.path.dirname(ROOT),'fiscal-health-backups'); os.makedirs(bk,exist_ok=True); z=os.path.join(bk,f'fiscal-health-{datetime.datetime.now():%Y-%m-%d-%H%M%S}.bundle')
        git('bundle','create',z,'--all',d=m); git('bundle','verify',z,d=m); print('Backup:',z)
        if strip:
            tree,n,s0=git('rev-parse','main^{tree}',d=m),git('rev-list','--count','main',d=m),size(m)
            w=os.path.join(tmp,'w.git'); git('clone','--bare','--no-local','--single-branch','--branch','main',m,w); s0=size(w); p=os.path.join(tmp,'ids'); open(p,'w').write('\n'.join(sorted(strip))+'\n')
            r=subprocess.run([sys.executable,'-m','git_filter_repo','--force','--prune-empty','never','--prune-degenerate','never','--strip-blobs-with-ids',p],cwd=w,capture_output=True,text=True)
            if r.returncode: stop('git-filter-repo failed. '+r.stderr[-500:])
            if git('rev-parse','main^{tree}',d=w)!=tree: stop('the current files would change.')
            if git('rev-list','--count','main',d=w)!=n: stop('the number of commits would change.')
            git('push',f'--force-with-lease=main:{old}',git('remote','get-url','origin'),'main:main',d=w)
            print(f'History of main: {s0:.0f} MB before, {size(w):.0f} MB after. {n} commits kept.')
        for b in B: git('push','origin','--delete',b)
        git('fetch','--prune','origin'); git('reset','--hard','origin/main'); git('reflog','expire','--expire=now','--all'); git('gc','--prune=now','--quiet')
        if 'onedrive' not in os.path.realpath(bk).lower():   # nothing is ever deleted in OneDrive
            for x in sorted(glob.glob(os.path.join(bk,'fiscal-health-*.bundle')))[:-KEEP]: os.remove(x)
        print('Done. Branches deleted:',len(B))
    finally: shutil.rmtree(tmp,ignore_errors=True)
if __name__=='__main__': main()
