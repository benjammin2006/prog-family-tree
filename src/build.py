"""Build index.html and data/prog-family-tree.json from the text files in data/.

Run from anywhere: python3 src/build.py
"""
import re,json,random,math,collections,sys,os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT); sys.path.insert(0,os.path.join(ROOT,'src'))
random.seed(7)
NOW=2027.0
SC=['america','modern','neo','british','canterbury','europe','italy']
bands=[];cur=None
for fn in('data/bands-british-canterbury.txt','data/bands-world-neo-modern.txt','data/bands-additions.txt'):
  for ln in open(fn,encoding='utf8'):
    ln=ln.strip()
    if ln.startswith('## '):
      f=[x.strip() for x in ln[3:].split('|')]; assert len(f)==7 or len(f)==6,ln
      if len(f)==7: i,n,s,c,k,b=f[0],f[1],f[2],f[3],f[4],'|'.join(f[5:])
      else: i,n,s,c,k,b=f
      assert s in SC,ln
      cur=dict(id=i,n=n,s=s,c=c,ok=int(k),b=b.strip('| '),L=[],A=[],T=[]); bands.append(cur); continue
    if not ln or ln[0]=='#': continue
    if ln.startswith('A '):
      for x in ln[2:].split(' ; '):
        m=re.match(r'(\d{4}) (.+)',x.strip()); assert m,x
        t=m[2]; k=0
        if t.endswith(' (live)'): t=t[:-7];k=1
        if t.endswith(' (archival)'): t=t[:-11];k=2
        cur['A'].append([int(m[1]),t]+([k] if k else []))
      continue
    if ln.startswith('T '):
      q=[x.strip() for x in ln[2:].split('|')]; d=q[0].split('-'); a=float(d[0]); z=float(d[1]) if len(d)>1 else a
      cur['T'].append([a,z,[x.strip().rsplit('/',1) for x in q[1].split(',')],q[2]]+([1] if len(q)>3 else [])); continue
    m=re.match(r'([\d.]+)-(now|[\d.]+) ([:~]) (.*)',ln); assert m,ln
    a=float(m[1]);z=NOW if m[2]=='now' else float(m[2]); assert a<z,ln
    def one(x):
      x=x.strip(); g=x.endswith('*'); x=x.rstrip('*'); n,r=x.rsplit('/',1)
      assert re.fullmatch('[vgbkdpsfnctwex]+',r),(ln,x); return [n.strip(),r]+([1] if g else [])
    if m[3]==':': M=[one(x) for x in m[4].split(',')]
    else:
      M=[list(x) for x in cur['L'][-1]['m']]
      for sg,x in re.findall(r'(?:^| )([-+])((?:(?! [-+]\S).)+)',' '+m[4]):
        if sg=='-':
          k=[q for q in M if q[0]==x.strip()]; assert k,(cur['id'],ln,x); M.remove(k[0])
        else: M.append(one(x))
    assert len({q[0] for q in M})==len(M),ln
    if cur['L']: 
      if a<cur['L'][-1]['z']-1e-6 and cur['id']!='dregs': print('overlap',cur['id'],ln[:40])
    cur['L'].append(dict(a=a,z=z,m=M))
# dregs guest stint sits inside another lineup: split
d=[b for b in bands if b['id']=='dregs'][0]['L']; i=[k for k,l in enumerate(d) if l['a']==1994.3][0]
big=d[i-1]; d.insert(i+1,dict(a=1994.6,z=big['z'],m=big['m'])); big['z']=1994.3
ids=[b['id'] for b in bands]; assert len(set(ids))==len(ids)
# near-duplicate names
P=collections.defaultdict(list)
for b in bands:
  for li,l in enumerate(b['L']):
    for q in l['m']: P[q[0]].append((b['id'],li,l['a'],l['z']))
import difflib
N=sorted(P)
for i,x in enumerate(N):
  for y in N[i+1:]:
    if x.split()[-1]==y.split()[-1] and x[0]==y[0] : print('same surname+initial:',x,'|',y)
    elif abs(len(x)-len(y))<3 and difflib.SequenceMatcher(None,x,y).ratio()>.88: print('similar:',x,'|',y)
# rubric
SCO={}
for ln in open('data/rubric-scores.txt',encoding='utf8'):
  if ln[0]!='#' and ln.strip():
    q=ln.split(); assert set(q[1])<=set('FHGCT') and set((q+[''])[2])<=set('BLRI'),ln; assert q[0] not in SCO; SCO[q[0]]=(q[1],(q+[''])[2] if len(q)>2 else '')
assert set(SCO)==set(ids),(set(SCO)^set(ids))
_adj=collections.defaultdict(set)
for v in P.values():
  s={t[0] for t in v}
  for i in s: _adj[i]|=s
MAIN=set();_w=['crimson']
while _w:
  i=_w.pop()
  if i in MAIN: continue
  MAIN.add(i);_w+=_adj[i]
