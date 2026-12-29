"""python3 need.py : which old tiles a joint swap of the wall needs, by section -> data/tmp_carto/need/wall.json
wall, wall_far: the changed tiles, every file of all layer folders; …_night_neighbours: only basen_C_R.jpg of the tiles around them.
Source: data/derived/bld_hide_tiles.json (hidden pieces of road) and the green roofs named here."""
import json, os
A = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))+'/'; ROOFS = '60_42'
d=json.load(open(A+'data/derived/bld_hide_tiles.json')); gr=json.load(open(A+'src/carto/products/tiles.json'))['grids']
G=lambda n:{(c,r) for r,a,b in gr[n]['runs'] for c in range(a,b+1)}
sw=lambda q:tuple(map(int,q.split('_')))[::-1]
F,W=G('wall_far'),G('wall'); R=ROOFS
w={sw(k) for k in d['wall']['own']}|{sw(k) for k in d['wall']['shadow']}|{tuple(map(int,q.split('_'))) for q in R.split()}
f={sw(k) for k in d['wall_far']['own']}|{sw(k) for k in d['wall_far']['shadow']}
for q in ('wall_s1','wall_s2','wall_s3','wall_s4','wall_s5','wall_far'):      # and whatever the renderer has really drawn
    p=A+f'data/tmp_renderer/newtiles/table_{q}.json'
    if os.path.exists(p): x={tuple(map(int,k.split('_'))) for T in json.load(open(p)).values() for k in T}; (f if q=='wall_far' else w).update(x)
p=A+'data/tmp_renderer/newtiles/planned_wall.json'      # or is going to draw
if os.path.exists(p):
    for q,T in json.load(open(p)).items(): (f if q.startswith('wall_far') else w if q.startswith('wall_s') else set()).update(tuple(map(int,k.split('_'))) for k in T)
f={(c,r) for c,r in f if any((2*c+i,2*r+j) not in W for i in(0,1) for j in(0,1))}      # hidden under fine tiles: not on the sheet
nb=lambda Z,G:{(c+i,r+j) for c,r in Z for i in(-1,0,1) for j in(-1,0,1)}&G
SEC={1:(6,22),2:(20,38),3:(36,53),4:(51,69),5:(67,83)}; O={}
for s,(a,b) in SEC.items():
    q={t for t in w if a<=t[0]<=b}; h={t for t in f if a<=2*t[0]+1 and 2*t[0]<=b}
    n=lambda Z:' '.join(f'{c}_{r}' for c,r in sorted(Z))
    O[f'section{s}']=dict(wall=n(q),wall_night_neighbours=n(nb(q,W)-q),wall_far=n(h),wall_far_night_neighbours=n(nb(h,F)-h)); print(s,len(q),len(nb(q,W)-q),len(h),len(nb(h,F)-h))
json.dump(O,open(A+'data/tmp_carto/need/wall.json','w'),indent=1)
