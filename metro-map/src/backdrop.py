import json,numpy as np,time,pickle,re,shapely
from collections import defaultdict,Counter
from field import *; from layout import directions,LP,D8
from scipy.ndimage import gaussian_filter,label,binary_dilation,distance_transform_edt
import rasterio.features as rf
from shapely.geometry import shape,Point,LineString,Polygon,MultiPolygon
from shapely.ops import unary_union,linemerge,polygonize
t0=time.time(); res=.5
X,Y,tk,Q,G,ok=field(res,smooth=float(sys.argv[1])); a,b=tk(X,Y); r=np.load(D+'ras.npz')
wat=((r['water']>0)|(r['land']==0)|(r['ocean']>0)); 
from scipy.ndimage import binary_opening
L0,_=label(binary_opening(wat,np.ones((2,2)))); s0=np.bincount(L0.ravel())*RES*RES; s0[0]=0; wide=binary_dilation(s0[L0]>4,np.ones((3,3)))
w=sample((wat|wide).astype('f4'),a,b,1); w[(b<Y0+1)]=1.
lnd=np.zeros_like(w); g=wat[((Y1-G[:,1])/RES).astype(int),((G[:,0]-X0)/RES).astype(int)]
iy=(Q[:,1]/res).astype(int).clip(0,w.shape[0]-1); ix=(Q[:,0]/res).astype(int).clip(0,w.shape[1]-1)
W1=gaussian_filter(w,1.0/res*.9)
bad=ok&~g&(W1[iy,ix]>.34); print('stations pushed ashore',bad.sum(),time.time()-t0)
yy,xx=np.mgrid[-9:10,-9:10]; disc=np.exp(-((xx**2+yy**2)*res*res)/(2*1.9**2))
for y,x in zip(iy[bad],ix[bad]):
    ya,yb,xa,xb=max(0,y-9),min(w.shape[0],y+10),max(0,x-9),min(w.shape[1],x+10)
    s=lnd[ya:yb,xa:xb]; np.maximum(s,disc[ya-y+9:yb-y+9,xa-x+9:xb-x+9],out=s)
m=(W1-lnd*float(sys.argv[2]))>.42
def despeck(m,amin):
    L_,k=label(m); s=np.bincount(L_.ravel())*res*res; return m&(s[L_]>=amin)
m=despeck(m,70); m=~despeck(~m,30)
# --- admin cells
C=json.load(open(D+'cells.json')); ras=np.load(D+'cells.npz')['ras']
keep=np.array([False]+[c['k'][0]!='CN' or c['k'][1]!='locality' or bool(re.search('(街道|镇|乡|林场|农场|开发区|管理区|工业园区|试验区|办事处)$',c['n'])) for c in C]); print('cells kept',keep.sum())
rr=np.where(keep[ras],ras,0); 
id_=sample(rr,a,b); id_=np.where(m,0,id_); 
hole=(id_==0)&~m; i2=distance_transform_edt(id_==0,return_indices=True)[1]; near=id_[i2[0],i2[1]]
dist=distance_transform_edt(id_==0)*res; id_=np.where(hole&(dist<6),near,np.where(hole,-1,id_))
best=np.full(id_.shape,.0,'f4'); out=np.full(id_.shape,-1,int)
from scipy.ndimage import find_objects
sh=id_+2
for k,s in enumerate(find_objects(sh),1):
    if s is None or k==2: continue
    s=tuple(slice(max(0,q.start-8),q.stop+8) for q in s); f=gaussian_filter((sh[s]==k).astype('f4'),1.3/res); u=f>best[s]
    best[s][u]=f[u]; out[s][u]=k-2
id_=np.where(m,0,out)
# drop crumbs
for it in range(2):
    cc=np.zeros(id_.shape,int); n0=0
    lab_=rf.shapes(id_.astype('int32')); crumbs=[]
    crumb=np.zeros(id_.shape,bool)
    for g_,v in lab_:
        g_=shape(g_)
        if v!=0 and g_.area*res*res<16: crumbs.append(g_)
    if crumbs: crumb=rf.rasterize(((g_,1) for g_ in crumbs),out_shape=id_.shape).astype(bool)
    src=np.where(crumb|m,0,id_); i2=distance_transform_edt(src==0,return_indices=True)[1]; id_=np.where(crumb&~m,src[i2[0],i2[1]],id_)
