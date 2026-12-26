"""ground_shift_main.py try | write: as ground_shift.py, for the ground outside Hong Kong repaired on 26 Dec 2026, 23:24 UTC (data/raw/terrain/hkfix/change_main_10m.tif, change_main_5m.tif = new minus old).
Runs once: marker data/derived/ground_shift_main_1226.npz."""
import sys,os,numpy as np; sys.path.insert(0,'/home/user/prd-atlas/src/lumen'); import sign_walls as W,rasterio
from rasterio.windows import from_bounds; from scipy.spatial import cKDTree
D=W.D; ST=W.A+'data/staging_edge/'; DONE=D+'ground_shift_main_1226.npz'; assert not os.path.exists(DONE),'already done'; F=W.A+'data/raw/terrain/hkfix/'
R10,R5,c10,c5=(rasterio.open(p) for p in(D+'dem_10.tif',D+'dem_hk5.tif',F+'change_main_10m.tif',F+'change_main_5m.tif')); assert R10.transform==c10.transform and R10.shape==c10.shape and R5.transform==c5.transform and R5.shape==c5.shape
d10,d5=c10.read(1),c5.read(1); d10[~np.isfinite(d10)]=0; d5[~np.isfinite(d5)]=0; g5=R5.read(1); BX=R5.bounds
def ix(r,x,y): q=np.floor((r.bounds.top-np.asarray(y,'f8'))/r.res[0]).astype(int); c=np.floor((np.asarray(x,'f8')-r.bounds.left)/r.res[0]).astype(int); return q.clip(0,r.shape[0]-1),c.clip(0,r.shape[1]-1)
def pt(r,x,y): return np.array([v[0] for v in r.sample(np.c_[np.asarray(x,'f8'),np.asarray(y,'f8')])],'f8') if len(x) else np.zeros(0)
hk=lambda x,y:(np.asarray(x)>BX.left)&(np.asarray(x)<BX.right)&(np.asarray(y)<BX.top)&(np.asarray(y)>BX.bottom)
def fine(x,y): """new ground, change""" ; a,b=pt(R10,x,y),d10[ix(R10,x,y)].astype('f8'); i=hk(x,y); q=ix(R5,np.asarray(x)[i],np.asarray(y)[i]); a[i]=g5[q]; b[i]=d5[q]; return np.nan_to_num(a),b
def mean6(a): h,w=a.shape; return a[:h//6*6,:w//6*6].reshape(h//6,6,w//6,6).mean((1,3))
n30h,d30h=mean6(g5.astype('f8')),mean6(d5.astype('f8')); D30=rasterio.open(D+'dem_30.tif'); n30=D30.read(1); d30=d10[1::3,1::3]; assert d30.shape==n30.shape
def coarse(x,y): """30 m ground the generator used: old value, change""" ; q=ix(D30,x,y); n,d=n30[q].astype('f8'),d30[q].astype('f8'); i=hk(x,y); r=np.floor((BX.top-np.asarray(y,'f8')[i])/30).astype(int).clip(0,n30h.shape[0]-1); c=np.floor((np.asarray(x,'f8')[i]-BX.left)/30).astype(int).clip(0,n30h.shape[1]-1); n[i]=n30h[r,c]; d[i]=d30h[r,c]; return np.nan_to_num(n,nan=2.)-d,d
B=W.B; fixed=lambda b: int(B['lm'][b])>0 and int(B['lm'][b]) in W.ENT and W.ENT[int(B['lm'][b])].get('z0') is not None; G=lambda a:np.maximum(a,1.2)
L=np.load(D+'lights.npy'); z0=L['z'].copy(); x,y=L['x'].astype('f8'),L['y'].astype('f8'); a=abs(d10[ix(R10,x,y)])>.7; i=np.flatnonzero(hk(x,y)); a[i]|=abs(d5[ix(R5,x[i],y[i])])>.7; a|=abs(d30[ix(D30,x,y)])>.7; k=np.flatnonzero(a); gn,d=fine(x[k],y[k]); go,m=coarse(x[k],y[k]); t=(abs(d)>1)|(abs(m)>1); k,gn,d,go,m=k[t],gn[t],d[t],go[t],m[t]; kd,pw=L['kind'][k],L['power'][k]
I=np.load(D+'ln_items.npy',mmap_mode='r'); V=np.load(D+'ln_verts.npy',mmap_mode='r'); T=cKDTree(np.c_[x[k],y[k]]); j=np.flatnonzero(np.asarray(I['cls'])<=17); cell=set(zip((x[k]//200).astype(int),(y[k]//200).astype(int))); P=[];Q=[];CL=[]
cx=np.zeros((1500,1500),bool); [cx.__setitem__((slice(q-1+800,q+2+800),slice(p-1+800,p+2+800)),True) for p,q in cell]; cs=np.pad(cx.cumsum(0).cumsum(1),((1,0),(1,0))); f=lambda n:np.floor(np.asarray(I[n][j],'f8')/200).astype(int)+800; u0,w0,u1,w1=f('x0'),f('y0'),f('x1')+1,f('y1')+1; j=j[cs[w1,u1]-cs[w0,u1]-cs[w1,u0]+cs[w0,u0]>0]
for i in j:
    v=np.asarray(V[I['v0'][i]:I['v0'][i]+I['nv'][i]],'f8'); s=np.r_[0,np.cumsum(np.hypot(*np.diff(v[:,:2],axis=0).T))]; n=max(2,int(s[-1]/5)+1); u=np.linspace(0,s[-1],n); P.append(np.stack([np.interp(u,s,v[:,c]) for c in range(3)],1)); Q.append(np.full(n,I['width'][i]*.5+5.5)); CL.append(np.full(n,I['cls'][i]))
P=np.concatenate(P); Q=np.concatenate(Q); l,i=cKDTree(P[:,:2]).query(np.c_[x[k],y[k]]); deck=np.isfinite(P[i,2])&(l<Q[i]); why=np.zeros(len(k),'u1'); zn=z0[k].astype('f8'); mast=z0[k]-G(go)
a=np.isin(kd,(0,2,3,4))&~((kd==0)&deck); ok=a&(mast>2.5)&(mast<45); zn[ok]=G(gn[ok])+mast[ok]; why[ok]=1; q=(a&~ok)|(kd==9)|((kd==6)&np.isin(pw,(800,20000))); zn[q]+=m[q]; why[q]=2; why[(kd==0)&deck]=3
MH={1: 12, 2: 11, 3: 10, 4: 9.5, 5: 8.5, 6: 7, 7: 6, 8: 4.5, 10: 4, 12: 3.8, 13: 4.5, 14: 11, 15: 10.5, 16: 9.5, 17: 8}   # mast heights of lights.py
bad=a&~ok&(kd==0); H=np.array([MH.get(int(c),4.) for c in np.concatenate(CL)[i]]); zn[bad]=G(gn[bad])+H[bad]; why[bad]=5
big=np.flatnonzero(np.asarray(B['h'])>150)
def base(b): p=np.concatenate(W.rings(b)); n,c=fine(p[:,0],p[:,1]); return n.min(),(n-c).min()
for c in np.flatnonzero((kd==6)&(pw==900)):
    X,Y=x[k[c]],y[k[c]]; near=big[(B['x0'][big]-2<X)&(B['x1'][big]+2>X)&(B['y0'][big]-2<Y)&(B['y1'][big]+2>Y)]
    if len(near) and not any(fixed(e) for e in near): n,o=base(near[0]); zn[c]+=n-o; why[c]=4
pc=lambda v:np.percentile(v,[1,10,50,90,99]).round(1) if len(v) else '-'
print('lamps on changed ground',len(k),{n:int((kd==n).sum()) for n in np.unique(kd)},'at grade',(why==1).sum(),'shifted',(why==2).sum(),'deck, stay',(why==3).sum(),'mast height by road class',(why==5).sum(),'beacon',(why==4).sum(),'other, stay',(why==0).sum()); print('at grade, head over ground: before',pc((z0[k]-gn)[why==1]),'after',pc((zn-gn)[why==1])); print('by class, head over ground: before',pc((z0[k]-gn)[why==5]),'after',pc((zn-gn)[why==5]),'moved',pc((zn-z0[k])[why==5])); print('deck: line z - lamp',pc((P[i,2]-z0[k])[why==3]),'over new ground',pc((zn-gn)[why==3])); print('mast not usable',pc(mast[a&~ok]))
for n in np.flatnonzero((kd==6)&(why==0))[:5]: print('stay',L[k[n]])
S=np.load(D+'signs.npy'); s0=S['z'].copy(); b=S['bld'].astype(int); sx,sy=S['x'],S['y']; bc=np.where(b>=0,b,0); a=abs(d10[ix(R10,sx,sy)])>.3; mx,my=(B['x0'][bc]+B['x1'][bc])/2.,(B['y0'][bc]+B['y1'][bc])/2.; a|=abs(d10[ix(R10,mx,my)])>.3; c=np.flatnonzero(a&(b>=0)); v=np.zeros(len(S),bool)
for c in c:
    e=b[c]; 
    if fixed(e): print('sign on a fixed model stays',c); continue
    n,o=base(e); top=float(B['h'][e]); g=float(fine(sx[c:c+1],sy[c:c+1])[0][0]); rel=float(s0[c])-max(float(coarse(mx[c:c+1],my[c:c+1])[0][0]),1.)
    if abs(n-o)<.3: continue
    if not -.5<rel<top+12: rel=float(s0[c])-o
    z=max(n,1.)+rel
    if S['kind'][c]<3: z=max(z,min(g+2.3+float(S['h'][c])/2,max(n,1.)+top-float(S['h'][c])/2))
    S['z'][c]=z; v[c]=True; print('sign',c,'kind',S['kind'][c],'base %.1f -> %.1f, z %.1f -> %.1f, ground there %.1f, house %.1f'%(o,n,s0[c],z,g,top))
if sys.argv[1]=='write':
    M=np.load(ST+'lights.npy'); n=len(L); assert (M['x'][:n]==L['x']).all() and (M['z'][:n]==z0).all(); g=abs(zn-z0[k])>.05; L['z'][k[g]]=zn[g]; M['z'][k[g]]=zn[g]
    for f,a in((D+'lights.npy',L),(ST+'lights.npy',M),(D+'signs.npy',S)): np.save(f+'.new.npy',a); os.replace(f+'.new.npy',f)
    np.savez(DONE,light_row=k[g],light_z_old=z0[k[g]],light_z_new=L['z'][k[g]],light_kind=L['kind'][k[g]],sign_row=np.flatnonzero(v),sign_z_old=s0[v],sign_z_new=S['z'][v]); print('written',g.sum(),'lamps',v.sum(),'signs')
