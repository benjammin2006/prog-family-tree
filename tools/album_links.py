"""Find Apple Music and Spotify links for albums and save them in data/album-links.csv.

  python3 tools/album_links.py            look up albums that have no row yet
  python3 tools/album_links.py --all      look every album up again
  python3 tools/album_links.py check      confirm the file agrees with the data

Apple's public search gives each artist's catalogue. Wikidata gives Spotify IDs, and Spotify's own
title for each one is checked. Neither needs an account. A link is kept only when the artist and
title fit; an uncertain match is left out, and the page offers a search instead. Rows marked
"by hand" in the last column are never changed.

Run python3 src/build.py first. Replies are saved in build/links/, so a stopped run picks up again.
"""
import collections,csv,difflib,hashlib,json,os,re,subprocess,sys,time,unicodedata,urllib.parse
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FILE=os.path.join(ROOT,'data','album-links.csv'); CACHE=os.path.join(ROOT,'build','links')
COLS=['band','year','album','apple','spotify','apple_title','spotify_title','note']
GAP={'itunes.apple.com':3.2,'query.wikidata.org':3,'open.spotify.com':1.2}; last=collections.Counter()
def get(url):
  """Fetch and keep a reply. Returns '' for a missing page."""
  f=os.path.join(CACHE,hashlib.sha1(url.encode()).hexdigest()[:20]+'.txt')
  if os.path.exists(f): return open(f,encoding='utf8').read()
  h=urllib.parse.urlparse(url).netloc
  for i in range(5):
    time.sleep(max(0,last[h]+GAP[h]-time.time()))
    p=subprocess.run(['curl','-sL','-m','60','-w','\n%{http_code}','-A','album-link-finder/1.0','--',url],capture_output=True,text=True); last[h]=time.time()
    body,_,code=p.stdout.rpartition('\n')
    if code=='200' or code=='404':
      os.makedirs(CACHE,exist_ok=True); body=body if code=='200' else ''; open(f,'w',encoding='utf8').write(body); return body
    if code=='500' and i and h=='open.spotify.com': return ''   # some artist pages are simply broken
    print(f'{h} answered {code}, waiting',flush=True); time.sleep(20*(i+1))   # busy or rate limited: back off
  raise SystemExit(f'{h} keeps answering {code}; run again later to carry on')
def norm(s):
  s=unicodedata.normalize('NFKD',s.lower()); s=''.join(c for c in s if not unicodedata.combining(c)).replace('ø','o').replace('æ','ae').replace('ß','ss').replace('&',' and ')
  s=re.sub(r"[’'`´.]",'',s); w=re.sub(r'[^\w]+',' ',s).replace('_',' ').split()
  num=dict(ii='2',iii='3',iv='4',vi='6',vii='7',viii='8',part='pt',volume='vol',one='1',two='2',three='3')
  return ' '.join(num.get(x,x) for x in w)
EXTRA=r'\s*[\(\[]([^()\[\]]*)[\)\]]'
BAD=r'\b(live|demos?|instrumental|karaoke|tribute|single|ep|sampler|highlights|selections|excerpts|sessions?|outtakes|re-?recorded|interview|commentary|cover|bbc|in concert)\b'
OKAY=r"remaster|edition|deluxe|expanded|version|anniversary|bonus|mix|feat\.|mono|stereo|original|reissue|\b(19|20)\d\d\b"
def fit(want,got):
  """0 means not the same album. Higher is a plainer edition: 4 exact, 3 remaster, 2 other edition."""
  if norm(want)==norm(got): return 4
  tail=' '.join(re.findall(EXTRA,got)); base=re.sub(EXTRA,'',got)
  m=re.search(r'\s[-–:]\s*([^-–:]*(?:'+OKAY+r')[^-–:]*)$',base,re.I)
  if m: tail+=' '+m[1]; base=base[:m.start()]
  if re.search(BAD,tail+' '+(re.search(r' - (single|ep|live)$',base,re.I) or [''])[0],re.I) and not re.search(BAD,want,re.I): return 0
  a,b=norm(want),norm(base); a2=norm(re.sub(EXTRA,'',want))
  same=b and (a==b or a2==b or re.sub(r'^(the|a) ','',a)==re.sub(r'^(the|a) ','',b))
  # allow a small spelling slip, but never a different number
  if not same: same=len(a)>7 and difflib.SequenceMatcher(None,a,b).ratio()>.9 and re.findall(r'\d+',a)==re.findall(r'\d+',b)
  if not same: return 0
  if not tail: return 4
  if not re.search(OKAY,tail,re.I): return 1
  return 3 if re.search('remaster',tail,re.I) and not re.search('deluxe|expanded|bonus|anniversary',tail,re.I) else 2
