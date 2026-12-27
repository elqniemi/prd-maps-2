"""pond_tiles.py: map tiles that change through ponds.py -> data/derived/pond_tiles.json: per sheet the tiles [col, row] in `farms` (fish farms) and `patches` (only yards, dry docks and small dry patches in basins and ponds), with 60 m around every change for shadows and mirrored lights;
`farms_visible`, `patches_visible`: tiles where the changed ground covers more than 60 px outside building footprints. The three harbour tiles redrawn on 27 December 2026 are left out."""
import sys,json,time,numpy as np,shapely; sys.path[:0]=['/home/user/prd-atlas/src/common','/home/user/prd-atlas/src/ground']
from ponds import *; from proj import Camera
G_=json.load(open('/home/user/prd-atlas/src/carto/products/tiles.json'))['grids']; P=Camera(12,55,5.,1.0,-157286.4,104857.6); z=np.load(A+'data/tmp_ground/ponds.npz',allow_pickle=True); C2=z['cls']; NW=[shapely.from_wkb(w) for w in z['wkb']]
ch=np.nonzero(C2!=CL)[0]; far=[(poly(I,R,V,i),1,int(i)) for i in ch if CL[i]==22]; T_=STRtree([g for g,_,_ in far]); L=far+[(poly(I,R,V,i),0,int(i)) for i in ch if CL[i]!=22]
for p in NW:
    if not len(T_.query(p.representative_point(),predicate='within')): L.append((p,0,-1))
def shown(g,px):                                                               # enough changed ground outside the footprints
    if g.area<60*px*px: return False
    b=[p for _,p in bld(g.bounds,0)] if g.area<2e4 else []
    return not b or g.difference(shapely.union_all(b)).area>60*px*px
o={}; t1=time.time()
for n,g in G_.items():
    m=g['m_per_px']; s=2048*m; ok={(c,r) for r,a,b in g['runs'] for c in range(a,b+1)}; S={k:set() for k in('farms','patches','farms_visible','patches_visible')}
    for q,f,i in L:
        for pad,suf in((60.,''),(0.,'_visible')):
            if pad==0 and not shown(q,m): continue
            b=q.bounds; b=(b[0]-pad,b[1]-pad,b[2]+pad,b[3]+pad); u,v=P.uv(np.array([b[0],b[2],b[0],b[2]]),np.array([b[1],b[1],b[3],b[3]]),3.); c0,c1=int((u.min()-P.u0)//s),int((u.max()-P.u0)//s); r0,r1=int((P.v0-v.max())//s),int((P.v0-v.min())//s); t={(c,r) for c in range(c0,c1+1) for r in range(r0,r1+1)}&ok
            if len(t)>1:                                                       # exact: the padded outline against the tile
                w=np.asarray(q.buffer(pad+.1).simplify(3).exterior.coords) if q.geom_type=='Polygon' else None
                if w is not None: U,V_=P.uv(w[:,0],w[:,1],3.); pg=shapely.Polygon(np.c_[(U-P.u0)/s,(P.v0-V_)/s]).buffer(0); t={k for k in t if pg.intersects(shapely.box(k[0],k[1],k[0]+1,k[1]+1))}
            S[('farms' if f else 'patches')+suf]|=t
    if n=='hk-harbour': done={(262,180),(274,181),(271,182)}; S={k:v-done for k,v in S.items()}
    S['patches']-=S['farms']; o[n]={k:sorted(map(list,v)) for k,v in S.items()}; print(n,{k:len(v) for k,v in S.items()},round(time.time()-t1),flush=True)
for f in(D,): json.dump(dict(note=__doc__,tiles=o),open(f+'pond_tiles.json.tmp','w')); os.replace(f+'pond_tiles.json.tmp',f+'pond_tiles.json')
