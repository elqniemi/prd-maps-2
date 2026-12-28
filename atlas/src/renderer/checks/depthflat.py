"""depthflat.py OUT.json   tiles of wall and wall_far in which a depth line lies on almost flat seabed (superset of what look.soft_depth changes)"""
import sys,json,math,collections,numpy as np,rasterio
from scipy import ndimage as nd
A='/home/user/prd-atlas/'; D=A+'data/tmp_renderer/snap/derived/'; LV=[5,10,15,20,30,40,50,75,100]
r=rasterio.open(D+'dem_10.tif'); T=r.transform; q=rasterio.open(D+'dem_q_30.tif'); qa=q.read(1); qT=q.transform
S=json.load(open(A+'src/carto/products/tiles.json'))['grids']; have={p:{(c,w) for w,a,b in S[p]['runs'] for c in range(a,b+1)} for p in('wall','wall_far')}
k=np.arange(-10,11)*10.; w=np.clip(112-np.abs(k),0,None); w/=w.sum(); dk=w*k; dk/=(dk*k).sum()
H=1500; P=12; n={p:collections.Counter() for p in have}; s12,c12,s55=math.sin(math.radians(12)),math.cos(math.radians(12)),math.sin(math.radians(55))
for y0 in range(0,r.shape[0],H):
    a0=max(0,y0-P); a1=min(r.shape[0],y0+H+P); a=-r.read(1,window=((a0,a1),(0,r.shape[1]))).astype('f4')
    if a.max()<4.9: continue
    m=np.zeros(a.shape,bool)
    for l in LV: m|=np.abs(a-l)<.08
    m[:y0-a0]=0; m[y0-a0+H:]=0
    if not m.any(): continue
    a=np.nan_to_num(a); gx=nd.correlate1d(nd.correlate1d(a,w,0),dk,1); gy=nd.correlate1d(nd.correlate1d(a,w,1),dk,0); m&=np.hypot(gx,gy)<1.6e-3
    y,x=np.where(m); X=T.c+(x+.5)*T.a; Y=T.f-(y+a0+.5)*T.a
    ok=qa[np.clip(((qT.f-Y)/qT.a).astype(int),0,qa.shape[0]-1),np.clip(((X-qT.c)/qT.a).astype(int),0,qa.shape[1]-1)]==4; X,Y=X[ok],Y[ok]
    u=X*c12-Y*s12+157286.4; v=104857.6-(X*s12+Y*c12)*s55
    for p,sz in(('wall',3276.8),('wall_far',6553.6)):
        for t,k_ in collections.Counter(zip((u//sz).astype(int).tolist(),(v//sz).astype(int).tolist())).items(): n[p][t]+=k_
out={p:sorted([c,w,n[p][(c,w)]] for c,w in n[p] if (c,w) in have[p]) for p in have}; json.dump(out,open(sys.argv[1],'w'))
for p in out: print(p,len(out[p]),' '.join(f'{c}_{w}:{k}' for c,w,k in out[p]))
