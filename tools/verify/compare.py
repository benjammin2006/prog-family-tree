"""Compare what the readers found with each other, with the page, and with the map.

  python3 tools/verify/compare.py            sort every album both readers have read
  python3 tools/verify/compare.py --checked  score the readers against the answer key

An album is settled only when two readers agree and every name and quote is on the page.
Everything else goes to data/review-queue.json with the reason, for a person or Claude.
"""
import collections,difflib,os,re,sys,unicodedata
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
from common import OUT,albums,bands,slug,save,load
from album_performers import perf
READERS=('codex','gemini')
def norm(s):
  s=unicodedata.normalize('NFKD',s.lower()); s=''.join(c for c in s if not unicodedata.combining(c))
  for a,b in(('ø','o'),('æ','ae'),('ł','l'),('ß','ss'),('đ','d')): s=s.replace(a,b)
  return re.sub(r'[^a-z0-9]+',' ',re.sub(r"[’'`´]",'',s)).strip()
SHORT=[set(x.split()) for x in('robert rob bob bobby robbie','william bill billy will','richard rick dick richie','michael mike mick','david dave','christopher chris','anthony tony','andrew andy','stephen steven steve','james jim jimmy','john johnny jon','jonathan jon','thomas tom tommy','peter pete','philip phil phillip','geoffrey geoff jeffrey jeff','nicholas nick nic','edward ed eddie ted','kenneth ken kenny','ronald ron ronnie','gregory greg','daniel dan danny','joseph joe','raymond ray','matthew matt','timothy tim','patrick pat','charles charlie chas','donald don','alan allan allen al','frederick fred','benjamin ben','samuel sam','theodore ted','gerald gerry jerry','lawrence larry laurie','martin marty','douglas doug','vincent vince vinnie','leonard len lenny','terence terry','barrington barry','graeme graham','ian iain','marc mark','derek del')]
def same(x,y):
  """Could these be two spellings of one person? Used only among people already tied to the band."""
  x,y=norm(x).split(),norm(y).split()
  if x==y: return True
  if not x or not y or x[-1]!=y[-1]: return difflib.SequenceMatcher(None,' '.join(x),' '.join(y)).ratio()>.9
  a,b=x[0],y[0]
  return a==b or any(a in s and b in s for s in SHORT) or (len(a)==1 or len(b)==1) and a[0]==b[0]
def quoted(name,quote,text):
  """Is the quote on the page? Skipped words are fine only within the person's own line."""
  q=norm(quote)
  if not q: return False
  if f' {q} ' in ' '+norm(text)+' ': return True
  for ln in text.split('\n'):
    w=set(norm(ln).split())
    if f' {norm(name)} ' in ' '+norm(ln)+' ' and sum(x in w for x in q.split())>=.9*len(q.split()): return True
  return False
def reissue(name,page):
  """Does the page tie this person only to bonus tracks or a later edition?"""
  extra,count=page.get('bonus') or ([],0)
  L=[ln for ln in page['text'].split('\n') if f' {norm(name)} ' in ' '+norm(ln)+' ']
  def late(ln):
    if re.search(r'bonus|re-?issue|remaster|\bedition\b|original release|\bdemos?\b|outtake',ln,re.I): return True
    songs=[norm(x) for x in re.findall(r'["“](.+?)["”]',ln)]
    if songs: return all(x in extra for x in songs)
    m=re.search(r'\b(?:tracks?|on)\s+(\d+(?:[\s,–&-]+(?:and\s+)?\d+)*)',ln)
    return bool(extra and count and m and min(map(int,re.findall(r'\d+',m[1])))>count)
  return bool(L) and all(map(late,L))
class Map:
  def __init__(s):
    s.where=collections.defaultdict(set)
    for b in bands():
      for l in b['L']:
        for m in l['m']: s.where[m[0]].add(b['id'])
      for a in b['A']:
        for m in (a[4] if len(a)>4 else []): s.where[m[0]].add(b['id'])
      for t in b.get('T',[]):
        for m in t[2]: s.where[m[0]].add(b['id'])
    s.by=collections.defaultdict(set)
    for n in s.where: s.by[norm(re.sub(r'\s*\([^)]*\)$','',n))].add(n)
  def find(s,name,b,entry):
    """Returns (name to use, 'here' | 'elsewhere' | 'new' | 'unclear')."""
    local=[n for n in s.where if n in entry]; band=[n for n,w in s.where.items() if b['id'] in w and n not in entry]
    for pool in(local,band):
      h=[n for n in pool if same(re.sub(r'\s*\([^)]*\)$','',n),name)]
      ex=[n for n in h if norm(re.sub(r'\s*\([^)]*\)$','',n))==norm(name)]
      if len(ex)==1: return ex[0],'here'
      if len(h)==1: return h[0],'here'
      if h: return name,'unclear'
    if s.by.get(norm(name)): return sorted(s.by[norm(name)])[0],'elsewhere'
    if len(norm(name).split())<2: return name,'unclear'
    near=[n for n in s.where if same(n,name)]
    return (name,'unclear') if near else (name,'new')
