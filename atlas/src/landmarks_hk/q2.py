import sys
from kit import *
import re
r=re.compile(sys.argv[1],re.I)
for (k,i),o in db().items():
    t,g=o[2],o[3]; n=(t.get('name:en') or t.get('name') or '')
    if not r.search(n+'|'+t.get('name','')+'|'+t.get('alt_name','')): continue
    c=g.centroid; lo,la=xy2ll(c.x,c.y)
    if not 113.52<lo<113.605 or not 22.1<la<22.2175: continue
    print(f'{k}{i} {lo:.5f},{la:.5f} A{g.area:.0f} L{g.length:.0f}',n[:50],{a:b for a,b in t.items() if a in('building','building:part','height','min_height','building:levels','man_made','tourism','bridge')})