print('id raster',len(np.unique(id_)),time.time()-t0)
# --- planar graph of borders
polys=[(shape(g_),int(v)) for g_,v in rf.shapes(id_.astype('int32'))]
u=unary_union([p.boundary for p,_ in polys]); u=linemerge(u); arcs=[np.array(q.coords)*res for q in (u.geoms if hasattr(u,'geoms') else [u])]
print('arcs',len(arcs))
def octi(arcs,tol=1.5,bendw=.6,wpos=1.):
    key={};pts=[];U=[];V=[];thr={};out=[]
    def nid(p):
        k=(round(p[0]*4),round(p[1]*4))
        if k not in key: key[k]=len(pts); pts.append(p)
        return key[k]
    for q in arcs:
        closed=np.allclose(q[0],q[-1])
        s=np.array(LineString(q).simplify(tol).coords)
        if closed and len(s)<5: s=np.array(LineString(q).simplify(tol*.4).coords)
        ids=[nid(s[0])]; 
        for p in s[1:-1]: pts.append(p); ids.append(len(pts)-1)
        ids.append(nid(s[-1])); es=[]
        for i,j in zip(ids,ids[1:]):
            if i==j: continue
            U.append(i);V.append(j); es.append(len(U)-1)
        for e,f in zip(es,es[1:]+(es[:1] if closed else [])): thr[min(e,f),max(e,f)]=1
        out.append(ids)
    P=np.array(pts);U=np.array(U);V=np.array(V); lab=directions(P,U,V,thr,n_it=min(30_000_000,len(U)*3000),bendw=bendw)
    n_=len(P); lp=LP(2*n_)
    for e in range(len(U)):
        i,j=U[e],V[e];dx,dy=D8[lab[e]]
        lp.absdev([t for t in [(2*j,-dy),(2*i,dy),(2*j+1,dx),(2*i+1,-dx)] if t[1]],0.,12.)
        lp.ge([t for t in [(2*j,dx),(2*i,-dx),(2*j+1,dy),(2*i+1,-dy)] if t[1]],.4,6.)
    for i in range(n_):
        for c,hi in((0,PW),(1,PH)):
            if P[i,c]<.3 or P[i,c]>hi-.3: lp.vlo[2*i+c]=lp.vhi[2*i+c]=float(np.clip(round(P[i,c]),0,hi))
            else: lp.absdev([(2*i+c,1.)],P[i,c],wpos)
    x,st=lp.solve(60); Z=x[:2*n_].reshape(-1,2); d=Z[V]-Z[U]; off=np.abs(-d[:,0]*D8[lab][:,1]+d[:,1]*D8[lab][:,0]); print('  octi',len(U),st,'off',(off>.3).sum(),'move',np.abs(Z-P).mean().round(2),time.time()-t0)
    return [Z[i] for i in out]
arc=octi(arcs)
faces=list(polygonize(unary_union([LineString(q) for q in arc if len(q)>1]))); fid=[]
wd=gaussian_filter((id_==0).astype('f4'),1.)
for f in faces:
    p=f.representative_point()
    if f.area/f.length<1.1:
        q=np.array([f.boundary.interpolate(t_,normalized=True).coords[0] for t_ in np.linspace(0,1,40)]); jy=(q[:,1]/res).astype(int).clip(0,id_.shape[0]-1); jx=(q[:,0]/res).astype(int).clip(0,id_.shape[1]-1)
        if np.mean(wd[jy,jx]>.3)>.75: fid.append(0); continue
    fid.append(int(id_[min(int(p.y/res),id_.shape[0]-1),min(int(p.x/res),id_.shape[1]-1)]))
print('faces',len(faces),'area ok',sum(f.area for f in faces)/PW/PH)
F=defaultdict(list)
for f,i in zip(faces,fid): F[i].append(f)
cell={i:unary_union(v) for i,v in F.items()}; water=cell.pop(0); F0=F.pop(0); land=unary_union(list(cell.values())).buffer(.01)
def region(mask,sig,amin,tol):
    q=gaussian_filter(mask.astype('f4'),sig/res)>.5; q=despeck(q,amin); q=~despeck(~q,amin*.6); q=np.pad(q,1)
    R_=[]; G_=[]
    for g_,v in rf.shapes(q.astype('uint8'),mask=q):
        g_=shape(g_); G_.append(1+len(g_.interiors)); R_+=[np.array(c.coords)*res-res for c in [g_.exterior,*g_.interiors]]
    z=octi([np.clip(c,0,[PW,PH]) for c in R_],tol,.6); ps=[unary_union([p.buffer(.01) for p in polygonize(unary_union([LineString(np.r_[c,c[:1]])]))]) if len(c)>3 else Polygon() for c in z]; o=[];k=0
    for n_ in G_: o.append(ps[k].difference(unary_union(ps[k+1:k+n_])) if n_>1 else ps[k]); k+=n_
    return unary_union(o)
urb=sample(r['urban'],a,b)>0; fo=sample(r['forest'],a,b)>0
urban=region(urb&~m,1.6,45,1.6).intersection(land); forest=region(fo&~m&~urb,2.6,110,2.0).intersection(land).difference(urban)
ufrac={}; tot=np.bincount(id_.clip(0).ravel(),minlength=len(C)+1); ur=np.bincount(id_.clip(0).ravel(),weights=(urb&~m).ravel(),minlength=len(C)+1)
ufrac=(ur/np.maximum(tot,1)).tolist()
pickle.dump(dict(cell=cell,water=water,land=land,urban=urban,forest=forest,arc=arc,ufrac=ufrac,id=id_,Q=Q),open(D+'backdrop'+sys.argv[3]+'.pkl','wb'))
Pt=shapely.points(Q); wi=shapely.contains(water,Pt); print('stations in water now',(wi&ok&~g).sum(),time.time()-t0)
from PIL import Image,ImageDraw
z=2; im=Image.new('RGB',(int(PW*z),int(PH*z)),(196,223,232)); d=ImageDraw.Draw(im)
def pg(gm,c,h=None):
    for p in (gm.geoms if hasattr(gm,'geoms') else [gm]):
        if p.geom_type!='Polygon': continue
        d.polygon([(x*z,y*z) for x,y in p.exterior.coords],fill=c)
        for q in p.interiors: d.polygon([(x*z,y*z) for x,y in q.coords],fill=h or (244,241,234))
for q_ in F.values():
    for f in q_: pg(f,(244,241,234),(244,241,234))
pg(forest,(216,228,206)); pg(urban,(236,220,205))
for f in sorted(F0,key=lambda f:-f.area)[1:]: pg(f,(196,223,232))
for q in arc: d.line([(x*z,y*z) for x,y in q],fill='white',width=2)
im.save(D+'bd'+sys.argv[3]+'.png')