def names(b): return [n for n in dict.fromkeys(re.sub(r' (band|group)$|\s*\([^)]*\)','',x.strip()) for x in b['n'].split(' / ')) if n]
def by(b,artist):
  # the whole name, or one of several credited together; "Caravan Palace" is not Caravan
  t=lambda s:re.sub(r'^the | (band|group)$','',norm(s)); N={t(n) for n in names(b)}
  return t(artist) in N or any(t(x) in N for x in re.split(r'\s*(?:[,/&+]|\band\b|\bwith\b|\bfeat\.?|\bfeaturing\b)\s*',artist,flags=re.I))
def years(b):
  c=collections.Counter(norm(a[1]) for a in b['A']); return {id(a) for a in b['A'] if c[norm(a[1])]>1}
itunes=lambda path,**q:json.loads(get(f'https://itunes.apple.com/{path}?'+urllib.parse.urlencode({**q,'country':'US'})) or '{"results":[]}')['results']
def choose(a,R,twin):
  best=None
  for x in R:
    s=fit(a[1],x['collectionName']); y=int(x.get('releaseDate','0')[:4] or 0)
    if not s or y and y<a[0]-1 or twin and abs(y-a[0])>1: continue
    q=(s,-abs(y-a[0]),x.get('trackCount',0))
    if best is None or q>best[0]: best=(q,x)
  return best and best[1]
def apple(b,todo):
  """Albums from the artist's own catalogue first, then a search for each one still missing."""
  found={}; twins=years(b)
  for n in names(b):
    A=[x for x in itunes('search',term=n,entity='musicArtist',limit=25) if re.sub('^the ','',norm(x['artistName']))==re.sub('^the ','',norm(n))]
    best={}
    for x in A[:4]:
      R=[r for r in itunes('lookup',id=x['artistId'],entity='album',limit=200) if r.get('wrapperType')=='collection']
      got={i:c for i,a in enumerate(b['A']) if (c:=choose(a,R,id(a) in twins))}
      # several artists can share a name: keep the one whose catalogue fits best
      if len(got)>len(best): best=got
    for i,c in best.items(): found.setdefault(i,c)
  for i in todo:
    if i in found: continue
    a=b['A'][i]; R=[x for x in itunes('search',term=f'{names(b)[0]} {a[1]}',entity='album',limit=25) if by(b,x.get('artistName',''))]
    if c:=choose(a,R,id(a) in twins): found[i]=c
  return {i:(str(c['collectionId']),c['collectionName']) for i,c in found.items()}
def wikidata(bands):
  """Every album Wikidata links to these artists that has a Spotify or Apple ID."""
  D=collections.defaultdict(dict); N=list(dict.fromkeys(n for b in bands for n in names(b)))
  for i in range(0,len(N),20):
    V=' '.join(json.dumps(n,ensure_ascii=False)+'@'+l for n in N[i:i+20] for l in('en','mul'))
    for prop,key in(('P2205','spotify'),('P2281','apple')):
      q=f'SELECT DISTINCT ?name ?album ?t ?d ?x WHERE {{ VALUES ?name {{{V}}} ?p rdfs:label ?name. ?album wdt:P175 ?p; wdt:{prop} ?x. OPTIONAL{{?album rdfs:label ?t FILTER(lang(?t) IN ("en","mul","it","de","fr","sv"))}} OPTIONAL{{?album wdt:P577 ?d}} }}'
      for r in json.loads(get('https://query.wikidata.org/sparql?format=json&query='+urllib.parse.quote(q)))['results']['bindings']:
        z=D[r['name']['value']].setdefault((r['album']['value'],key,r['x']['value']),dict(t=set(),y=set()))
        if 't' in r: z['t'].add(r['t']['value'])
        if 'd' in r and r['d']['value'][:4].isdigit(): z['y'].add(int(r['d']['value'][:4]))
  return D
