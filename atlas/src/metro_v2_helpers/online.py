import json,sys
from shapely.geometry import LineString,Point
from shapely.ops import linemerge
P,T=json.load(open('../data/ext.json'))
stops=[(n,x,y) for n,x,y,t in P if t.get('railway') in('stop','station') ]
for name in sys.argv[1:]:
    ls=[LineString(c) for n,k,t,c in T if n==name and len(c)>1]
    L=max(ls,key=lambda l:l.length)
    m=linemerge(ls) if len(ls)>1 else ls[0]
    parts=list(m.geoms) if m.geom_type!='LineString' else [m]
    parts.sort(key=lambda l:-l.length)
    print('==',name,[round(p.length*105,1) for p in parts][:5])
    for p in parts[:1]:
        r=sorted({n:(p.project(Point(x,y)),n,round(x,4),round(y,4),round(p.distance(Point(x,y))*1.05e5)) for n,x,y in stops if p.distance(Point(x,y))<.0035}.values())
        for d,n,x,y,q in r: print(' %.1f'%(d*105),n,x,y,q)
