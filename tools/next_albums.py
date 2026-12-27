"""List the next albums whose performer credits have not been looked up yet.

  python3 tools/next_albums.py 80     the next 80 albums
  python3 tools/next_albums.py check  confirm data/credit-sources.csv agrees with the data

Run python3 src/build.py first. Albums already in data/credit-sources.csv are skipped.
While data/review-queue.json has albums in it, only those are listed, with what the readers found.
The rest are left for tools/verify/run.py.
"""
import csv,json,os,sys
from album_performers import perf,ROOT
from next_albums_order import in_order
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
  if os.path.exists('data/review-queue.json'):
    Q=[(q['band'],q['year'],q['album']) for q in json.load(open('data/review-queue.json',encoding='utf8'))]
    bad+=[f'in the review queue but already logged: {k}' for k in Q if k in done]+[f'queued, but not an album on the map: {k}' for k in Q if k not in known]+[f'queued twice: {k}' for k in set(Q) if Q.count(k)>1]
  bad+=[f'no link: {r["band"]} {r["album"]}' for r in log if r['result']!='not_found' and not r['source']]
  print('\n'.join(bad) if bad else f'{len(done)} rows agree with the data'); sys.exit(bool(bad))
todo=in_order([z for z in albums if key(*z) not in done])
n=int(sys.argv[1]) if len(sys.argv)>1 else 80
print(len(todo),'albums left to look up')
Q={(q['band'],q['year'],q['album']):q for q in (json.load(open('data/review-queue.json',encoding='utf8')) if os.path.exists('data/review-queue.json') else [])}
if any(k in Q and k not in done for k in (key(*z) for z in albums)):
  todo=[z for z in albums if key(*z) in Q and key(*z) not in done]
  print(len(todo),'of them are in the review queue. Do these now, as docs/data-format.md describes under "Albums in the review queue".')
for b,a in todo[:n]:
  p=perf(b,a)
  if p is None:
    y=a[0]+.5; l=min(b['L'],key=lambda l:0 if l['a']<=y<l['z'] else min(abs(l['a']-y),abs(l['z']-y)))
    p=[(m[0],m[1]) for m in l['m']]; tag=' NO ENTRY YET, lineup only'
  else: tag=''
  print(f"{b['id']} | {b['n']} | {a[0]} | {a[1]}{tag} | "+', '.join('/'.join(x) for x in p))
  q=Q.get(key(b,a))
  if q:
    print('   why: '+'; '.join(q['why']))
    if q.get('permalink'): print('   page: '+q['permalink'])
    if q.get('recorded'): print('   recorded: '+q['recorded'])
    if q.get('people'): print('   both readers found: '+', '.join(f"{n}/{r} ({q['quotes'].get(n,'')})" for n,r in q['people'].items()))
