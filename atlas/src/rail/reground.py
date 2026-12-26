"""after a change of the Hong Kong ground without a full rebuild: ground column of rail_verts / rail_phys and the height of the Peak Tram, which lies on the ground.
Positions, indices and all other heights stay. Usage: reground.py <in dir> <out dir> <change.tif: new minus old ground>; report -> data/raw/rail/reground.json
Not part of the pipeline: a rebuild from zprep.py on reads the new ground by itself."""
import sys,json,math,datetime
import numpy as np, rasterio, shapely
from rasterio.windows import from_bounds
from scipy.optimize import lsq_linear
import zsolve as Z
D='/home/user/prd-atlas/data/derived/'; R='/home/user/prd-atlas/data/raw/rail/'; F=('rail_verts.npy','rail_vattr.npy','rail_phys.npy','rail_phys_attr.npy')
cum=lambda X:np.r_[0,np.cumsum(np.hypot(*np.diff(X[:,:2],axis=0).T))]
class Win(Z.Raster):                                          # Hong Kong part of a raster
    def __init__(s,f):
        with rasterio.open(f) as d:
            b=d.bounds; w=from_bounds(max(b.left,12000),max(b.bottom,-85200),min(b.right,77400),min(b.top,-35400),d.transform).round_offsets().round_lengths(); s.a=d.read(1,window=w); s.t=d.window_transform(w); s.nd=d.nodata
    def inside(s,x,y): return (x>=s.t.c)&(x<s.t.c+s.t.a*s.a.shape[1])&(y<=s.t.f)&(y>s.t.f+s.t.e*s.a.shape[0])
def profile(s,g,pin,lo=0.,hi=.55):
    """height on nodes s: near the ground (outliers count less), smooth, never falling and at most hi steep; pinned nodes keep their value"""
    n=len(s); h=np.diff(s); w=np.ones(n); z0=np.where(np.isfinite(pin),pin,g+.3); C=np.tril(np.ones((n,n-1)),-1)*h[None]      # z = z[0] + sum of slopes
    p=np.isfinite(pin); base=z0[0]
    for _ in range(12):
        W=np.where(p,60.,w); B=(np.eye(n-1)[1:]-np.eye(n-1)[:-1])*30.                    # change of gradient from node to node
        q=lsq_linear(np.vstack([C*W[:,None],B]),np.r_[(z0-base)*W,np.zeros(n-2)],bounds=(lo,hi)).x; z=base+C@q; w=1/np.sqrt(1+((z-z0)/2.)**2)
    return z
def main(I,O,chg):
    J=json.load(open(I+'/rail.json')); V,A,PV,PA=[np.load(I+'/'+f) for f in F]; c=Win(chg); dem,lc=Win(D+'dem_30.tif'),Win(D+'landcover_10.tif'); Z._HK['hk']=Win(D+'dem_hk5.tif'); rep={}
    dz=lambda x,y: np.where(c.inside(x,y),np.nan_to_num(c(x,y)),0.)
    # ----- Peak Tram
    P=next(p for p in J['paths'] if p['line']=='PEAK'); T=J['tracks']; row=lambda o:slice(o['v0'],o['v0']+o['nv'])
    run=lambda d:np.vstack([V[row(T[i])][::-1 if r else 1] for i,r in P['dirs'][d]['tracks']]).astype(float)
    X=run(0); X=X[np.r_[True,np.hypot(*np.diff(X[:,:2],axis=0).T)>.05]]; s=cum(X); L=shapely.LineString(X[:,:2]); u=np.linspace(0,s[-1],int(s[-1]/8)+1); at=lambda q,k:np.interp(q,s,X[:,k])
    hk=Z._HK['hk']; ux,uy=at(u,0),at(u,1); g=np.median([hk(ux,uy,i,j) for i in(-2.5,0,2.5) for j in(-2.5,0,2.5)],axis=0).astype(float); d_=np.max([np.abs(dz(ux+i,uy+j)) for i in(-15,0,15) for j in(-15,0,15)],axis=0)
    sp=[L.project(shapely.Point(t['xy'])) for q in J['stations'] for l in q['lines'] if l['line']=='PEAK' for t in l['stops']]; mid=s[-1]/2; lo_,hi_=max(v for v in sp if v<mid)+15,min(v for v in sp if v>mid)-15      # the stops keep their height
    ch=np.flatnonzero((d_>.3)&(u>lo_)&(u<hi_)); a,b=ch[0],ch[-1]; pin=np.full(len(u),np.nan); out=(np.arange(len(u))<a-1)|(np.arange(len(u))>b+1); pin[out]=at(u,2)[out]; k0,k1=max(a-6,0),min(b+7,len(u)); z=at(u,2).copy(); z[k0:k1]=profile(u[k0:k1],g[k0:k1],pin[k0:k1])
    s0,s1=u[k0],u[k1-1]; rep['peak']=dict(from_m=round(s0),to_m=round(s1),max_grad=round(float((np.diff(z)/np.diff(u))[k0:k1-1].max()),3),off_ground=np.percentile((z-g)[k0:k1],[0,5,50,95,100]).round(1).tolist())
    def lift(Y):
        q=np.array([L.project(shapely.Point(p)) for p in Y[:,:2].astype(float)]); off=np.array([L.distance(shapely.Point(p)) for p in Y[:,:2].astype(float)]); assert off.max()<15,off.max(); m=(q>s0)&(q<s1); o=Y[m,2].copy(); Y[m,2]=np.interp(q[m],u,z); return o,Y[m,2]
    M=[]
    for i in LT: M.append(lift(V[row(T[i])]))
    for o in J['phys']:
        if 'PEAK' in o['lines']: M.append(lift(PV[row(o)]))
    e=np.concatenate([n-o for o,n in M]); rep['peak'].update(points=int((abs(e)>.05).sum()),change=np.percentile(e,[0,50,100]).round(1).tolist())
    for q in J['stations']:
        for l in q['lines']:
            if l['line']!='PEAK': continue
            for t in l['stops']+l['leaving']:
                Y=run(t['dir']); sy=cum(Y); at_=P['dirs'][t['dir']]['s'][q['id']]
                if 'ahead' in t: t['ahead']=[round(float(np.interp(min(at_+160,sy[-1]),sy,Y[:,k])),2) for k in range(3)]
                else: assert abs(np.interp(at_,sy,Y[:,2])-t['z'])<.6,(q['zh'],t['z'])
    # ----- ground column
    for n,B in(('rail_verts',V),('rail_phys',PV)):
        x,y=B[:,0].astype(float),B[:,1].astype(float); k=np.flatnonzero(np.abs(dz(x,y))>.05); g_,_,_=Z.ground(x[k],y[k],dem,lc); o=B[k,3].copy(); B[k,3]=g_; rep[n]=dict(points=len(k),over_1m=int((abs(g_-o)>1).sum()))
    J['meta']['reground']=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ')
    for f,B in zip(F,(V,A,PV,PA)): np.save(O+'/'+f,B)
    json.dump(J,open(O+'/rail.json','w'),ensure_ascii=False,separators=(',',':')); json.dump(rep,open(R+'reground.json','w'),indent=1); print(json.dumps(rep,indent=1))
if __name__=='__main__':
    import json as _j; LT=[t['id'] for t in _j.load(open(sys.argv[1]+'/rail.json'))['tracks'] if t['line']=='PEAK']; main(*sys.argv[1:4])