for b in bands:
  sh={q[0] for l in b['L'] for q in l['m'] if len({t[0] for t in P[q[0]]})>1}
  F,S=SCO[b['id']]; b['F']=F; b['S']=S; n=len(sh)
  mates={t[0] for p in sh for t in P[p]}-{b['id']}
  if len(F)>=3 and n and (not S or b['id'] in MAIN): b['why']='branch'
  elif len(F)>=3 and S and len(S)>=2: b['why']='tree' 
  elif len(F)>=3 and n: b['why']='branch'
  elif len(F)==2 and n>=2: b['why']='connector'
  elif len(F)>=4 and 'L' in S: b['why']='cult'
  elif F and n>=4: b['why']='root'
  else: b['why']='?'; print('FAILS',b['id'],F,S,'shared',n,sh,mates)
  b['nsh']=n
# edges between bands for layout
E=collections.Counter()
for p,st in P.items():
  s=sorted(st,key=lambda t:t[2])
  for u,v in zip(s,s[1:]):
    if u[0]!=v[0]: E[tuple(sorted((u[0],v[0])))]+=1
B={b['id']:b for b in bands}
for b in bands:
  b['x0']=min(l['a'] for l in b['L'])-.5; b['x1']=max(max(l['z'] for l in b['L'])+.7, b['x0']+1+len(b['n'])*.235)
rows={}
for s in SC:
  R=[]
  for b in sorted([b for b in bands if b['s']==s],key=lambda b:b['x0']):
    for i,r in enumerate(R):
      if all(b['x0']>o['x1'] or b['x1']<o['x0'] for o in r): r.append(b);b['r']=i;break
    else: R.append([b]);b['r']=len(R)-1
  rows[s]=len(R)
print(rows,'bands',len(bands),'people',len(P),'multi',sum(len({t[0] for t in v})>1 for v in P.values()),'pairs',len(E),'albums',sum(len(b['A']) for b in bands),'lineups',sum(len(b['L']) for b in bands))
off={};o=0
for s in SC: off[s]=o;o+=rows[s]+1.0
adj=collections.defaultdict(list)
for (u,v),w in E.items(): adj[u].append((v,w));adj[v].append((u,w))
Y=lambda b:off[b['s']]+b['r']
cost=lambda b:sum(w*abs(Y(b)-Y(B[v])) for v,w in adj[b['id']])
occ=collections.defaultdict(list)
for b in bands: occ[b['s'],b['r']].append(b)
fits=lambda b,k,ex=():all(b['x0']>o['x1'] or b['x1']<o['x0'] for o in occ[k] if o is not b and o not in ex)
tot=sum(map(cost,bands))/2;print('cost0',tot)
IT=400000;best=tot
for it in range(IT):
  T=6*(1-it/IT)**2+.02
  s=random.choices(SC,weights=[rows[s] for s in SC])[0]
  if random.random()<.35:
    i,j=random.sample(range(rows[s]),2) if rows[s]>1 else (0,0)
    if i==j: continue
    G=occ[s,i]+occ[s,j]; c0=sum(map(cost,G))
    for b in occ[s,i]: b['r']=j
    for b in occ[s,j]: b['r']=i
    c1=sum(map(cost,G))
    if c1<=c0 or random.random()<math.exp((c0-c1)/T): occ[s,i],occ[s,j]=occ[s,j],occ[s,i]
    else:
      for b in occ[s,i]: b['r']=i
      for b in occ[s,j]: b['r']=j
  else:
    b=random.choice([x for x in bands if x['s']==s]) if it%1 else random.choice(bands); s=b['s']; j=random.randrange(rows[s]); i=b['r']
    if i==j: continue
    cl=[o for o in occ[s,j] if not(b['x0']>o['x1'] or b['x1']<o['x0'])]
    if any(not fits(o,(s,i),(b,)) for o in cl): continue
    G=[b]+cl;c0=sum(map(cost,G)); b['r']=j
    for o in cl:o['r']=i
    c1=sum(map(cost,G))
    if c1<=c0 or random.random()<math.exp((c0-c1)/T):
      occ[s,i].remove(b);occ[s,j].append(b)
      for o in cl: occ[s,j].remove(o);occ[s,i].append(o)
    else:
      b['r']=i
      for o in cl:o['r']=j
print('cost1',sum(map(cost,bands))/2)
for b in bands: 
  for k in('x0','x1'): b.pop(k)
  b['A'].sort(key=lambda a:a[0])
  if not b['T']: b.pop('T')
LEFT=[]
for ln in open('data/left-out.txt',encoding='utf8'):
  q=[x.strip() for x in ln.split('|')]; LEFT.append([q[0],q[1],q[2],int(q[3]),q[4]])
