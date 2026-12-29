"""Find each album's Wikipedia page and save its performer section. No AI involved.

  python3 tools/verify/fetch.py 80          the next 80 albums from tools/next_albums.py's order
  python3 tools/verify/fetch.py --checked   albums already marked checked, as an answer key

Writes one file per album to build/verify/pages/. A page counts only if its title, artist and
year all fit the album. Pages are saved with their revision number, so a source link always
shows the text that was read.
"""
import html,json,os,re,ssl,sys,time,unicodedata,urllib.error,urllib.parse,urllib.request
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
from common import ROOT,OUT,albums,slug,save,load
# python.org builds of Python on a Mac ship without certificates, so use the system's
CTX=ssl.create_default_context()
if not CTX.get_ca_certs() and os.path.exists('/etc/ssl/cert.pem'): CTX.load_verify_locations('/etc/ssl/cert.pem')
UA='album-credits-checker/1.0 (python-urllib)'
HEAD=re.compile(r'personnel|credits|line-?up|musicians|performers|band members|players|formazione|musicisti|besetzung|mitwirkende|musiker|musiciens|formation|personnel|crédits',re.I)
SKIP=re.compile(r'track|chart|certif|reference|note|critic|recep|link|brani|tracce|titel|pistes|titres',re.I)
LANG={'Italy':['it'],'Germany':['de'],'France':['fr'],'Belgium':['fr'],'Switzerland':['de','fr']}
def norm(s):
  s=unicodedata.normalize('NFKD',s.lower()); s=''.join(c for c in s if not unicodedata.combining(c))
  return re.sub(r'[^a-z0-9]+',' ',s.replace('&',' and ').replace('ø','o')).strip()
GAP=4; last=[0]
def api(lang,**q):
  # one request at a time, spaced out, and wait as long as Wikipedia asks
  time.sleep(max(0,last[0]+GAP-time.time())); last[0]=time.time()
  q.update(format='json',formatversion='2',maxlag='5')
  r=urllib.request.Request(f'https://{lang}.wikipedia.org/w/api.php?'+urllib.parse.urlencode(q),headers={'User-Agent':UA})
  for i in range(5):
    try:
      d=json.load(urllib.request.urlopen(r,timeout=30,context=CTX))
      if 'error' not in d: return d
      wait=5
    except urllib.error.HTTPError as e:
      if e.code not in(429,503): raise
      wait=int(e.headers.get('Retry-After') or 20)+1
    except (urllib.error.URLError,TimeoutError) as e:
      if isinstance(getattr(e,'reason',None),ssl.SSLError): raise
      wait=3
    time.sleep(min(wait*(1+i/2),120)); last[0]=time.time()
  raise RuntimeError(f'{lang}.wikipedia.org kept refusing')
def clean(t):
  t=re.sub(r'<!--.*?-->','',t,flags=re.S); t=re.sub(r'<ref[^>/]*/>|<ref.*?</ref>','',t,flags=re.S)
  t=re.sub(r'\[\[(?:File|Image|Datei|Fichier):[^\]]*\]\]','',t)
  t=re.sub(r'\[\[(?:[^\]|]*\|)?([^\]]*)\]\]',r'\1',t)
  for _ in range(4):
    # keep the words inside list and formatting templates, drop the rest
    t=re.sub(r'\{\{\s*(?:nowrap|small|ubl|unbulleted list|plainlist|flatlist|hlist|lang\|\w+|interlanguage link|ill)\s*\|([^{}]*)\}\}',lambda m:m[1].replace('|','\n'),t,flags=re.I)
    t=re.sub(r'\{\{[^{}]*\}\}','',t)
  t=re.sub(r"'{2,}|</?[a-z][^>]*>",'',t,flags=re.I); t=html.unescape(t).replace('\xa0',' ')
  return re.sub(r'\n{3,}','\n\n',t).strip()
def field(t,*names):
  for n in names:
    m=re.search(r'\n\s*\|\s*'+n+r'\s*=(.*?)(?=\n\s*\||\n\}\})',t,re.S|re.I)
    if m and m[1].strip():
      # date templates carry the date as bare numbers
      s=re.sub(r'\{\{\s*(?:start date|release date|date)[^|}]*\|([^}]*)\}\}',lambda k:k[1].replace('|',' '),m[1],flags=re.I)
      return clean(s).replace('\n',' ')[:300]
  return ''
def section(t):
  H=[(m.start(),m.end(),len(m[1]),clean(m[2])) for m in re.finditer(r'^(={2,5})\s*(.*?)\s*\1\s*$',t,re.M)]; out=[]; end=0
  for i,(a,b,lv,h) in enumerate(H):
    if a<end or not HEAD.search(h) or SKIP.search(h): continue
    end=next((x[0] for x in H[i+1:] if x[2]<=lv),len(t))
    out.append(re.sub(r'^=+\s*(.*?)\s*=+$',r'[\1]',clean(t[a:end]),flags=re.M))
  return '\n\n'.join(out)
