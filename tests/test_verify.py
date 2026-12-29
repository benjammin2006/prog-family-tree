"""Check the rules that decide what the pipeline may write without a person looking."""
import os,re,sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0]=[os.path.join(ROOT,'tools'),os.path.join(ROOT,'tools','verify')]
import compare,readers,apply,fetch
from common import bands
B={b['id']:b for b in bands()}; M=compare.Map(); b=B['genesis']; a=next(x for x in b['A'] if x[1]=='Foxtrot')
TEXT='''Genesis
* Tony Banks – Hammond organ, backing vocals
* Steve Hackett – electric guitar
* Phil Collins – drums, percussion
* Peter Gabriel – lead vocals, flute
* Mike Rutherford – bass guitar'''
PAGE=dict(text=TEXT,source='https://x',permalink='https://x?oldid=1',recorded='August 1972')
BASE=[('Tony Banks','k','Hammond organ'),('Steve Hackett','g','electric guitar'),('Phil Collins','d','drums, percussion'),('Peter Gabriel','vf','lead vocals, flute'),('Mike Rutherford','b','bass guitar')]
def go(x,y=None,extra=''):
  R=lambda z:dict(people=[dict(name=n,roles=r,quote=q) for n,r,q in z])
  return compare.judge(M,b,a,{**PAGE,'text':TEXT+extra},dict(codex=R(x),gemini=R(y or x)))
n=0
def ok(c,what):
  global n; n+=1
  if not c: print('FAIL:',what); sys.exit(1)
ok(go(BASE)['result']=='ok','a full match is ok')
new=('Zebedee Quillfeather','p','Zebedee Quillfeather – congas'); line='\n* Zebedee Quillfeather – congas'
j=go(BASE+[new],extra=line); ok(j['result']=='corrected' and j['add']==['Zebedee Quillfeather'],'a new guest both readers quote is added')
ok(go(BASE+[new])['result']=='review','a name that is not on the page is never added')
ok(go(BASE+[new[:2]+('played congas beautifully',)],extra=line)['result']=='review','a made-up quote is never accepted')
ok(go(BASE[:2]+[('Phil Collins','dp','drums, and percussion')]+BASE[3:])['result']=='review','words that are not in the line fail the quote check')
ok(go(BASE[:2]+[('Phil Collins','d','Phil Collins drums percussion')]+BASE[3:])['result']=='ok','punctuation does not matter in a quote')
ok(go(BASE+[new],BASE,line)['result']=='review','one reader alone is not enough')
ok(go(BASE+[new],BASE+[('Zebedee Quillfeather','s',new[2])],line)['result']=='review','readers must agree on the role')
ok(go(BASE[:4])['result']=='review','nobody is removed without a look')
ok(go(BASE+[('Jan Akkerman','g','Jan Akkerman – lute')],extra='\n* Jan Akkerman – lute')['result']=='review','a new link to another band gets a look')
lined={m[0] for m in b['L'][a[3]]['m']}; old=next(m[0] for l in b['L'] for m in l['m'] if m[0] not in lined)
ok(any('another time' in w for w in go(BASE+[(old,'g',old+' – guitar')],extra=f'\n* {old} – guitar')['why']),'a member from another time gets a look')
for t,w in(('congas on "Late Song"',True),('congas on "Real Song"',False),('congas on "Real Song" and "Late Song"',False),('congas (2009 reissue only)',True),('congas (track 9)',True),('congas (track 3)',False),('congas',False)):
  ok(compare.reissue('Zebedee Quillfeather',dict(text='* Zebedee Quillfeather – '+t,bonus=(['late song'],6)))==w,'bonus-track rule: '+t)
