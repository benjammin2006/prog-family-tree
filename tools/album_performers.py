"""Print who played on an album: python3 tools/album_performers.py yes:Fragile"""
import json,sys,os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d=json.load(open(os.path.join(ROOT,'build/data.json'),encoding='utf8'))
def perf(b,a):
  if len(a)<4: return None
  L=[] if a[3]<0 else [m for m in b['L'][a[3]]['m'] if m[0] not in a[5]]
  return [(m[0],m[1]) for m in L]+[(m[0],m[1]) for m in a[4]]
if __name__=='__main__':
  for q in sys.argv[1:]:
    i,t=q.split(':',1)
    for b in d['bands']:
      if b['id']==i:
        for a in b['A']:
          if a[1].startswith(t): print(i,a[0],a[1],'V' if len(a)>6 else '','|',', '.join('/'.join(x) for x in perf(b,a) or [('NONE','')]))
