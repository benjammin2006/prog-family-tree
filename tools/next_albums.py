"""List the next albums whose performer credits have not been looked up yet.

  python3 tools/next_albums.py 80     the next 80 albums
  python3 tools/next_albums.py check  confirm data/credit-sources.csv agrees with the data

Run python3 src/build.py first. Albums already in data/credit-sources.csv are skipped.
"""
import csv,json,os,sys
from album_performers import perf,ROOT
os.chdir(ROOT)
bands=json.load(open('build/data.json',encoding='utf8'))['bands']; by={b['id']:b for b in bands}
log=list(csv.DictReader(open('data/credit-sources.csv',encoding='utf8',newline='')))
key=lambda b,a:(b['id'],str(a[0]),a[1])
done={(r['band'],r['year'],r['album']):r['result'] for r in log}
albums=[(b,a) for b in bands for a in b['A']]
if sys.argv[1:]==['check']:
  known={key(b,a) for b,a in albums}; marked={key(b,a) for b,a in albums if len(a)>6}
  good={k for k,r in done.items() if r in('ok','corrected')}
  bad=[f'not an album on the map: {k}' for k in done if k not in known]
  bad+=[f'more than one row: {k}' for k in done if sum((r['band'],r['year'],r['album'])==k for r in log)>1]
  bad+=[f'marked checked but no source row: {k}' for k in marked-good]+[f'source row but not marked checked: {k}' for k in good-marked]
  bad+=[f'unknown result: {r}' for r in done.values() if r not in('ok','corrected','conflict','not_found')]
  bad+=[f'no link: {r["band"]} {r["album"]}' for r in log if r['result']!='not_found' and not r['source']]
  print('\n'.join(bad) if bad else f'{len(done)} rows agree with the data'); sys.exit(bool(bad))
first=[('yes','The Yes Album'),('yes','90125'),('genesis','Foxtrot'),('genesis','A Trick'),('floyd','Wish'),('floyd','The Wall'),('porcupine','In Abs'),('dreamtheater','Images'),('dreamtheater','Metropolis'),('banco','Darwin'),('magma','Mëk')]
order=['british','canterbury','europe','italy','america','neo','modern']
def rank(z):
  b,a=z
  for i,(x,t) in enumerate(first):
    if b['id']==x and a[1].startswith(t): return (0,i)
  return (1 if len(a)>3 else 2,order.index(b['s']))
todo=sorted([z for z in albums if key(*z) not in done and (len(z[1])>3 or rank(z)[0]==0 or not (len(z[1])>2 and z[1][2]))],key=rank)
n=int(sys.argv[1]) if len(sys.argv)>1 else 80
print(len(todo),'albums left to look up')
for b,a in todo[:n]:
  p=perf(b,a)
  if p is None:
    y=a[0]+.5; l=min(b['L'],key=lambda l:0 if l['a']<=y<l['z'] else min(abs(l['a']-y),abs(l['z']-y)))
    p=[(m[0],m[1]) for m in l['m']]; tag=' NO ENTRY YET, lineup only'
  else: tag=''
  print(f"{b['id']} | {b['n']} | {a[0]} | {a[1]}{tag} | "+', '.join('/'.join(x) for x in p))
