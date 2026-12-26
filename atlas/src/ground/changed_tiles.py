"""changed_tiles.py: page tiles that must be drawn again after the changes of 26 Dec 2026 to harbours, false port buildings, small wind turbines and lamps in dark country.
Writes data/derived/changed_tiles.json: {sheet: {"day": ["COL_ROW", ...], "night": [...]}} in the tile numbers of that sheet (city sheets: 0.4 m per pixel).
The boxes of the objects are widened by their shadow (day) or by their pool of light (night), so the lists hold a few tiles too many rather than one too few."""
import sys,json,numpy as np,rasterio
A='/home/user/prd-atlas/'; sys.path.insert(0,A+'src/common'); from proj import Camera
D=A+'data/derived/'; C=Camera(12,55,5.,1.0,-157286.4,104857.6); G=json.load(open(A+'src/carto/products/tiles.json')); SH=1.6
P=np.load(D+'port_items.npy'); B=np.load(D+'bld_items.npy',mmap_mode='r'); R=np.load(D+'bld_port_boxes.npy'); R=R['row'] if R.dtype.names else R; T=np.load(D+'pt_items.npy'); U=np.load(D+'pt_attr.npy',mmap_mode='r'); L=np.load(A+'data/tmp_ground/lights_dropped.npy')
with rasterio.open(D+'dem_30.tif') as d: Z,g=d.read(1),d.transform
f=lambda a,n: a[n].astype('f8')
def zg(x,y): return np.maximum(np.nan_to_num(Z[((y-g.f)/g.e).astype(int).clip(0,Z.shape[0]-1),((x-g.c)/g.a).astype(int).clip(0,Z.shape[1]-1)]).astype('f8'),0)
b=B[np.sort(R)]; w=np.isin(T['cls'],(9,42)); t,u=T[w],U[w]
S=dict(ports=(f(P,'x'),f(P,'y'),f(P,'len')/2,np.maximum(f(P,'z1'),1),None,1),
    boxes=((f(b,'x0')+f(b,'x1'))/2,(f(b,'y0')+f(b,'y1'))/2,np.hypot(f(b,'x1')-f(b,'x0'),f(b,'y1')-f(b,'y0'))/2,np.full(len(b),30.),None,1),
    turbines=(f(t,'x'),f(t,'y'),f(u,'len')/2+2,f(t,'h')+f(u,'len')/2+20,None,1),lamps=(f(L,'x'),f(L,'y'),np.full(len(L),40.),np.full(len(L),12.),f(L,'z')-9,0))
def tiles(o,m):
    x,y,r,h,z,day=o; k=2048*m; z=zg(x,y) if z is None else z; e=r+SH*h if day else r; q=[C.uv(x+i*e,y+j*e,z+c) for i in(-1,1) for j in(-1,1) for c in(-3,h)]; a=np.floor((np.array([p[0] for p in q])-C.u0)/k); c=np.floor((C.v0-np.array([p[1] for p in q]))/k); s=set()
    n=np.unique(np.stack([a.min(0),a.max(0),c.min(0),c.max(0)],1).astype(int),axis=0)
    for a0,a1,c0,c1 in n: s|={(i,j) for i in range(a0,a1+1) for j in range(c0,c1+1)}
    return s
if __name__=='__main__':
    O={}; K={}
    for n,q in G['grids'].items():
        m=q['m_per_px']; K.setdefault(m,{s:tiles(o,m) for s,o in S.items() if not(s=='ports' and m>2.5)}); on={(c,r) for r,a,b_ in q['runs'] for c in range(a,b_+1)}; k={s:v&on for s,v in K[m].items()}
        day=set().union(*(v for s,v in k.items() if s!='lamps')); night=day|k['lamps']; O[n]=dict(day=[f'{c}_{r}' for c,r in sorted(day)],night=[f'{c}_{r}' for c,r in sorted(night)]); print(f"{n:12s} of {q['tiles']:5d}: day {len(day):4d} night {len(night):4d}  ",{s:len(v) for s,v in k.items()})
    json.dump(O,open(D+'changed_tiles.json','w'),separators=(',',':'))
