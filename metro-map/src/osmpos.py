"""coordinates of planned / unbuilt stations against mapped station objects"""
import json,re,math
from collections import defaultdict
from geo import *
n=json.load(open('../data/names.json')); l=json.load(open('../data/lay.json'));N=l['net']['nodes']; st=defaultdict(set)
for p in l['net']['paths']:
    for i in p['nodes']: st[i].add(p['status'])
ix=defaultdict(list)
for k,v in n.items():
    z=re.sub(r'[（(].*?[)）]','',k).split(' ')[0].rstrip('站')
    for x in v:
        if re.search('railway=(stop|station|halt|constr|prop)|building=(train|transp)',x[2]) or '暂定' in k: ix[z].append((x,k))
for i in sorted(st):
    a=N[i]
    if 'O' in st[i] or a['src'] in('exit','osm') : continue
    lo,la=LON0+a['x']/KX,LAT0+a['y']/KY; c=[(math.hypot((x[0]-lo)*102.6,(x[1]-la)*110.8),x,k) for x,k in ix[a['zh']]]
    if c:
        b=min(c)
        if .25<b[0]<15: print(i,a['zh'],a['src'][:12],round(b[0],2),b[1],b[2])
