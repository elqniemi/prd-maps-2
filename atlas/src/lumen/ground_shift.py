"""ground_shift.py try | write: moves lamps and signs with the Hong Kong ground repaired on 26 Dec 2026, 20:14 UTC (data/raw/terrain/hkfix/change_5m.tif = new minus old). Runs once: the file ground_shift_1226.npz marks it as done.
Lamps got the 30 m mean of the ground as their base: at grade they now stand on the 5 m ground with their own mast height, on decks (road line with a height) they stay. Signs and aviation lamps on
footprint buildings move with the base of the building (lowest ground at its corners); photo tiles and Hong Kong models have fixed heights, so nothing moves there."""
import sys,os,numpy as np; sys.path.insert(0,'/home/user/prd-atlas/src/lumen'); import sign_walls as W,rasterio
from rasterio.enums import Resampling; from scipy.spatial import cKDTree
D=W.D; ST=W.A+'data/staging_edge/'; NR=[0]; DONE=D+'ground_shift_1226.npz'; assert not os.path.exists(DONE),'already done'
r=rasterio.open(W.A+'data/raw/terrain/hkfix/change_5m.tif'); hk=rasterio.open(D+'dem_hk5.tif'); assert r.transform==hk.transform and r.shape==hk.shape; d5=np.nan_to_num(r.read(1)); g5=hk.read(1); h,w=d5.shape; X0,Y1=r.bounds.left,r.bounds.top
def at(a,x,y,s=5.):
    c=np.floor((np.asarray(x,'f8')-X0)/s).astype(int); q=np.floor((Y1-np.asarray(y,'f8'))/s).astype(int); ok=(c>=0)&(q>=0)&(c<a.shape[1])&(q<a.shape[0]); o=np.zeros(len(c)); o[ok]=a[q[ok],c[ok]]; return o
