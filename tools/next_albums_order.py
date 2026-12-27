"""The order albums are looked up in: landmarks, then albums with credits, then the rest."""
first=[('yes','The Yes Album'),('yes','90125'),('genesis','Foxtrot'),('genesis','A Trick'),('floyd','Wish'),('floyd','The Wall'),('porcupine','In Abs'),('dreamtheater','Images'),('dreamtheater','Metropolis'),('banco','Darwin'),('magma','Mëk')]
order=['british','canterbury','europe','italy','america','neo','modern']
def rank(z):
  b,a=z
  for i,(x,t) in enumerate(first):
    if b['id']==x and a[1].startswith(t): return (0,i)
  return (1 if len(a)>3 else 2,order.index(b['s']))
def in_order(albums):
  return sorted([z for z in albums if len(z[1])>3 or rank(z)[0]==0 or not (len(z[1])>2 and z[1][2])],key=rank)
