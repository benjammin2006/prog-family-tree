"""Write settled albums into data/credits.txt and data/credit-sources.csv.

  python3 tools/verify/apply.py          show what would change
  python3 tools/verify/apply.py --write  change the files

Only albums compare.py marked ok or corrected are written. Existing entries keep their recording
date and style. An album with no entry yet needs a recording date from its page.
"""
import collections,csv,datetime,os,re,sys
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
from common import ROOT,OUT,QUEUE,albums,bands,load,queue,save,slug
from compare import run
CREDITS=os.path.join(ROOT,'data','credits.txt'); LOG=os.path.join(ROOT,'data','credit-sources.csv')
MON={m:i for i,ms in enumerate(('january jan gennaio januar janvier','february feb febbraio februar février','march mar marzo märz mars','april apr aprile avril','may maggio mai','june jun giugno juni juin','july jul luglio juli juillet','august aug agosto août','september sept sep settembre septembre','october oct ottobre oktober octobre','november nov novembre','december dec dicembre dezember décembre')) for m in ms.split()}
def recorded(s,year):
  """Middle of the recording dates in the page's infobox, as years since 1900, or None."""
  s=s.lower(); D=[]; ys=[(m.start(),int(m[0])) for m in re.finditer(r'\b(?:19|20)\d\d\b',s)]
  if not ys: return None
  for m in re.finditer(r'[a-zäéûà]+',s):
    if m[0] in MON: D.append(next((y for p,y in ys if p>m.start()),ys[-1][1])+(MON[m[0]]+.5)/12)
  if not D:
    if len({y for _,y in ys})>1 or ys[0][1]!=year-1 and ys[0][1]!=year: return None
    D=[ys[0][1]+.5 if ys[0][1]<year else year+.2]
  if max(D)-min(D)>1.2: return None
  d=(min(D)+max(D))/2
  return round(d-1900,2) if -1.5<=d-year-.5<=.55 else None
def entry(b,a,j,old):
  """The line for data/credits.txt, or None with a reason."""
  title=old.split('|')[0] if old else a[1]
  d=float(old.split('|')[1]) if old else recorded(j['recorded'],a[0])
  if d is None: return None,'no usable recording date on the page'
  if old and not j.get('add') and not j['fix']:   # nothing changed, so only mark it checked
    q=old.split('|'); return '|'.join((q+[''])[:3])+'|v',''
  when=old.split('|')[1] if old else f'{d:g}'
  P={n:r for n,r in j['people'].items()}
  for n,r in j['entry'].items():
    if n in P and n not in j['fix']: P[n]=r      # keep roles the page doesn't contradict
    if r=='w' and old: P.setdefault(n,r)         # readers skip lyricists, so leave them in
  if old and old.split('|')[2:3] and old.split('|')[2].strip().startswith('='):
    return f"{title}|{when}|="+', '.join(f'{n}/{r}' for n,r in P.items())+'|v',''
  L=[l for l in b['L'] if l['a']-1e-6<=d+1900<l['z']]
  if not L: return None,'no lineup on the map covers the recording date'
  M={m[0]:m[1] for m in L[-1]['m']}
  if any(re.search(r' [-+]',n) or n[0] in '+-' or ',' in n for n in P): return None,'a name the file format cannot hold'
  x=' '.join([f'+{n}/{r}' for n,r in P.items() if n not in M]+[f'-{n}' for n in M if n not in P and M[n]!='w'])
  return f"{title}|{when}|{x}|v",''
def lines_by_album(txt,B):
  """Find each album's line the same way src/credits.py does."""
  by={b['id']:b for b in B}; b=None; seen=set(); at={}; head={}
  for i,ln in enumerate(txt):
    if not ln.strip() or ln[0]=='#': continue
    if ln[0]=='>': b=by[ln[1:].strip()]; head[b['id']]=i; continue
    t=ln.split('|')[0]
    c=[a for a in b['A'] if a[1]==t] or [a for a in b['A'] if a[1].startswith(t) and (b['id'],a[0],a[1]) not in seen]
    k=(b['id'],c[0][0],c[0][1]); seen.add(k); at[k]=i
  return at,head
def summary(n): return f"{n['ok']} already right, {n['corrected']} corrected, {n['review']+n['no page']} need a look"
def main(write):
  J=run(albums()); B=bands(); txt=open(CREDITS,encoding='utf8').read().split('\n'); at,head=lines_by_album(txt,B)
  new=collections.defaultdict(list); log=[]; review=[]; today=datetime.date.today().isoformat(); n=collections.Counter()
  for (b,a),j in J:
    if j['result']!='review':
      k=(b['id'],a[0],a[1]); old=txt[at[k]] if k in at else None; ln,why=entry(b,a,j,old)
      if ln is None: j['why'].append(why); j['result']='review'
    if j['result']=='review': review.append(j); n['review']+=1; continue
    if old: txt[at[k]]=ln
    else: new[b['id']].append(ln)
    note='Added '+', '.join(j['add']) if j['add'] else 'Roles for '+', '.join(j['fix']) if j['fix'] else 'New entry' if not old else ''
    log.append([b['id'],a[0],a[1],j['result'],j['permalink'],today,(note+'. ' if note else '')+'Read by Codex and Gemini']); n[j['result']]+=1
    if j['result']=='corrected' or not write: print(j['result'],'|',b['n'],'|',a[1],'|',old,'=>',ln)
  # albums Wikipedia can't settle need a wider search
  for b,a in albums():
    f=os.path.join(OUT,'pages',slug(b,a)+'.json')
    if os.path.exists(f) and load(f)['status']!='ok': review.append(dict(band=b['id'],year=str(a[0]),album=a[1],why=['no Wikipedia page listing the performers'])); n['no page']+=1
  if not write: print(summary(n)); return
  keep=('band','year','album','why','permalink','recorded','people','quotes','entry')
  save(QUEUE,queue()+[{k:j[k] for k in keep if j.get(k)} for j in review])
  for i in sorted((head[k] for k in new if k in head),reverse=True):
    k=txt[i][1:].strip(); e=i+1
    while e<len(txt) and txt[e].strip() and txt[e][0] not in '>#': e+=1
    txt[e:e]=new[k]
  while txt and not txt[-1].strip(): txt.pop()
  for k in new:
    if k not in head: txt+=['>'+k]+new[k]
  open(CREDITS,'w',encoding='utf8').write('\n'.join(txt)+'\n')
  end=open(LOG,'rb').read()[-2:]
  with open(LOG,'a',encoding='utf8',newline='') as h: csv.writer(h,lineterminator='\r\n' if end==b'\r\n' else '\n').writerows(log)
  print(summary(n))
if __name__=='__main__': main('--write' in sys.argv)