def lineup(b,a):
  y=a[0]+.5; return min(b['L'],key=lambda l:0 if l['a']<=y<l['z'] else min(abs(l['a']-y),abs(l['z']-y)))
def judge(M,b,a,page,R):
  """What two readers and the page say about one album."""
  P=perf(b,a); entry=dict(P if P is not None else [(m[0],m[1]) for m in lineup(b,a)['m']]); why=[]; T=' '+norm(page['text'])+' '; seen=[]
  for who in READERS:
    S={}
    for p in R[who]['people']:
      n=norm(p['name'])
      if f' {n} ' not in T: why.append(f"{who} gave {p['name']}, which is not on the page"); continue
      if not quoted(p['name'],p['quote'],page['text']): why.append(f"{who}'s quote for {p['name']} is not on the page"); continue
      use,kind=M.find(p['name'],b,entry)
      if use in S: S[use]['roles']=''.join(dict.fromkeys(S[use]['roles']+p['roles']))
      else: S[use]=dict(p,kind=kind)
    seen.append(S)
  x,y=seen
  for n in x.keys()^y.keys(): why.append(f"only {READERS[0] if n in x else READERS[1]} lists {n}")
  both={n:x[n] for n in x if n in y}; roles={}
  if not both: why.append('no performers found')
  for n in both:
    r=''.join(c for c in x[n]['roles'] if c in y[n]['roles']); roles[n]=r
    if not r: why.append(f"readers disagree on what {n} played: {x[n]['roles']} or {y[n]['roles']}")
  add=[n for n in both if n not in entry]; gone=[n for n in entry if n not in both and entry[n]!='w'] # readers skip lyricists
  for n in add:
    if both[n]['kind']=='elsewhere': why.append(f"{n} is on the map with {', '.join(sorted(M.where[n]))}: same person?")
    if both[n]['kind']=='unclear': why.append(f"{n} looks like a name already on the map")
  for n in gone: why.append(f"{n} is on the map but not credited on the page")
  member={m[0] for l in b['L'] for m in l['m']}
  for n in add:
    if n in member: why.append(f"{n} was in the band at another time: did they play on this album?")
    if n in both and reissue(both[n]['name'],page): why.append(f"{n} may only be on bonus tracks or a later edition")
  # a guest can gain a role when both readers see it, but losing one needs a look;
  # a member's roles describe the band, not the album, so they are left alone
  fix=[]
  for n in both:
    if n not in entry or n in member or not roles[n] or set(roles[n])<=set(entry[n]): continue
    if set(entry[n])<=set(roles[n]): fix.append(n)
    else: why.append(f"{n} is down as {entry[n]}, but the page suggests {roles[n]}")
  return dict(band=b['id'],year=str(a[0]),album=a[1],source=page['source'],permalink=page['permalink'],recorded=page['recorded'],have=P is not None,
    entry=entry,people={n:roles[n] for n in both},quotes={n:both[n]['quote'] for n in both},add=add,gone=gone,fix=fix,why=why,
    result='review' if why else 'corrected' if add or fix or P is None else 'ok')
def run(Z):
  M=Map(); J=[]
  for b,a in Z:
    k=slug(b,a); F=[os.path.join(OUT,d,k+'.json') for d in('pages',)+READERS]
    if not all(map(os.path.exists,F)): continue
    page,*R=map(load,F)
    if any(r['rev']!=page.get('rev') for r in R): continue
    J.append(((b,a),judge(M,b,a,page,dict(zip(READERS,R)))))
  return J
if __name__=='__main__':
  ck='--checked' in sys.argv; J=run(albums(checked=ck)); c=collections.Counter(j['result'] for _,j in J); print(len(J),'albums compared:',dict(c))
  why=collections.Counter(re.sub(r'^(only \w+ lists|readers disagree|.*?(?=(is on the map|looks like|which is not|quote for))).*',lambda m:m[0][:14] if m[0].startswith(('only','readers')) else (m[2] or ''),w) for _,j in J for w in j['why']); print(dict(why))
  if ck:
    for who in READERS:
      tp=fp=fn=0
      for (b,a),j in J:
        S={Map_.find(p['name'],b,j['entry'])[0] for p in load(os.path.join(OUT,who,slug(b,a)+'.json'))['people']} if (Map_:=globals().setdefault('_m',Map())) else 0
        tp+=len(S&set(j['entry'])); fp+=len(S-set(j['entry'])); fn+=len({n for n,r in j['entry'].items() if r!='w'}-S)
      print(f'{who}: {tp} names match the key, {fp} extra, {fn} missing')
  for _,j in J:
    if j['result']!='ok': print(f"{j['result']:9} {j['band']} {j['album']} | +{j['add']} -{j['gone']} ~{j['fix']} | {'; '.join(j['why'])}")
