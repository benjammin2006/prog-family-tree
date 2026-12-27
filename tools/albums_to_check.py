"""List albums whose performer credits still need checking, in batches: build/albums-to-check.md"""
import json,os
from album_performers import perf,ROOT
os.chdir(ROOT)
d=json.load(open('build/data.json',encoding='utf8'))['bands']; by={b['id']:b for b in d}
R=dict(v='vocals',g='guitar',b='bass',k='keys',d='drums',p='percussion',s='sax/woodwind',f='flute/recorder',n='violin',c='cello',t='brass',w='lyrics',e='electronics',x='other')
def line(b,a):
  P=perf(b,a)
  if P is None:
    # not researched: use the lineup nearest the release
    y=a[0]+.3; l=min(b['L'],key=lambda l:0 if l['a']<=y<l['z'] else min(abs(l['a']-y),abs(l['z']-y)))
    P=[(m[0],m[1]) for m in l['m']]; tag=' [lineup only, guests not researched yet]'
  else: tag=''
  tl=' (live)' if len(a)>2 and a[2]==1 else ' (archival)' if len(a)>2 and a[2]==2 else ''
  return f"- `{b['id']}/{a[0]}` **{a[1]}**{tl}{tag}: "+'; '.join(f"{n} ({', '.join(R[c] for c in r)})" for n,r in P)
PRI=[('yes','The Yes Album'),('yes','90125'),('genesis','Foxtrot'),('genesis','A Trick'),('floyd','Wish'),('floyd','The Wall'),('porcupine','In Abs'),('dreamtheater','Images'),('dreamtheater','Metropolis'),('banco','Darwin'),('magma','Mëk')]
pri=[]
for i,t in PRI:
  m=[a for a in by[i]['A'] if a[1].startswith(t)]; assert len(m)==1,(i,t,m)
  if len(m[0])<=6: pri.append((by[i],m[0]))
key=lambda b,a:(b['id'],a[0],a[1])
pk={key(*z) for z in pri}
order=['british','canterbury','europe','italy','america','neo','modern']
rest=[(b,a) for s in order for b in d if b['s']==s for a in b['A'] if len(a)>3 and len(a)<=6 and key(b,a) not in pk]
B=[pri] if pri else []; cur=[]
groups=[]
for b,a in rest:
  if groups and groups[-1][0][0] is b: groups[-1].append((b,a))
  else: groups.append([(b,a)])
for g in groups:
  if cur and len(cur)+len(g)>30: B.append(cur);cur=[]
  cur=cur+g
if cur: B.append(cur)
N=sum(map(len,B)); done=sum(1 for b in d for a in b['A'] if len(a)>6)
o=f'''# Prog rock family tree: album credits to check

You are an independent fact-checker. This file lists who played on {N} albums, for an interactive prog rock family tree. An AI model drafted the credits, so assume errors exist. The albums are split into {len(B)} batches.

**Do only the batch I name. If I don't name one, do batch 1, then stop and tell me which batch comes next.**

## Rules

1. Use live web search for every album. Never confirm or correct from memory. If you cannot search, stop and say so.
2. Open the page you cite and make sure it lists the performers. Copy a short phrase (under 12 words) from it into `evidence`.
3. Prefer liner notes, official band sites, and Wikipedia album pages with a personnel section. Discogs is fine for confirming a printed credit. Do not rely on search-result snippets alone.
4. Check four things: anyone listed who did not play, anyone missing, wrong instruments, and band members at the time who did not play on the record.
5. The most important finds are guests who also played in another prog band. Look for those first.
6. List every named guest performer. Leave out unnamed choirs and orchestras, engineers, producers who did not play, and people who appear only on reissue bonus tracks.
7. Instruments are grouped broadly. "Sax/woodwind" covers clarinet, oboe and bassoon, "keys" covers synths and Mellotron, and "other" covers rare instruments and arranging. Do not report a finer instrument name as an error.
8. Watch for different musicians who share a name.
9. Return one or more objects for every album in the batch, including those with no problems. An album you did not reach is `not_checked`. Do not fill gaps from memory.

## What to return

One JSON array in a downloadable file named `credits-batch-N-findings.json`, with the batch number in place of N.

```json
[
  {{"id": "band-id/year", "album": "Title", "status": "ok", "performer": "", "correction": "", "source": "https://...", "evidence": "short phrase from that page", "confidence": "high"}},
  {{"id": "band-id/year", "album": "Title", "status": "missing", "performer": "Name", "correction": "flute on track 3", "source": "https://...", "evidence": "short phrase from that page", "confidence": "high"}}
]
```

`status` is one of:

- `ok`: the performer list matches the source
- `missing`: a performer should be added
- `error`: a performer should be removed, or their role is wrong
- `unverifiable`: you searched but found no page listing the performers
- `not_checked`: you did not get to it

'''
for k,g in enumerate(B,1):
  o+=f'## Batch {k}: '+('landmark albums, do these first' if g is pri else f"{g[0][0]['n']} to {g[-1][0]['n']}" if g[0][0] is not g[-1][0] else g[0][0]['n'])+f' ({len(g)} albums)\n\n'
  last=None
  for b,a in g:
    if b is not last: o+=('\n' if last else '')+f"### {b['n']}\n\n"; last=b
    o+=line(b,a)+'\n'
  o+='\n'
open('build/albums-to-check.md','w',encoding='utf8').write(o.rstrip()+'\n')
print(N,'albums',len(B),'batches',[len(g) for g in B],'verified',done,len(o)//1000,'KB','credited total',sum(1 for b in d for a in b['A'] if len(a)>3))
ids=[key(*z) for g in B for z in g]; assert len(ids)==len(set(ids))
import collections; print([k for k,c in collections.Counter((b['id'],a[0]) for g in B for b,a in g).items() if c>1][:20])
