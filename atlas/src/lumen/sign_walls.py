"""sign_walls.py: has every sign of signs.npy a wall (or a roof) of its own building, and every beacon a roof under it? Real meshes for buildings replaced by a model or photo tile,
footprint x height for all others. Rays go through the sign at 3 heights and at columns over its width; a column counts when a surface lies from 2 m behind to 1.5 m before the plane.
    sign_walls.py check            counts, writes data/tmp_lumen/sign_walls.npz
    sign_walls.py try | write      (after check) moves (< 5 m, same building) or takes out; also cleans the rooftop names (names()); write replaces signs.npy, signs_tiles.npy; list: data/derived/signs_changed_walls.npy"""
import sys,os,json,re,time,numpy as np,numba as nb,rasterio,shapely,pyarrow.parquet as pq
sys.path.insert(0,'/home/user/prd-atlas/src/common'); from proj import ll2xy
A='/home/user/prd-atlas/'; D=A+'data/derived/'; X0,Y1=-150000.,120000.; MV=5.0
B=np.load(D+'bld_items.npy',mmap_mode='r'); R=np.load(D+'bld_rings.npy',mmap_mode='r'); V=np.load(D+'bld_verts.npy',mmap_mode='r'); DEM=rasterio.open(D+'dem_30.tif').read(1)
LM=json.load(open(D+'bld_lm.json')); ENT={}
for f in('gz','hk','sz'):
    for e in json.load(open(f'{A}data/models/index_{f}.json')): ENT.setdefault(int(e.get('id') or 0) or LM.get(e['slug'],-1),e)