def spotify(b,D):
  found={}
  for i,a in enumerate(b['A']):
    C=[]
    for n in names(b):
      for (_,key,x),z in D.get(n,{}).items():
        if key!='spotify' or not re.fullmatch(r'\w{22}',x) or not any(fit(a[1],t) for t in z['t']) or not any(abs(y-a[0])<=1 for y in z['y']): continue
        r=get('https://open.spotify.com/oembed?url=https://open.spotify.com/album/'+x)
        if r and (s:=fit(a[1],json.loads(r)['title'])): C.append((s,x,json.loads(r)['title']))
    if C: s,x,t=max(C); found[i]=(x,t)
  return found
def read():
  if not os.path.exists(FILE): return {}
  with open(FILE,encoding='utf8',newline='') as h: return {(r['band'],r['year'],r['album']):r for r in csv.DictReader(h)}
def check(bands,rows):
  known={(b['id'],str(a[0]),a[1]) for b in bands for a in b['A']}; bad=[f'not an album on the map: {k}' for k in rows if k not in known]
  for c,p in(('apple',r'\d{5,12}'),('spotify',r'\w{22}')):
    seen=collections.Counter(r[c] for r in rows.values() if r[c]); bad+=[f'{c} link used for more than one album: {x}' for x,n in seen.items() if n>1]+[f'bad {c} ID: {r[c]}' for r in rows.values() if r[c] and not re.fullmatch(p,r[c])]
  return bad
def main(arg):
  bands=json.load(open(os.path.join(ROOT,'build','data.json'),encoding='utf8'))['bands']; rows=read()
  if arg=='check':
    bad=check(bands,rows); print('\n'.join(bad) if bad else f'{len(rows)} link rows agree with the data'); sys.exit(bool(bad))
  key=lambda b,a:(b['id'],str(a[0]),a[1]); need=lambda k:k not in rows or arg=='--all' and rows[k]['note']!='by hand'
  D=wikidata([b for b in bands if any(need(key(b,a)) for a in b['A'])])
  for j,b in enumerate(bands,1):
    todo=[i for i,a in enumerate(b['A']) if need(key(b,a))]
    if not todo: continue
    A=apple(b,todo); S=spotify(b,D)
    for i in todo:
      a=b['A'][i]; o=rows.get(key(b,a),{}); x,y=A.get(i,('','')),S.get(i) or (o.get('spotify',''),o.get('spotify_title','')); rows[key(b,a)]=dict(zip(COLS,[*key(b,a),x[0],y[0],x[1],y[1],'']))
    print(f"{j}/{len(bands)} {b['n']}: {sum(i in A for i in todo)} Apple, {sum(i in S for i in todo)} Spotify of {len(todo)}",flush=True)
  write(bands,rows); R=rows.values(); print(len(rows),'albums:',sum(bool(r['apple']) for r in R),'Apple Music,',sum(bool(r['spotify']) for r in R),'Spotify')
def write(bands,rows):
  key=lambda b,a:(b['id'],str(a[0]),a[1])
  # one link can't be two albums, so drop both rather than guess
  for c in('apple','spotify'):
    seen=collections.Counter(r[c] for r in rows.values() if r[c])
    for r in rows.values():
      if seen[r[c]]>1 and r['note']!='by hand': r[c]=r[c+'_title']=''
  with open(FILE,'w',encoding='utf8',newline='') as h:
    w=csv.DictWriter(h,COLS,lineterminator='\n'); w.writeheader(); w.writerows(rows[k] for b in bands for a in b['A'] if (k:=key(b,a)) in rows)

if __name__=='__main__': main(sys.argv[1] if len(sys.argv)>1 else '')
