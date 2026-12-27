"""Shared pieces of the checking pipeline."""
import csv,json,os,re,sys
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT=os.path.join(ROOT,'build','verify'); sys.path.insert(0,os.path.join(ROOT,'tools'))
def load(f): return json.load(open(f,encoding='utf8'))
def save(f,x):
  os.makedirs(os.path.dirname(f),exist_ok=True); t=f+'.part'
  with open(t,'w',encoding='utf8') as h: json.dump(x,h,ensure_ascii=False,indent=1)
  os.replace(t,f)
def bands(): return load(os.path.join(ROOT,'build','data.json'))['bands']
def slug(b,a): return re.sub(r'[^\w]+','-',f"{b['id']}-{a[0]}-{a[1]}").strip('-')
def rows():
  with open(os.path.join(ROOT,'data','credit-sources.csv'),encoding='utf8',newline='') as h: return list(csv.DictReader(h))
QUEUE=os.path.join(ROOT,'data','review-queue.json')
def queue(): return load(QUEUE) if os.path.exists(QUEUE) else []
def albums(checked=False):
  """Albums still to look up, in the order tools/next_albums.py uses, or the checked ones."""
  B=bands(); done={(r['band'],r['year'],r['album']) for r in rows()}
  A=[(b,a) for b in B for a in b['A'] if ((b['id'],str(a[0]),a[1]) in done)==checked]
  if checked: return A
  import next_albums_order as o; Q={(q['band'],q['year'],q['album']) for q in queue()}
  return [z for z in o.in_order(A) if (z[0]['id'],str(z[1][0]),z[1][1]) not in Q]
