import re,collections
def run(bands,NOW):
  B={b['id']:b for b in bands}; b=None; n=0; seen=set()
  def one(x):
    nm,r=x.strip().rsplit('/',1); assert re.fullmatch('[vgbkdpsfnctwex]+',r),x; return [nm,r]
  for ln in open('data/credits.txt',encoding='utf8'):
    ln=ln.rstrip('\n')
    if not ln.strip() or ln[0]=='#': continue
    if ln[0]=='>': b=B[ln[1:].strip()]; continue
    q=ln.split('|'); t=q[0]; d=1900+float(q[1]); x=q[2].strip() if len(q)>2 else ''; v=int(len(q)>3 and q[3].strip()=='v')
    c=[a for a in b['A'] if a[1]==t] or [a for a in b['A'] if a[1].startswith(t) and (b['id'],a[0],a[1]) not in seen]
    assert c,(b['id'],t); a=c[0]; seen.add((b['id'],a[0],a[1]))
    assert -1.6<=d-a[0]-.5<=.6 or a[1].startswith(('All Our','Works','Tracks','Cherry','Enchanted')),(b['id'],a,d)
    if x[:1]=='=': li=-1; add=[one(z) for z in x[1:].split(',')]; rem=[]
    else:
      I=[i for i,l in enumerate(b['L']) if l['a']-1e-6<=d<l['z']]
      if not I: print('no lineup',b['id'],a,d); continue
      li=I[-1]; add=[one(z) for z in re.findall(r'(?:^| )\+(.+?/[a-z]+)(?= |$)',x)]; rem=re.findall(r'(?:^| )-(.+?)(?= [-+]|$)',x)
      M={m[0] for m in b['L'][li]['m']}
      for z in rem: assert z in M,(b['id'],a,z,M)
      for z in add: 
        if z[0] in M: print('already in lineup',b['id'],a[1],z)
      add=[z for z in add if z[0] not in M]
    while len(a)<3: a.append(0)
    a+= [li,add,rem]+([1] if v else []); n+=1
  g=[(z[0],b['id'],a[1]) for b in bands for a in b['A'] if len(a)>3 for z in a[4]]
  print('credited albums',n,'guest spots',len(g))
  # how far guest spots extend the tree
  P=collections.defaultdict(set)
  for b in bands:
    for l in b['L']:
      for m in l['m']: P[m[0]].add(b['id'])
  def comp(P):
    adj=collections.defaultdict(set)
    for s in P.values():
      for i in s: adj[i]|=s
    S=set();W=['crimson']
    while W:
      i=W.pop()
      if i in S: continue
      S.add(i);W+=adj[i]
    return S
  c1=comp(P)
  for p,i,_ in g: P[p].add(i)
  for b in bands:
    for t in b.get('T',[]):
      for m in t[2]: P[m[0]].add(b['id'])
  c2=comp(P); print('main tree',len(c1),'with guests',len(c2),'gained',c2-c1,'still out',[b['id'] for b in bands if b['id'] not in c2])
