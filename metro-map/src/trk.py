import json
from shapely.geometry import LineString,Point
from shapely.ops import linemerge
P_,T_=json.load(open('../data/ext.json'))
def track(name):
    ls=[LineString(c) for n,k,t,c in T_ if n==name and len(c)>1]; m=linemerge(ls) if len(ls)>1 else ls[0]
    ps=list(m.geoms) if m.geom_type!='LineString' else [m]; return max(ps,key=lambda l:l.length)
def at(l,km): p=l.interpolate(km/105); return round(p.x,4),round(p.y,4)
def pr(l,x,y): p=Point(x,y); return round(l.project(p)*105,1),round(l.distance(p)*1e5)