def bonus(t):
  """Song titles the page lists only under a bonus, reissue or special-edition heading,
  and how many tracks the album had without them."""
  extra=[]; plain=[]; on=False; WORD=r'bonus|re-?issue|remaster|edition|expanded|deluxe|anniversary'
  for ln in re.sub(r'<ref[^>/]*/>|<ref.*?</ref>','',t,flags=re.S).split('\n'):
    box=re.match(r'\s*\{\{\s*track ?listing',ln,re.I)
    if box or re.match(r"\s*(==|;|'{2,3}|\|\s*(headline|extra_headline))",ln,re.I): on=bool(re.search(WORD,ln,re.I)) or bool(box and on)
    m=re.match(r'\s*\|\s*title\d+\s*=\s*(.+)',ln) or re.match(r'\s*(?:#|\d+\.)\s*["“](.+?)["”]',ln)
    if m: (extra if on or re.search('bonus',ln,re.I) else plain).append(norm(clean(m[1])))
  return [x for x in dict.fromkeys(extra) if x and x not in plain],len(plain)
def pick(b,a,pages):
  T=norm(a[1]); N=norm(b['n']); best=None
  for p in pages:
    t=p['revisions'][0]['slots']['main']['content']
    if '(disambiguation)' in p['title'] or not re.search(r'\{\{\s*(infobox (album|musikalbum|musique)|album\b)',t,re.I): continue
    P=norm(re.sub(r'\s*\([^)]*\)\s*$','',p['title'])); K=norm(field(t,'name','titolo','titre','titel') or p['title'])
    if T not in(P,K) and not (len(T)>6 and (P.startswith(T+' ') or T.startswith(P+' ') and len(P)>6)): continue
    who=norm(field(t,'artist','artista','artiste','musiker','künstler')+' '+p['title'])
    core=[w for w in N.split() if w not in('the','and','band','group')]
    if not all(w in who.split() for w in core): continue
    ys={int(y) for y in re.findall(r'\b(?:19|20)\d\d\b',field(t,'released','anno','data','sorti','veröffentlichung[^=]*','released?'))}
    if ys and not any(abs(y-a[0])<=1 for y in ys) or not ys and str(a[0]) not in t: continue
    s=section(t); q=(T in(P,K),bool(s),len(s))
    if best is None or q>best[0]: best=(q,p,t,s)
  return best
def titles(b,a):
  # "Steve Hackett band" on the map is plain "Steve Hackett" in Wikipedia's titles
  t=a[1]; n=re.sub(r' band$','',b['n']); return [t,f'{t} (album)',f'{t} ({n} album)',f'{t} ({a[0]} album)']
def found(lang,b,a,pages):
  got=pick(b,a,pages)
  if not got: return None
  _,p,t,s=got; rev=p['revisions'][0]['revid']
  # keep the whole page, so a change to these rules doesn't mean asking Wikipedia again
  os.makedirs(os.path.join(OUT,'raw'),exist_ok=True); open(os.path.join(OUT,'raw',slug(b,a)+'.txt'),'w',encoding='utf8').write(t)
  return dict(status='ok' if s else 'no_section',title=p['title'],lang=lang,rev=rev,source=f'https://{lang}.wikipedia.org/wiki/'+urllib.parse.quote(p['title'].replace(' ','_'),safe="/:(),'!"),
    permalink=f'https://{lang}.wikipedia.org/w/index.php?oldid={rev}',recorded=field(t,'recorded','registrato','aufnahmejahr','enregistré'),released=field(t,'released','anno','sorti','veröffentlichung[^=]*'),bonus=bonus(t),text=s)
def query(lang,**q):
  """One query, following continuation until every page's text has arrived."""
  P={}; q.update(action='query',prop='revisions',rvprop='ids|content',rvslots='main'); more={}
  while 1:
    d=api(lang,**q,**more)
    for p in d.get('query',{}).get('pages',[]):
      if p.get('revisions'): P[p['title']]=p
    # batchcomplete means these pages are whole; going on would fetch more search results
    if d.get('batchcomplete') or 'continue' not in d: return list(P.values())
    more=d['continue']
def run(todo):
  """Guess page titles for 12 albums per request, then search one by one for the rest."""
  path=lambda b,a:os.path.join(OUT,'pages',slug(b,a)+'.json')
  new=[z for z in todo if not os.path.exists(path(*z))]; best={}
  def better(k,x):
    if x and (k not in best or best[k]['status']!='ok' and x['status']=='ok'): best[k]=x
  def finish(z):
    b,a=z; save(path(b,a),{**dict(band=b['id'],year=str(a[0]),album=a[1],status='no_page'),**best.get(slug(b,a),{})})
  langs={'en':new}
  for z in new:
    for l in LANG.get(z[0]['c'],[]): langs.setdefault(l,[]).append(z)
  ok=lambda z:best.get(slug(*z),{}).get('status')=='ok'
  for lang,Z in langs.items():
    Z=[z for z in Z if not ok(z)]
    for i in range(0,len(Z),12):
      g=Z[i:i+12]; T=list(dict.fromkeys(t for z in g for t in titles(*z) if not re.search(r'[\[\]{}|#<>]',t)))
      pages=query(lang,titles='|'.join(T),redirects='1')
      for z in g:
        better(slug(*z),found(lang,*z,pages))
        if ok(z): finish(z)
  for z in new:
    if ok(z): continue
    for lang in ['en']+LANG.get(z[0]['c'],[]):
      better(slug(*z),found(lang,*z,query(lang,generator='search',gsrsearch=f'{z[1][1]} {z[0]["n"]} album',gsrlimit='6')))
      if ok(z): break
    finish(z)
  return [load(path(*z)) for z in todo]
if __name__=='__main__':
  arg=sys.argv[1] if len(sys.argv)>1 else '80'
  R=run(albums(checked=True) if arg=='--checked' else albums()[:int(arg)])
  c={}
  for r in R: c[r['status']]=c.get(r['status'],0)+1
  print(len(R),'albums:',c)
