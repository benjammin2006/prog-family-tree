"""Check the rules that decide whether a streaming album is the album on the map."""
import os,sys
sys.path.insert(0,os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'tools'))
from album_links import fit,by,choose
bad=[]; n=0
def ok(c,w):
  global n; n+=1
  if not c: bad.append(w)
for a,b in(('Tarkus','Tarkus'),('Counterparts','Counterparts (Remastered)'),('The Kindness of Strangers','The Kindness of Strangers (Special Edition)'),('Moroccan Roll','Morrocan Roll'),
  ('Metropolis Pt. 2: Scenes from a Memory','Metropolis, Part 2: Scenes from a Memory'),('Sei still, wisse ICH BIN','Sei Still, Wisse Ich Bin'),('Works Volume 1','Works, Vol. 1'),('Red','Red (40th Anniversary Edition)'),('Animals','Animals (2018 Remix)'),("Larks' Tongues in Aspic","Larks’ Tongues In Aspic"),('Aqualung','Aqualung - 40th Anniversary Edition')): ok(fit(a,b),f'{a} should match {b}')
for a,b in(('Grave New World','Grave New World Live'),('Tarkus','Tarkus (Live)'),('Works Volume 1','Works Volume 2'),('Red','Red - Single'),('Yes','Yes, Friends and Relatives'),('Aqualung','Aqualung Live'),('Aqualung','Aqualung (Live in Iceland)'),('Focus II','Focus III'),('Fragile','Fragile (Instrumental)'),('Ekseption 5',"Ekseption '78"),('Close to the Edge','Closer to the Edge (Tribute)'),('Camel','Camel - EP')): ok(not fit(a,b),f'{a} must not match {b}')
ok(fit('Red','Red')>fit('Red','Red (Remastered)')>fit('Red','Red (Deluxe Edition)'),'plain editions come first')
B=dict(n='Neal Morse / Neal Morse Band'); ok(by(B,'Neal Morse') and by(B,'The Neal Morse Band'),'either name fits'); ok(not by(dict(n='Yes'),'Yes Minister') and by(dict(n='Yes'),'Yes'),'short names must match exactly'); ok(not by(dict(n='Caravan'),'Caravan Palace'),'a longer band name is a different band'); ok(by(dict(n='Rick Wakeman'),'Rick Wakeman & The English Rock Ensemble'),'joint credits count'); ok(by(dict(n='Emerson, Lake & Palmer'),'Emerson, Lake & Palmer') and not by(dict(n='Emerson, Lake & Palmer'),'Palmer'),'names with commas stay whole')
R=lambda t,y,i:dict(collectionName=t,releaseDate=f'{y}-01-01',collectionId=i)
ok(choose([1977,'Peter Gabriel'],[R('Peter Gabriel',1980,1),R('Peter Gabriel',1977,2)],True)['collectionId']==2,'same-titled albums are told apart by year')
ok(choose([1978,'Peter Gabriel'],[R('Peter Gabriel',2015,1)],True) is None,'a same-titled album without a fitting year is left out')
ok(choose([1990,'Union'],[R('Union',1975,1)],False) is None,'an older album is never the one on the map')
# what Spotify's own page must show before a reader's suggestion is kept
sys.path.insert(0,os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'tools','verify')); import links
G=dict(n='Gong',A=[[1973,'Flying Teapot'],[1971,'Gong']]); page=lambda t,by='Gong',y=1973,k='Album':dict(title=t,artist=by,kind=k,year=y,by='')
for d,w,why in((page('Flying Teapot (Deluxe Edition)'),1,'a deluxe edition is kept'),(page('Flying Teapot',y=2015),1,'a reissue year is kept'),(page('Flying Teapot','Gong Tribute'),0,'another artist is refused'),(page('Flying Teapot',y=1969),0,'an earlier album is refused'),(page('Flying Teapot',k='Single'),0,'a single is refused'),(page('Angels Egg'),0,'another title is refused'),(None,0,'a missing page is refused')): ok(bool(links.fits(G,G['A'][0],d))==bool(w),why)
ok(not links.fits(G,G['A'][1],page('Gong',y=2015)) and links.fits(G,G['A'][1],page('Gong',y=1971)),'an album named after the band needs the right year')
print('\n'.join('FAIL: '+x for x in bad) or f'{n} matching checks passed'); sys.exit(bool(bad))