W='{{Track listing\n| title1 = Real Song\n}}\n===Bonus tracks===\n{{Track listing\n| title2 = Late Song\n| title3 = Real Song\n}}\n==Personnel=='
ok(fetch.bonus(W)==(['late song'],1),f'bonus titles are read from the page: {fetch.bonus(W)}')
T=fetch.titles(dict(n='Steve Hackett band'),[1984,'Till We Have Faces']); ok('Till We Have Faces (Steve Hackett album)' in T,f'a map name ending in "band" is tried without it: {T}')
T=fetch.titles(dict(n='Atomic Rooster'),[1980,'Atomic Rooster']); ok('Atomic Rooster (1980 album)' in T and 12*len(T)<=50,f'titles with a year are tried, within the limit of 50 per request: {T}')
calls=[]; real=fetch.api
def fake(lang,**q): calls.append(q); return dict(batchcomplete=len(calls)>1,query=dict(pages=[dict(title=f'P{len(calls)}',revisions=[1])]),**{'continue':dict(gsroffset=6)})
fetch.api=fake; ok(len(fetch.query('en'))==2 and len(calls)==2,'a search stops after its first batch of results'); fetch.api=real
R=lambda t:readers.parse(t,1,'abc')
ok(R('A01 | PERSON | X Y | g | guitar\nA01 | END | 1\nPACKET-CHECK: abc')=={1:[dict(name='X Y',roles='g',quote='guitar')]},'a clean reply parses')
ok(R('A01 | PERSON | X Y | g | guitar\nA01 | END | 2\nPACKET-CHECK: abc')=={},'a cut-off reply is dropped')
try: R('A01 | END | 0'); ok(False,'a reply without the check code is refused')
except RuntimeError: ok(True,'')
for s,y,w in(('August 1972',1972,72.62),('November 1982 – May 1983',1983,83.12),('1972 09 15',1972,72.2),('',1972,None),('1969–1972',1972,None),('May 1968',1975,None)): ok(apply.recorded(s,y)==w,f'recording date {s!r} gives {apply.recorded(s,y)}')
# a block or limit page must end the run without sending the packets that are waiting
import tempfile; keep=readers.OUT,readers.packets,readers.READ['gemini']; sent=[]
def blocked(t): sent.append(1); raise readers.Stop('blocked')
with tempfile.TemporaryDirectory() as d:
  readers.OUT=d; readers.packets=lambda Z:[(str(i),(dict(n='B'),[1970,'A']),dict(rev=1,text='x')) for i in range(120)]; readers.READ['gemini']=blocked
  ok(readers.run('gemini',[])=='blocked' and len(sent)==1,f'nothing is sent after a stop, but {len(sent)} packets were')
readers.OUT,readers.packets,readers.READ['gemini']=keep
# every existing entry must survive being rewritten by the pipeline with no change in who played
import album_performers
txt=open(apply.CREDITS,encoding='utf8').read().split('\n'); at,_=apply.lines_by_album(txt,list(B.values())); bad=[]
for (i,y,t),k in at.items():
  bb=B[i]; aa=next(x for x in bb['A'] if x[0]==y and x[1]==t); P=album_performers.perf(bb,aa)
  if P is None: continue
  ln,why=apply.entry(bb,aa,dict(people=dict(P),entry=dict(P),add=['force a rewrite'],fix=[],recorded=''),txt[k])
  q=lambda s:(s.split('|')[:2],sorted(x.strip() for x in re.split(r' (?=[-+])|, |^=',s.split('|')[2].strip() if s.count('|')>1 else '')))
  M0={m[0] for m in bb['L'][aa[3]]['m']} if aa[3]>=0 else set() # an extra player already in the lineup is dropped, which changes nothing
  if ln is None or q(ln)!=(q(txt[k])[0],[x for x in q(txt[k])[1] if not(x[:1]=='+' and x[1:].rsplit('/',1)[0] in M0)]): bad.append((txt[k],ln or why))
for z in bad[:8]: print(z)
ok(not bad,f'{len(bad)} of {len(at)} entries change when rewritten')
print(n,'checks passed,',len(at),'entries survive a rewrite')