def dem(x,y):
    v=float(DEM[int(np.clip((Y1-y)//30,0,DEM.shape[0]-1)),int(np.clip((x-X0)//30,0,DEM.shape[1]-1))]); return max(v,1.) if v==v else 2.
def zb(b): q=B[b]; return dem((q['x0']+q['x1'])/2,(q['y0']+q['y1'])/2)
def rings(b):
    q=B[b]; return [np.asarray(V[int(s):int(s)+int(n),:2] if V.ndim==2 else None,'f8') for s,n in R[int(q['ring0']):int(q['ring0'])+int(q['nring'])]]
def poly(b): r=[k for k in rings(b) if len(k)>2]; p=shapely.Polygon(r[0],r[1:]); return p if p.is_valid else p.buffer(0)
def mesh(i):
    """triangles of a model in world metres"""
    e=ENT[i]; z=np.load(A+'data/models/'+e['slug']+'.npz'); v=z['v'].astype('f8'); x,y=ll2xy(float(e['lon']),float(e['lat'])); ro=np.radians(float(e.get('rot') or 0)); c,s=np.cos(ro),np.sin(ro)
    zz=0. if str(e.get('zref','')).startswith(('abs','msl')) else e.get('z0'); zz=max(dem(x,y),0.) if zz is None else float(zz)
    return np.stack([v[:,0]*c-v[:,1]*s+x,v[:,0]*s+v[:,1]*c+y,v[:,2]+zz],1)[z['f']]
def box(b):
    """walls and roof of a footprint as triangles"""
    q=B[b]; z=zb(b); lo,hi=z+float(q['h0']),z+float(q['h']); o=[]
    for r in rings(b):
        p=r; n=np.roll(r,-1,0); k=np.hypot(*(n-p).T)>.01; p,n=p[k],n[k]; m=len(p); f=lambda a,h: np.c_[a,np.full(m,h)]
        o+=[np.stack([f(p,lo),f(n,lo),f(n,hi)],1),np.stack([f(p,lo),f(n,hi),f(p,hi)],1)]
    return np.concatenate(o) if o else np.zeros((0,3,3))
@nb.njit(cache=False,fastmath=False)
def near(T,x0,y0,z0,x1,y1,z1):
    o=[]
    for i in range(len(T)):
        t=T[i]
        if min(t[0,0],t[1,0],t[2,0])<x1 and max(t[0,0],t[1,0],t[2,0])>x0 and min(t[0,1],t[1,1],t[2,1])<y1 and max(t[0,1],t[1,1],t[2,1])>y0 and min(t[0,2],t[1,2],t[2,2])<z1 and max(t[0,2],t[1,2],t[2,2])>z0: o.append(i)
    return np.array(o,dtype=np.int64)
@nb.njit(cache=False)
def rays(T,P,d,lo,hi,K):
    """distances along d (lo..hi) of all hits of rays from the points P; nan = none"""
    H=np.full((len(P),K),np.nan)
    for j in range(len(P)):
        n=0; o=P[j]
        for i in range(len(T)):
            a=T[i,0]; e1=T[i,1]-a; e2=T[i,2]-a; h=np.array([d[1]*e2[2]-d[2]*e2[1],d[2]*e2[0]-d[0]*e2[2],d[0]*e2[1]-d[1]*e2[0]]); det=e1[0]*h[0]+e1[1]*h[1]+e1[2]*h[2]
            if abs(det)<1e-9: continue
            s=o-a; u=(s[0]*h[0]+s[1]*h[1]+s[2]*h[2])/det
            if u<-1e-6 or u>1+1e-6: continue
            q=np.array([s[1]*e1[2]-s[2]*e1[1],s[2]*e1[0]-s[0]*e1[2],s[0]*e1[1]-s[1]*e1[0]]); w=(d[0]*q[0]+d[1]*q[1]+d[2]*q[2])/det
            if w<-1e-6 or u+w>1+1e-6: continue
            t=(e2[0]*q[0]+e2[1]*q[1]+e2[2]*q[2])/det
            if t<lo or t>hi: continue
            if n<K: H[j,n]=t; n+=1
            else:
                k=0
                for m in range(K):
                    if H[j,m]<H[j,k]: k=m
                if t>H[j,k]: H[j,k]=t
    return H
@nb.njit(cache=False)
def shift(H,k,st,dz,best):
    """smallest move (columns i*st along the wall, dn along the normal) with a surface close behind >= 80 % of 12 columns and little in front"""
    m=(H.shape[0]-12)//(2*k); bi,bd=-99,0.
    for i in range(-m,m+1):
        for q in range(-19,20):
            dn=q*.25; v=np.sqrt((i*st)**2+dn*dn+dz*dz)
            if v>=best: continue
            nc=0; fr=0
            for c in range(12):
                r=0
                for z in range(H.shape[1]):
                    a=False; b=False
                    for j in range(H.shape[2]):
                        h=H[(i+m)*k+c,z,j]
                        if h>=dn-1. and h<=dn+.05: a=True
                        if h>dn+.05 and h<dn+2.5: b=True
                    r+=a; fr+=b
                nc+=r>=2
            if nc>=9.6 and fr<.15*12*H.shape[1]: best=v; bi=i; bd=dn
    return best,bi,bd
def cand(T,p,r,z0,z1): return T[near(T,p[0]-r,p[1]-r,z0,p[0]+r,p[1]+r,z1)]
DZ=[0,-.5,.5,-1,1,-1.5,-2,2,-3,3,-4,4]
def wall(T,s,isnt=None):
    """fascia, box, tubes, screen flat on a wall -> (share of width, new position or None)"""
    p=np.array([s['x'],s['y'],s['z']],'f8'); n=np.array([s['nx'],s['ny'],0.],'f8'); t=np.array([-n[1],n[0],0.]); w,h=float(s['w']),float(s['h']); C=cand(T,p,w/2+9,p[2]-h/2-5,p[2]+h/2+5)
    if not len(C): return 0.,None
    zr=np.array([-.35,0.,.35])*h; c0=((np.arange(12)+.5)/12-.5)*w
    def cover(ds,dn,dz,a,b):
        Q=(p+t*ds+np.array([0,0,dz]))[None]+c0[:,None]*t; Q=(Q[:,None]+zr[None,:,None]*np.array([0,0,1.])).reshape(-1,3); H=rays(C,Q,n,-7.,7.,8).reshape(12,3,8); ok=((H>=dn+a)&(H<=dn+b)).any(2); return (ok.sum(1)>=2).mean(),H
    f,H0=cover(0,0,0,-2.,1.5)
    if f>=.8: return f,None
    g=w/12; k=max(1,int(np.ceil(.5/g-1e-9))); m=int(MV/(k*g)); nc=12+2*m*k; cs=(np.arange(nc)+.5-nc/2)*g; best=(MV,None)
    for dz in DZ:
        if abs(dz)>=best[0]: continue
        Q=(p+np.array([0,0,dz]))[None]+cs[:,None]*t; Q=(Q[:,None]+zr[None,:,None]*np.array([0,0,1.])).reshape(-1,3); H=rays(C,Q,n,-7.,7.,8).reshape(nc,3,8); v,i,dn=shift(H,k,k*g,float(dz),best[0])
        if i>-99: x=H[(i+m)*k:(i+m)*k+12]; x=x[(x>=dn-1.)&(x<=dn+.05)]; best=(v,p+t*(i*k*g)+n*(float(np.quantile(x,.95))+.22)+np.array([0,0,dz]))
    return f,best[1]
def blade(T,s):
    """sign standing out from the wall: n lies along the wall; the wall is beside its inner edge"""
    p=np.array([s['x'],s['y'],s['z']],'f8'); d=np.array([s['nx'],s['ny'],0.],'f8'); w,h=float(s['w']),float(s['h']); o=np.array([d[1],-d[0],0.])   # outward as in emit(): normal of the edge = (dy,-dx)
    C=cand(T,p,w/2+9,p[2]-h/2-5,p[2]+h/2+5)
    if not len(C): return 0.,None
    zr=((np.arange(8)+.5)/8-.5)*h; inn=p-o*(w/2)
    def cover(ds,dz):
        Q=(inn+d*ds+np.array([0,0,dz]))[None]+zr[:,None]*np.array([0,0,1.]); return rays(C,Q,o,-8.,w+3.,8)
    H=cover(0,0); f=((H>=-2.35)&(H<=.5)).any(1).mean()
    if f>=.8: return f,None
    best=(MV,None)
    for dz in DZ:
        if abs(dz)>=best[0]: continue
        for ds in(0,.5,-.5,1,-1,1.5,-1.5,2,-2,3,-3,4,-4):
            if np.hypot(ds,dz)>=best[0]: continue
            H=cover(ds,dz)
            for dn in np.arange(-4.75,5,.25):
                k=float(np.sqrt(ds*ds+dn*dn+dz*dz))
                if k<best[0] and ((H>=dn-.6)&(H<=dn+.05)).any(1).mean()>=.8 and ((H>dn+.05)&(H<dn+w+.4)).any(1).mean()<.15: g=H[(H>=dn-.6)&(H<=dn+.05)]; best=(k,p+d*ds+o*(float(np.quantile(g,.95))+.35)+np.array([0,0,dz]))
    return f,best[1]
def tops(C,Q,zmax):
    """highest surface under zmax at the points Q (n,2)"""
    H=rays(C,np.c_[Q,np.full(len(Q),zmax)],np.array([0.,0.,-1.]),0.,1000.,1) if 0 else -rays(C,np.c_[Q,np.zeros(len(Q))],np.array([0.,0.,-1.]),-zmax,20.,8); H=np.where(H<=zmax,H,np.nan)
    return np.where(np.isfinite(H).any(1),np.nanmax(np.where(np.isfinite(H),H,-1e9),1),np.nan)
def roof(T,s,P=None,zt=None):
    """letters and boards on posts: the foot (z-h/2) stands on a roof. Footprints: P polygon, zt roof height; meshes: P None, also 1.3 m in front, where the map draws it"""
    p=np.array([s['x'],s['y'],s['z']],'f8'); n=np.array([s['nx'],s['ny']],'f8'); t=np.array([-n[1],n[0]]); w,h=float(s['w']),float(s['h']); foot=p[2]-h/2; gap=1.2 if s['flags']&4 else .6; c0=((np.arange(12)+.5)/12-.5)*w
    if P is None:
        C=cand(T,p,w/2+9,foot-60,foot+8)
        if not len(C): return 0.,None
    def under(ds,dn):
        o=[]
        for a in((0.,) if P is not None else(0.,1.3)):
            Q=p[:2]+t*ds+n*(dn+a)+c0[:,None]*t; o.append(np.where(shapely.contains_xy(P,Q[:,0],Q[:,1]),zt,np.nan) if P is not None else tops(C,Q,foot+6))
        return o
    z=under(0,0); f=np.min([((q>=foot-2.2)&(q<=foot+.5)).mean() for q in z])
    if f>=.8: return f,None
    best=(MV,None)
    for ds in np.arange(-4.5,5,.75):
        for dn in np.arange(-4.75,3,.5):
            k0=np.hypot(ds,dn)
            if k0>=best[0]: continue
            z=under(ds,dn); q=np.concatenate(z)
            if np.isfinite(q).mean()<.8: continue
            m=float(np.nanmedian(q)); dz=m+gap-foot; k=float(np.hypot(k0,dz))
            if k<best[0] and np.min([(abs(a-m)<1.).mean() for a in z])>=.8: best=(k,np.array([*(p[:2]+t*ds+n*dn),p[2]+dz]))
    return f,best[1]
def one(T,s,b):
    if s['kind']==4 and s['tid']>=0 or s['kind']==4: 
        if b>=0 and T is None: q=B[b]; return roof(None,s,poly(b),zb(b)+float(q['h']))
        return roof(T,s)
    T=box(b) if T is None else T; return blade(T,s) if s['flags']&1 else wall(T,s)
def run(S,only=None):
    n=len(S); only=np.ones(n,bool) if only is None else only; b=S['bld'].astype(int); lm=np.where(b<0,0,B['lm'][np.where(b<0,0,b)]).astype(int); F=np.full(n,np.nan,'f4'); N=np.full((n,3),np.nan); W=np.zeros(n,'u1'); cnt=0; t0=time.time()   # W 1 footprint 2 mesh
    for i in np.unique(lm[only]):
        T=mesh(i) if i and i in ENT and os.path.exists(A+'data/models/'+ENT[i]['slug']+'.npz') else None
        J=np.flatnonzero((lm==i)&(b>=0)&only)
        for j in J:
            f,m=one(T,S[j],b[j]); cnt+=1; w=1 if T is None else 2
            if f<.8 and m is None and T is not None and i>3000: f2,m2=one(None,S[j],b[j]); f,m,w=(f2,m2,1) if f2>=.8 or m2 is not None else(f,m,w)   # row only near the model: its own box is drawn
            F[j]=f; W[j]=w
            if m is not None: N[j]=m
        if time.time()-t0>15: t0=time.time(); print(i,cnt,flush=True)
    BX=np.c_[B['x0'],B['y0'],B['x1'],B['y1']]
    for j in np.flatnonzero((b<0)&only):      # big harbour signs without a building row: everything that stands within 15 m
        s=S[j]; x,y=float(s['x']),float(s['y']); r=float(s['w'])/2+15; c=np.flatnonzero((BX[:,0]<x+r)&(BX[:,2]>x-r)&(BX[:,1]<y+r)&(BX[:,3]>y-r)); ms={int(B['lm'][q]) for q in c}&set(ENT); T=[cand(mesh(m),np.r_[x,y,0.],r+20,-20,900) for m in ms]+[box(q) for q in c if int(B['lm'][q]) not in ENT and B['h'][q]>0]
        T=np.concatenate(T); f,m=wall(T,s); g,k=roof(T,s); F[j]=max(f,g); W[j]=2
        if F[j]<.8: o=[q for q in(m,k) if q is not None]; N[j]=min(o,key=lambda q:np.linalg.norm(q-[x,y,s['z']])) if o else np.nan
    return F,N,W
HOT=re.compile(r'酒店|賓館|宾馆|飯店|饭店|旅館|旅馆|公寓|度假|客棧|客栈|\bhotels?\b|\binn\b|resort',re.I)
BRAND=re.compile(r'Hilton|Sheraton|Westin|Pullman|Hampton|DoubleTree|Marriott|Hyatt|InterContinental|Crowne|Fraser|Ascott|Raffles|Banyan|Wynn|MGM|Venetian|Parisian|Studio City|Palazzo Versace|The 13|Nüwa|Paiza|KARL|Upper House|Harbourview|B\.P\. International|EAST, Hong|ARTUS|喜来登|希尔顿|假日',re.I)
VENUE=re.compile(r'Lobby|\bBar\b|Room|Pool|School|Ballroom|Club|Personal|Cargo|大堂|茶|廳|厅|餐|吧$|軒|菜|協會|协会|用品|食|會$|宿舍')
def rubbish(z,e,g,src,r):
    """rooftop letters by rule: only names that such letters carry: hotels, offices, factories, named blocks. Open place lists also hold estates, wishes, travel notes and cut-off names"""
    n=z+' '+e
    if g==5:
        if VENUE.search(n) or(r==1 and re.search(r'澳門|北京|英國|台灣|Macau|Taiwan|VTC|HKU',n)): return True
        if src.startswith('osm'): return not(HOT.search(n) or BRAND.search(n))
        return not(z and(HOT.search(z)))
    if not z: return True
    return bool(re.match(r'号楼|栋|期|区',z) or z in('宿舍','办公楼','综合楼','大厦') or re.search(r'处$|部$|公司$|管理',z))
def names(S,t):
    """0 keep, 3 no rooftop name, 4 several at one place (the best stays), 5 official roof board: the text was only guessed from the shops in the house, so it shows none"""
    A=np.zeros(len(S),'u1'); r4=np.flatnonzero((S['kind']==4)&(S['bld']>=0))
    for j in r4:
        k=int(S['tid'][j]); z,e=(t['zh'][k] or '',t['en'][k] or '') if k>=0 else('','')
        if S['flags'][j]&4: A[j]=0 if k>=0 and t['group'][k]==4 and re.search(r'銀行|保險',z) else 5
        elif rubbish(z,e,t['group'][k],t['src'][k],t['region'][k]): A[j]=3
    q=r4[A[r4]!=3]; key=np.round(np.c_[S['x'],S['y'],S['z']][q],1); _,i=np.unique(key,axis=0,return_inverse=True); i=i.ravel(); rank=[(0 if S['flags'][j]&4 and A[j]==0 else 1 if S['flags'][j]&4 else 2 if t['src'][S['tid'][j]].startswith('osm') else 3) for j in q]; seen=set()
    for m in np.lexsort((q,rank)):
        if i[m] in seen: A[q[m]]=4
        seen.add(i[m])
    return A
def hits(S,mv,old):
    """moved signs that now overlap another one (and did not before)"""
    from scipy.spatial import cKDTree
    f=lambda S:np.c_[S['x'],S['y'],S['z']].astype('f8'); P,Q=f(S),f(old); K=cKDTree(P); bad=set()
    def ov(P,i,j):
        d=P[j]-P[i]; n=np.array([S['nx'][i],S['ny'][i]]); m=float(n@[S['nx'][j],S['ny'][j]]); 
        return abs(m)>.9 and abs(d[:2]@n)<.6 and min(S['w'][i],S['w'][j])*.3<(S['w'][i]+S['w'][j])/2-abs(-d[0]*n[1]+d[1]*n[0]) and min(S['h'][i],S['h'][j])*.3<(S['h'][i]+S['h'][j])/2-abs(d[2])
    for i in mv:
        for j in K.query_ball_point(P[i],S['w'][i]/2+S['h'][i]/2+20):
            if j!=i and j not in bad and ov(P,i,j) and not ov(Q,i,j): bad.add(i); break
    return np.array(sorted(bad),int)
def region(x,y): return rasterio.open(D+'region_30.tif').read(1)[((Y1-y)//30).astype(int),((x-X0)//30).astype(int)]
def table(S,F,N,W):
    reg=region(S['x'],S['y'])
    for r,nm in enumerate(('mainland','Hong Kong','Macau')):
        for g,kk in(('wall',(S['kind']!=4)&(S['flags']&1==0)),('blade',(S['kind']!=4)&(S['flags']&1>0)),('roof',S['kind']==4)):
            for w in(1,2): k=(reg==r)&kk&(W==w); bad=k&(F<.8); print(nm,g,('footprint','mesh')[w-1],'rows',k.sum(),'fail',bad.sum(),'movable',(bad&np.isfinite(N[:,0])).sum())
def save(n,a,tiles):
    k=((a['y'].astype('f8')+120000)/2000).astype(int).clip(0,119)*143+((a['x'].astype('f8')+150000)/2000).astype(int).clip(0,142); o=np.argsort(k,kind='stable'); a=a[o]; c=np.bincount(k,minlength=120*143); t=np.stack([np.cumsum(c)-c,c],1).reshape(120,143,2).astype(np.load(D+tiles+'.npy').dtype)
    np.save(D+n+'.new.npy',a); np.save(D+tiles+'.new.npy',t); os.replace(D+n+'.new.npy',D+n+'.npy'); os.replace(D+tiles+'.new.npy',D+tiles+'.npy'); return o
if __name__=='__main__':
    S=np.load(D+'signs.npy'); C=A+'data/tmp_lumen/sign_walls.npz'
    if sys.argv[1]=='check': F,N,W=run(S); np.savez(C,F=F,N=N,W=W,n=len(S)); table(S,F,N,W)
    else:
        z=np.load(C); F,N,W=z['F'],z['N'],z['W']; assert z['n']==len(S); r=(W==1)&(F<.8); f,n_,_=run(S,r); F[r],N[r]=f[r],n_[r]; t=pq.read_table(D+'signs.parquet').to_pydict(); old=S.copy(); act=names(S,t); reg=region(S['x'],S['y'])
        for j in np.flatnonzero((act==5)&(S['tid']>=0)|((act==5)&(S['lf']>1))): S['tid'][j]=-1; S['bg'][j]=(40,40,44); S['fg'][j]=(250,248,240); S['lb'][j]=0; S['lf'][j]=.3; m=(np.array([250,248,240])/255.)**2.2*.3*.22; S['r'][j],S['g'][j],S['b'][j]=m
        keep=(act!=3)&(act!=4); bad=keep&(F<.8); mv=bad&np.isfinite(N[:,0]); act[bad&~mv]=2; act[mv]=np.where(act[mv]==5,6,1); keep&=~bad|mv
        for i,k in enumerate('xyz'): S[k][mv]=N[mv,i]
        F2,_,_=run(S,mv); w=mv&(F2<.75); act[w]=2; keep&=~w; mv&=~w; print('moved, second test failed',w.sum()); ix=np.flatnonzero(keep); at=np.full(len(S),-1); at[ix]=np.arange(len(ix)); h=ix[hits(S[ix],at[np.flatnonzero(mv)],old[ix])]; act[h]=7; keep[h]=False; mv[h]=False
        L=np.zeros(int((act>0).sum()),[('old','i4'),('new','i4'),('action','u1'),('tid','i4'),('bld','i4'),('region','u1'),('p0','f4',3),('p1','f4',3),('w','f4'),('h','f4')]); q=np.flatnonzero(act); L['old']=q; L['action']=act[q]; L['tid']=old['tid'][q]; L['bld']=old['bld'][q]; L['region']=reg[q]; L['w']=S['w'][q]; L['h']=S['h'][q]
        for i,k in enumerate('xyz'): L['p0'][:,i]=old[k][q]; L['p1'][:,i]=np.where(keep[q],S[k][q],np.nan)
        for r,nm in enumerate(('mainland','Hong Kong','Macau')): print(nm,'rows',(reg==r).sum(),dict(zip(('moved','no wall: out','rooftop name: out','second at one place: out','text off','moved, text off','overlap after move: out'),[int(((act==a)&(reg==r)).sum()) for a in range(1,8)])))
        if sys.argv[1]=='write':
            o=save('signs',S[keep],'signs_tiles'); new=np.full(len(S),-1); new[np.flatnonzero(keep)[o]]=np.arange(int(keep.sum())); L['new']=new[q]; np.save(D+'signs_changed_walls.npy',L); print('written',keep.sum())