mean=lambda a:a[:h//6*6,:w//6*6].reshape(h//6,6,w//6,6).mean((1,3)); n30=mean(g5.astype('f8')); o30=n30-mean(d5.astype('f8'))   # the grid the lamp heights were made from
B=W.B
def base(b):
    p=np.concatenate(W.rings(b)); n=at(g5,p[:,0],p[:,1]); return n.min()-(n-at(d5,p[:,0],p[:,1])).min()
fixed=lambda b: int(B['lm'][b])>0 and int(B['lm'][b]) in W.ENT
# lamps
L=np.load(D+'lights.npy'); z0=L['z'].copy(); x,y=L['x'],L['y']; inn=(x>X0+30)&(x<r.bounds.right-30)&(y<Y1-30)&(y>r.bounds.bottom+30); k=np.flatnonzero(inn); d=at(d5,x[k],y[k]); m=at(n30-o30,x[k],y[k],30.); t=(abs(d)>1)|(abs(m)>1); k,d,m=k[t],d[t],m[t]; kd,pw=L['kind'][k],L['power'][k]
I=np.load(D+'ln_items.npy'); V=np.load(D+'ln_verts.npy',mmap_mode='r'); j=np.flatnonzero((I['cls']<=17)&(I['x1']>X0)&(I['y0']<Y1)&(I['x0']<r.bounds.right)&(I['y1']>r.bounds.bottom)); P=[];Q=[]
for i in j:
    v=np.asarray(V[I['v0'][i]:I['v0'][i]+I['nv'][i]],'f8'); s=np.r_[0,np.cumsum(np.hypot(*np.diff(v[:,:2],axis=0).T))]; n=max(2,int(s[-1]/5)+1); u=np.linspace(0,s[-1],n); P.append(np.stack([np.interp(u,s,v[:,c]) for c in range(3)],1)); Q.append(np.full(n,I['width'][i]*.5+5.5))
P=np.concatenate(P); Q=np.concatenate(Q); l,i=cKDTree(P[:,:2]).query(np.c_[x[k],y[k]]); deck=np.isfinite(P[i,2])&(l<Q[i]); why=np.zeros(len(k),'u1'); zn=z0[k].astype('f8')
G=lambda a:np.maximum(a,1.2); mast=z0[k]-G(at(o30,x[k],y[k],30.)); gn=G(at(g5,x[k],y[k]))
a=np.isin(kd,(0,2,3,4))&~((kd==0)&deck); ok=a&(mast>2.5)&(mast<45); zn[ok]=gn[ok]+mast[ok]; why[ok]=1; zn[a&~ok]+=m[a&~ok]; why[a&~ok]=2; why[(kd==0)&deck]=3
q=(kd==9)|((kd==6)&np.isin(pw,(800,20000))); zn[q]+=m[q]; why[q]=2
b9=np.flatnonzero((kd==6)&(pw==900))
if len(b9):
    big=np.flatnonzero(np.asarray(B['h'])>150); 
    for c in b9:
        near=big[(B['x0'][big]-2<x[k[c]])&(B['x1'][big]+2>x[k[c]])&(B['y0'][big]-2<y[k[c]])&(B['y1'][big]+2>y[k[c]])]
        if len(near) and not any(fixed(e) for e in near): zn[c]+=base(near[0]); why[c]=4
print('lamps on changed ground',len(k),'at grade on the 5 m ground',(why==1).sum(),'shifted',(why==2).sum(),'on a deck, stay',(why==3).sum(),'beacon with its building',(why==4).sum(),'other, stay',(why==0).sum()); hd=zn-at(g5,x[k],y[k]); print('head above ground, at grade: before',np.percentile((z0[k]-at(g5,x[k],y[k]))[why==1],[1,10,50,90,99]).round(1),'after',np.percentile(hd[why==1],[1,10,50,90,99]).round(1)); print('deck lamps above new ground',np.percentile(hd[why==3],[1,10,50,90,99]).round(1) if (why==3).any() else '','platforms before',np.percentile((z0[k]-at(g5,x[k],y[k]))[kd==9],[5,50,95]).round(1),'after',np.percentile(hd[kd==9],[5,50,95]).round(1))
# signs
S=np.load(D+'signs.npy'); s0=S['z'].copy(); b=S['bld'].astype(int); c=np.flatnonzero((b>=0)&(S['x']>X0)&(S['x']<r.bounds.right)&(S['y']<Y1)&(S['y']>r.bounds.bottom)); u=np.unique(b[c]); u=np.array([e for e in u if not fixed(e)]); u=u[[bool((abs(at(d5,*(p:=np.concatenate(W.rings(e))).T))>.3).any()) for e in u]]; sh={e:base(e) for e in u}; ds=np.array([sh.get(e,0.) for e in b]); ds[abs(ds)<.3]=0
# height above the building base as the generator meant it (30 m ground at the centre), put on the base that is drawn; a shop sign on the uphill side keeps 2.3 m under it if the wall is high enough
for c in np.flatnonzero(ds!=0):
    e=b[c]; q=B[e]; p=np.concatenate(W.rings(e)); lo=float(at(g5,p[:,0],p[:,1]).min()); rel=float(s0[c])-max(float(at(o30,[(q['x0']+q['x1'])/2],[(q['y0']+q['y1'])/2],30.)[0]),1.); top=float(q['h'])
    if not -.5<rel<top+12: rel=float(s0[c])+ds[c]-lo; NR[0]+=1
    z=max(lo,1.)+rel
    if S['kind'][c]<3: z=max(z,min(float(at(g5,S['x'][c:c+1],S['y'][c:c+1])[0])+2.3+float(S['h'][c])/2,max(lo,1.)+top-float(S['h'][c])/2))
    S['z'][c]=z
print('own height not usable',NR[0]); BUR=(ds!=0)&(S['kind']<3)&(S['z']<at(g5,S['x'],S['y'])+.5); print('still in the slope',BUR.sum())
v=ds!=0; e=at(g5,S['x'],S['y']); print('signs moved',v.sum(),'on',len({q for q in b[v]}),'buildings; by > 1 m',(abs(ds)>1).sum(),'> 3 m',(abs(ds)>3).sum(),'> 10 m',(abs(ds)>10).sum()); wl=v&(S['kind']<3); print('shop signs over ground: before',np.percentile((s0-e)[wl],[1,10,50,90,99]).round(1),'after',np.percentile((S['z']-e)[wl],[1,10,50,90,99]).round(1))
if sys.argv[1]=='write':
    M=np.load(ST+'lights.npy'); n=len(L); assert (M['x'][:n]==L['x']).all() and (M['z'][:n]==z0).all(); g=abs(zn-z0[k])>.05; L['z'][k[g]]=zn[g]; M['z'][k[g]]=zn[g]
    for f,a in((D+'lights.npy',L),(ST+'lights.npy',M),(D+'signs.npy',S)): np.save(f+'.new.npy',a); os.replace(f+'.new.npy',f)
    np.savez(DONE,light_row=k[g],light_z_old=z0[k[g]],light_z_new=L['z'][k[g]],light_kind=L['kind'][k[g]],sign_row=np.flatnonzero(v),sign_z_old=s0[v],sign_z_new=S['z'][v]); print('written',g.sum(),'lamps',v.sum(),'signs')
