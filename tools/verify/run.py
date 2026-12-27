"""One checking run: fetch pages, have both readers read them, write what is settled.

  python3 tools/verify/run.py 60           work on the next 60 albums, change files, don't commit
  python3 tools/verify/run.py 60 --push    then test, commit and push to main

--push needs a clean checkout of main that nothing else uses. Albums that aren't settled go to
data/review-queue.json. If a reader stops, for example at its quota, its albums wait for the next
run: one reader alone never changes the data.
"""
import fcntl,os,subprocess,sys,threading
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
from common import ROOT,OUT
def sh(*c,ok=True):
  p=subprocess.run(c,cwd=ROOT,capture_output=True,text=True)
  if ok and p.returncode: raise SystemExit(f"{' '.join(c)} failed:\n{(p.stdout+p.stderr)[-1500:]}")
  return p.stdout.strip()
py=lambda *a,**k:sh(sys.executable,*a,**k)
def finish():
  """Apply cached readings, rebuild and test. Safe to repeat: the readings are saved."""
  out=py('tools/verify/apply.py','--write'); b=py('src/build.py')
  if 'FAILS' in b: raise SystemExit('the build reports a failing band:\n'+b)
  for t in(['tools/next_albums.py','check'],['tests/test_verify.py'],['tests/test_page.py']): py(*t)
  return out
def undo():
  """Drop this run's own edits. Only used after --push has confirmed the checkout was clean."""
  sh('git','reset','-q'); sh('git','checkout','--','.'); sh('git','clean','-fdq','data')
def main(n,push):
  os.makedirs(OUT,exist_ok=True); lock=open(os.path.join(OUT,'lock'),'w')
  try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError: raise SystemExit('another run is still going')
  if push:
    if sh('git','status','--porcelain') or sh('git','branch','--show-current')!='main': raise SystemExit('--push needs a clean checkout of main')
    sh('git','pull','--ff-only')
    try: work(n,push)
    except BaseException: undo(); raise   # leave a clean checkout for the next run
  else: work(n,push)
def work(n,push):
  py('src/build.py')
  # imported late: they read the build
  import fetch,readers; from common import albums
  Z=albums()[:n]
  if not Z: print('No albums left to read.'); return
  R=fetch.run(Z); print(len(Z),'albums,',sum(r['status']=='ok' for r in R),'with a page that lists performers',flush=True)
  T=[threading.Thread(target=lambda w=w:print(w,readers.run(w,Z) or 'finished',flush=True)) for w in readers.READ]
  [t.start() for t in T]; [t.join() for t in T]
  out=finish(); print(out)
  if not push: return
  for _ in range(6):
    if not sh('git','status','--porcelain'): print('Nothing to commit.'); return
    sh('git','fetch','origin','main')
    if sh('git','rev-parse','HEAD')!=sh('git','rev-parse','origin/main'):
      # someone else pushed: start again from their version and reapply the saved readings
      undo(); sh('git','merge','--ff-only','origin/main'); py('src/build.py'); out=finish(); continue
    sh('git','add','data','index.html','README.md'); sh('git','commit','-m','Check credits: '+out.splitlines()[-1])
    if subprocess.run(['git','push','origin','main'],cwd=ROOT).returncode==0: print('Pushed.'); return
    sh('git','reset','--soft','HEAD~1'); sh('git','reset')
  raise SystemExit('main kept moving, so nothing was pushed')
if __name__=='__main__':
  a=[x for x in sys.argv[1:] if x!='--push']; main(int(a[0]) if a else 60,'--push' in sys.argv)