import credits
credits.run(bands,NOW)
# an album leaves the review queue once it has a row in credit-sources.csv
if os.path.exists('data/review-queue.json'):
  import csv
  with open('data/credit-sources.csv',encoding='utf8',newline='') as h: logged={(r['band'],r['year'],r['album']) for r in csv.DictReader(h)}
  q=json.load(open('data/review-queue.json',encoding='utf8')); left=[x for x in q if (x['band'],x['year'],x['album']) not in logged]
  if len(left)<len(q):
    with open('data/review-queue.json','w',encoding='utf8') as h: json.dump(left,h,ensure_ascii=False,indent=1)
print(collections.Counter(b['why'] for b in bands),collections.Counter(b['ok'] for b in bands),[ (s,sum(b['ok']==0 for b in bands if b['s']==s),sum(b['s']==s for b in bands)) for s in SC])
# ---- listening links: b['ln'] is {album number: [Apple Music ID, Spotify ID]}
if os.path.exists('data/album-links.csv'):
  import csv
  with open('data/album-links.csv',encoding='utf8',newline='') as h: LN={(r['band'],r['year'],r['album']):[r['apple'],r['spotify']] for r in csv.DictReader(h) if r['apple'] or r['spotify']}
  for b in bands: b['ln']={i:LN[k] for i,a in enumerate(b['A']) if (k:=(b['id'],str(a[0]),a[1])) in LN}
os.makedirs('build',exist_ok=True)
json.dump(dict(rows=rows,bands=bands,left=LEFT),open('build/data.json','w',encoding='utf8'),ensure_ascii=False,separators=(',',':'))
iso=[b['n'] for b in bands if not adj[b['id']]];print('isolated',iso)
print(collections.Counter({p:len({t[0] for t in v}) for p,v in P.items()}).most_common(16))

# ---- the page: data inlined into the template
d=open('build/data.json',encoding='utf8').read().replace('</','<\\/')
open('index.html','w',encoding='utf8').write(open('src/page.html',encoding='utf8').read().replace('/*DATA*/',d))

# ---- readable export for reuse
ROLE=dict(v='vocals',g='guitar',b='bass',k='keyboards',d='drums',p='percussion',s='saxophone or woodwind',f='flute or recorder',n='violin',c='cello',t='brass',w='lyrics',e='electronics',x='other')
STATUS={0:'unchecked',1:'lineups and albums checked against published sources',2:'albums checked, dated lineups unconfirmed',3:'reviewed by a second AI model (Gemini)',4:'reviewed by a second AI model (ChatGPT)',5:'lineups checked against published sources, albums reviewed by a second AI model'}
who=lambda q:dict(name=q[0],roles=[ROLE[c] for c in q[1]],**({'touring_or_session':True} if len(q)>2 and q[2] else {}))
def album(b,a):
  o=dict(title=a[1],year=a[0],type={0:'studio',1:'live',2:'archival'}[a[2] if len(a)>2 else 0])
  k=next(((x or '',y or '') for i,(x,y) in b.get('ln',{}).items() if b['A'][int(i)] is a),('',''))
  if any(k): o['links']={**({'apple_music':'https://music.apple.com/album/'+k[0]} if k[0] else {}),**({'spotify':'https://open.spotify.com/album/'+k[1]} if k[1] else {})}
  if len(a)>3:
    band=[] if a[3]<0 else [q for q in b['L'][a[3]]['m'] if q[0] not in a[5]]
    o['performers']=[who(q) for q in band+a[4]]; o['performers_checked']=len(a)>6
  return o
out=dict(title='Prog rock family tree',license='CC BY 4.0',credit='Benjamin J. Guerrero',notes='Dates are decimal years and approximate. end null means ongoing. Albums without performers have not been researched for guests.',
 bands=[dict(id=b['id'],name=b['n'],scene=b['s'],country=b['c'],status=STATUS[b['ok']],summary=b['b'],
  lineups=[dict(start=l['a'],end=None if l['z']>=NOW else l['z'],members=[who(q) for q in l['m']]) for l in b['L']],
  albums=[album(b,a) for a in b['A']],
  tours=[dict(start=t[0],end=t[1],players=[who(q) for q in t[2]],note=t[3]) for t in b.get('T',[])]) for b in bands])
json.dump(out,open('data/prog-family-tree.json','w',encoding='utf8'),ensure_ascii=False,indent=1)

# ---- keep the README counts current
al=[a for b in bands for a in b['A']]; cr=[a for a in al if len(a)>3]
t=f"""<!-- counts -->
| What | Checked against a published source | Total |
|---|---|---|
| Band lineups | {sum(b['ok'] in (1,5) for b in bands)} | {len(bands)} |
| Performer credits | {sum(len(a)>6 for a in cr)} albums | {len(cr)} albums that have credits |

Another {len(al)-len(cr):,} albums are listed without performer credits.
<!-- /counts -->"""
r=open('README.md',encoding='utf8').read(); r=re.sub(r'(?s)<!-- counts -->.*<!-- /counts -->',lambda m:t,r)
open('README.md','w',encoding='utf8').write(r)
