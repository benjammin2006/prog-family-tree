"""Open every band, album and player page at desktop and phone sizes, and fail on any error."""
import os,sys
from playwright.sync_api import sync_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALL="""(()=>{const e=[];
for(const b of __t.B){
  b.L.forEach((l,i)=>{try{__t.band(b,i,true)}catch(x){e.push(b.id+' lineup '+(i+1)+': '+x)}});
  b.A.forEach(a=>{try{__t.album(a,true)}catch(x){e.push(b.id+' '+a[1]+': '+x)}})}
for(const n in __t.P)try{__t.person(__t.P[n])}catch(x){e.push(n+': '+x)}
return e})()"""
bad=[]
with sync_playwright() as p:
  br=p.chromium.launch()
  for name,w,h,phone in(('desktop',1360,850,False),('phone',390,780,True)):
    pg=br.new_context(viewport=dict(width=w,height=h),has_touch=phone,is_mobile=phone).new_page()
    pg.on('pageerror',lambda e,n=name:bad.append(f'{n}: {e}'))
    pg.goto('file://'+os.path.join(ROOT,'index.html'),wait_until='domcontentloaded'); pg.wait_for_timeout(800)
    n=pg.evaluate('__t.B.length'); bad+=[f'{name}: {x}' for x in pg.evaluate(ALL)]
    sw=pg.evaluate('document.documentElement.scrollWidth')
    if sw>w: bad.append(f'{name}: page is {sw}px wide in a {w}px window')
    print(name,n,'bands opened')
  br.close()
print('\n'.join(bad) if bad else 'all pages open without errors'); sys.exit(bool(bad))
