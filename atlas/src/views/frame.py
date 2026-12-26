"""Fast composition check of a perspective camera: z-buffer image with plain shading and a test of the camera position.
usage: frame.py name [name…] [--w 1000] [--out dir]      cameras: src/views/cams/<name>.json (keys as in src/lumen/build_scene.py)"""
import sys,os,json,time,glob,numpy as np,numba as nb,rasterio,shapely
from rasterio.windows import Window
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE+'/../common'); sys.path.insert(1,HERE+'/../../data/raw/lumen/py')
from proj import ll2xy,xy2ll,EXTENT,A; import mapbox_earcut as earcut
D=A+'/data/derived/'; X0,Y0,X1,Y1=EXTENT; Image.MAX_IMAGE_PIXELS=None
DEF=json.load(open(HERE+'/default.json'))
def cam(name): return dict(DEF,**json.load(open(f'{HERE}/cams/{name}.json')))
def ras(name,x0,y1,res,w,h,band=1,rs=1):
    with rasterio.open(D+name) as d:
        r=d.res[0]; return d.read(band,window=Window((x0-X0)/r,(Y1-y1)/r,w*res/r,h*res/r),out_shape=((h,w) if np.isscalar(band) else (len(band),h,w)),boundless=True,fill_value=0,resampling=rasterio.enums.Resampling(rs))
def dem(x0,y1,res,w,h):
    a=ras('dem_30.tif',x0,y1,res,w,h).astype('f4')
    if x0+w*res>12750 and x0<76680 and y1>-84390 and y1-h*res<-36150:
        b=ras('dem_hk5.tif',x0,y1,res,w,h).astype('f4'); a=np.where(np.isfinite(b)&(b!=0)&(b>-50),b,a)
    return np.nan_to_num(a,nan=-3.)
@nb.njit(fastmath=True)
def draw(t,col,P,r,u,f,T,cx,cy,W,H,zb,img,sun,vis):
    """triangles t[n,3,3] with colour col[n,3]; two-sided; clipped at 0.5 m"""
    q=np.empty((4,3)); s=np.empty((3,3)); k=W/2/T; hz=(.74,.80,.86)
    for i in range(len(t)):
        for a in range(3):
            d0,d1,d2=t[i,a,0]-P[0],t[i,a,1]-P[1],t[i,a,2]-P[2]; s[a,0]=d0*r[0]+d1*r[1]; s[a,1]=d0*u[0]+d1*u[1]+d2*u[2]; s[a,2]=d0*f[0]+d1*f[1]+d2*f[2]
        n=0
        for a in range(3):
            b=(a+1)%3; za,ze=s[a,2],s[b,2]
            if za>.5: q[n]=s[a]; n+=1
            if (za>.5)!=(ze>.5): w=(.5-za)/(ze-za); q[n]=s[a]+(s[b]-s[a])*w; n+=1
        if n<3: continue
        ax,ay,az=t[i,1,0]-t[i,0,0],t[i,1,1]-t[i,0,1],t[i,1,2]-t[i,0,2]; bx,by,bz=t[i,2,0]-t[i,0,0],t[i,2,1]-t[i,0,1],t[i,2,2]-t[i,0,2]
        nx,ny,nz=ay*bz-az*by,az*bx-ax*bz,ax*by-ay*bx; l=np.sqrt(nx*nx+ny*ny+nz*nz)
        if l<1e-9: continue
        if (t[i,0,0]-P[0])*nx+(t[i,0,1]-P[1])*ny+(t[i,0,2]-P[2])*nz>0: l=-l
        sh=.42+.18*nz/l+.62*max(0.,(nx*sun[0]+ny*sun[1]+nz*sun[2])/l)
        for m in range(1,n-1):
            x0,y0,i0=cx+q[0,0]/q[0,2]*k,cy-q[0,1]/q[0,2]*k,1/q[0,2]; x1,y1,i1=cx+q[m,0]/q[m,2]*k,cy-q[m,1]/q[m,2]*k,1/q[m,2]; x2,y2,i2=cx+q[m+1,0]/q[m+1,2]*k,cy-q[m+1,1]/q[m+1,2]*k,1/q[m+1,2]
            ar=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
            if abs(ar)<1e-9: continue
            for y in range(max(0,int(np.ceil(max(min(y0,y1,y2),-9.)-.5))),min(H-1,int(np.floor(min(max(y0,y1,y2),H+9.)-.5)))+1):
                Y=y+.5
                for x in range(max(0,int(np.ceil(max(min(x0,x1,x2),-9.)-.5))),min(W-1,int(np.floor(min(max(x0,x1,x2),W+9.)-.5)))+1):
                    X=x+.5; w1=((X-x0)*(y2-y0)-(x2-x0)*(Y-y0))/ar; w2=((x1-x0)*(Y-y0)-(X-x0)*(y1-y0))/ar
                    if w1<0 or w2<0 or w1+w2>1: continue
                    iz=i0+(i1-i0)*w1+(i2-i0)*w2
                    if iz>zb[y,x]:
                        zb[y,x]=iz; g=np.exp(-1/iz/vis)
                        for c in range(3): img[y,x,c]=col[i,c]*sh*g+hz[c]*(1-g)
PAL=np.array([[.86,.82,.75],[.80,.74,.66],[.88,.86,.82],[.74,.72,.69],[.82,.70,.62],[.70,.76,.80]])
def geometry(V,O,C,hv,T,R):
    """yield (triangles, colours) in scene coordinates (offset O)"""
    rv=np.array([hv[1],-hv[0]])
    def vis(x,y,rad,R=R): dx,dy=x-C[0],y-C[1]; z=dx*hv[0]+dy*hv[1]; return ((z>-rad-40)&(np.abs(dx*rv[0]+dy*rv[1])<z*T*1.15+(rad+60)*1.6)&(z<R+rad))|(np.hypot(dx,dy)<rad+250)
    prev=None
    for ext,res in((1000,10 if R<6000 else 20),(5000,40),(20000,120),(60000,500)):
        if prev and R<6000 and prev>R*1.3: break
        n=int(2*ext/res); x0,y1=np.floor((C[0]-ext)/res)*res,np.ceil((C[1]+ext)/res)*res; z=dem(x0-res/2+O[0],y1+res/2+O[1],res,n+1,n+1); lm=ras('land_mask_10.tif',x0-res/2+O[0],y1+res/2+O[1],res,n+1,n+1,rs=0)>0
        z=np.where(lm,np.maximum(z,1.3),.35); a=np.moveaxis(ras('albedo_10.tif',x0+O[0],y1+O[1],res,n,n,band=[1,2,3]).astype('f4')/255,0,2)**1.1
        X,Y=np.meshgrid(x0+np.arange(n+1)*res,y1-np.arange(n+1)*res); G=np.stack([X,Y,z],-1); mx,my=X[:-1,:-1]+res/2,Y[:-1,:-1]-res/2; k=vis(mx,my,res,6e4)   # hills run on far behind the last buildings
        if prev: k&=~((np.abs(mx-pc[0])<prev-1)&(np.abs(my-pc[1])<prev-1))
        w=~lm[:-1,:-1]&~lm[1:,1:]; a[w]=(.30,.42,.47); p0,p1,p2,p3=G[:-1,:-1][k],G[:-1,1:][k],G[1:,1:][k],G[1:,:-1][k]; c=a[k]*1.25; yield np.concatenate([np.stack([p0,p3,p2],1),np.stack([p0,p2,p1],1)]),np.concatenate([c,c])
        if res<=40: Zs.append((x0,y1,res,z))
        pc=(x0+ext,y1-ext); prev=ext
    lmid=json.load(open(D+'bld_lm.json')); have=set()                                   # landmarks
    for ip in sorted(glob.glob(A+'/data/models/index_*.json')):
        for e in json.load(open(ip)):
            x,y=map(float,ll2xy(e['lon'],e['lat'])); x-=O[0];y-=O[1]; p=A+'/data/models/'+e['slug']+'.npz'; have.add(e['slug'])
            if e['slug'] in V.get('hide',[]) or not os.path.exists(p) or not vis(x,y,2500. if 'bridge' in e['slug'] else float(np.hypot(*(np.array(e['bbox'])[[3,4]]-np.array(e['bbox'])[[0,1]])))/2+60 if 'bbox' in e else 200.): continue
            z=np.load(p); ro=np.radians(e.get('rot',0) or 0); v=z['v'].astype('f8'); zb=0. if str(e.get('zref','')).startswith(('abs','msl')) else e['z0'] if e.get('z0') is not None else float(zat(x,y)[0]); v=np.stack([v[:,0]*np.cos(ro)-v[:,1]*np.sin(ro)+x,v[:,0]*np.sin(ro)+v[:,1]*np.cos(ro)+y,v[:,2]+zb],1); yield v[z['f']],z['c']/255.
    skip=[lmid[s] for s in have if s in lmid]; BI=np.load(D+'bld_items.npy',mmap_mode='r'); BT=np.load(D+'bld_tiles.npy'); BR=np.load(D+'bld_rings.npy',mmap_mode='r'); BV=np.load(D+'bld_verts.npy',mmap_mode='r'); hide=[(*map(float,ll2xy(a[0],a[1])),a[2]) for a in V.get('hide',[]) if not isinstance(a,str)]; nbld=0
    for ty in range(120):
        for tx in range(143):
            s,c=BT[ty,tx]
            if not c or not vis(np.float64(X0+tx*2000+1000-O[0]),np.float64(Y0+ty*2000+1000-O[1]),1500.): continue
            B=np.asarray(BI[s:s+c]); mx,my=(B['x0'].astype('f8')+B['x1'])/2-O[0],(B['y0'].astype('f8')+B['y1'])/2-O[1]; rad=np.hypot(B['x1']-B['x0'],B['y1']-B['y0'])/2; d=np.hypot(mx-C[0],my-C[1]); k=vis(mx,my,rad)&~np.isin(B['lm'],skip)&(B['h']>1.5)&((d<4000)|(B['h']>9)|(rad>25))
            for hx,hy,hr in hide: k&=np.hypot(mx+O[0]-hx,my+O[1]-hy)>=hr
            B=B[k]
            if not len(B): continue
            rr=np.asarray(BR[B['ring0'].astype(int)]).astype(np.int64); zz=zat(mx[k],my[k]); h=B['h']; T_=[];K=[]; col=PAL[B['seed']%len(PAL)]*np.where(B['cls']==4,.82,1.)[:,None]; nbld+=len(B); v0=int(rr[:,0].min()); VV=np.asarray(BV[v0:int(rr.sum(1).max())]).astype('f8')-O
            nv=rr[:,1]; vb=np.repeat(np.arange(len(B)),nv); st=np.r_[0,np.cumsum(nv)[:-1]]; j=np.arange(nv.sum())-np.repeat(st,nv); s0=np.repeat(rr[:,0]-v0,nv); a=VV[s0+j]; b=VV[s0+np.where(j+1==np.repeat(nv,nv),0,j+1)]; lo=np.where(B['h0']>.2,zz+B['h0'],zz-4)[vb]; hi=(zz+h)[vb]; c3=lambda p,z: np.c_[p,z]
            yield np.concatenate([np.stack([c3(a,lo),c3(b,lo),c3(b,hi)],1),np.stack([c3(a,lo),c3(b,hi),c3(a,hi)],1)]),np.concatenate([col[vb]]*2)
            for i in range(len(B)):
                v=VV[rr[i,0]-v0:rr[i,0]-v0+nv[i]]
                try: q=np.asarray(earcut.triangulate_float64(v-v[0],np.array([len(v)],'u4'))).reshape(-1,3)
                except Exception: continue
                if len(q): T_.append(np.c_[v,np.full(len(v),zz[i]+h[i])][q]); K.append(np.full(len(q),i))
            if T_: yield np.concatenate(T_),col[np.concatenate(K)]*.86
            if np.hypot(X0+tx*2000+1000-O[0]-C[0],Y0+ty*2000+1000-O[1]-C[1])<2500: near.append((B,rr,VV,v0,zz))
    import rail_mesh; tr=[];pal=[]                                                      # railway, the same mesh as in the final scene
    def pm(c,e=(0,0,0),m=0,seed=0): pal.append(np.clip(np.array(c)**(1/2.2)*1.05,0,1)); return len(pal)-1
    def add(t,k,ids): tr.append((np.asarray(t,'f8'),np.broadcast_to(ids,len(t))))
    def obox(c,h,cs,sn,p):
        n=len(c); h=np.broadcast_to(h,(n,3)); cs,sn,p=[np.broadcast_to(q,n) for q in(cs,sn,p)]; ax=np.stack([cs,sn,0*cs],1)*h[:,:1]; ay=np.stack([-sn,cs,0*cs],1)*h[:,1:2]; az=np.c_[np.zeros((n,2)),h[:,2]]; P=[c+i*ax+j*ay+k*az for k in(-1,1) for i,j in((-1,-1),(1,-1),(1,1),(-1,1))]
        for q in((4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)): add(np.concatenate([np.stack([P[q[0]],P[q[1]],P[q[2]]],1),np.stack([P[q[0]],P[q[2]],P[q[3]]],1)]),0,np.r_[p,p])
    reg=int(ras('region_30.tif',C[0]+O[0]-15,C[1]+O[1]+15,30,1,1,rs=0)[0,0])
    sg=np.load(D+'signs.npy',mmap_mode='r'); k=np.nonzero(np.hypot(sg['x']-O[0]-C[0],sg['y']-O[1]-C[1])<700)[0]   # signs as plain boards
    if len(k):
        q=np.array(sg[k]); c=np.c_[q['x']-O[0],q['y']-O[1],q['z']].astype(float); u=np.c_[-q['ny'],q['nx'],np.zeros(len(q))]*q['w'][:,None]/2; h=np.c_[np.zeros((len(q),2)),q['h']/2]; n=np.c_[q['nx'],q['ny'],np.zeros(len(q))]*.06; mt=np.array([pm(tuple((np.maximum(b,f)/255.)**2.2)) for b,f in zip(q['bg'].astype(float),q['fg'].astype(float))]); add(rail_mesh.quads(c-u-h+n,c+u-h+n,c+u+h+n,c-u+h+n),0,np.r_[mt,mt])
    print('  rail:',rail_mesh.rail_scene(dict(C=C,O=O,R=R,infr=lambda x,y,mar=30.,rad=0.,**k: vis(np.asarray(x,'f8'),np.asarray(y,'f8'),rad+mar),zat=zat,pm=pm,add=add,obox=obox,inst=None,lights=[],ldtype=[('p','f4',3),('e','f4',3),('n','f4',3),('k','u4'),('r','f4'),('x','u4')],view=V,left=reg in(1,2),region=reg)))
    pal=np.array(pal)
    for t,i in tr: yield t,pal[i]
    print('  buildings',nbld)
def zat(x,y):
    x,y=np.atleast_1d(np.asarray(x,'f8')),np.atleast_1d(np.asarray(y,'f8')); o=np.full(len(x),1.3); done=np.zeros(len(x),bool)
    for x0,y1,res,z in Zs:
        i,j=((x-x0)/res+.5).astype(int),((y1-y)/res+.5).astype(int); k=(i>=0)&(j>=0)&(i<z.shape[1])&(j<z.shape[0])&~done; o[k]=z[j[k],i[k]]; done|=k
    k=~done
    if k.any():
        xa,ya=x[k].min()-60,y[k].max()+60; a=ras('dem_30.tif',xa+OO[0],ya+OO[1],60,int((x[k].max()-xa)/60)+2,int((ya-y[k].min())/60)+2); o[k]=np.maximum(np.nan_to_num(a[((ya-y[k])/60).astype(int),((x[k]-xa)/60).astype(int)]),1.3)
    return o
def frame(name,W=1000,out=None):
    global Zs,near,OO
    t0=time.time(); V=cam(name); Zs=[];near=[]; x,y=map(float,ll2xy(V['lon'],V['lat'])); lx,ly=map(float,ll2xy(*V['look'][:2])); O=OO=np.array([round(x),round(y)],float); C=np.array([x,y])-O; g=float(dem(x-15,y+15,30,1,1)[0,0]); g5=float(dem(x-2.5,y+2.5,5,1,1)[0,0]); cz=V['z'] if 'z' in V else max(g,1.)+V['h']; can=int(ras('canopy_4.tif',x-2,y+2,4,1,1,rs=0)[0,0])
    hd=np.arctan2(lx-x,ly-y); el=0. if V.get('level') else np.arctan2(V['look'][2]-cz,np.hypot(lx-x,ly-y)); f=np.array([np.sin(hd)*np.cos(el),np.cos(hd)*np.cos(el),np.sin(el)]); r=np.array([np.cos(hd),-np.sin(hd),0.]); u=np.cross(r,f); T=np.tan(np.radians(V['hfov'])/2); H=int(round(W/V['aspect']/2)*2); P=np.r_[C,cz]
    sa,se=np.radians(V.get('sun',[232,42])); sun=np.array([np.sin(sa)*np.cos(se),np.cos(sa)*np.cos(se),np.sin(se)]); ss=2; zb=np.zeros((H*ss,W*ss)); img=np.zeros((H*ss,W*ss,3)); img[:]=(np.array([.74,.80,.86])-np.linspace(.16,0,H*ss)[:,None]*np.array([1.8,1.,.3]))[:,None]
    for t,c in geometry(V,O,C,np.array([np.sin(hd),np.cos(hd)]),T,V['range']): draw(np.asarray(t,'f8'),np.asarray(c,'f8'),P,r,u,f,T,W*ss/2,V['cy']*H*ss,W*ss,H*ss,zb,img,sun,40000.)
    out=out or A+'/out/views/frames'; os.makedirs(out,exist_ok=True); a=(np.clip(img,0,1)**(1/1.25)*255).astype('u1'); Image.fromarray(a).resize((W,H),Image.BOX).save(f'{out}/{name}.png')
    bad=[]; pt=shapely.Point(C); dm=(1e9,0)
    for B,rr,VV,v0,zz in near:
        for i in np.nonzero((B['x0']-O[0]<C[0]+80)&(B['x1']-O[0]>C[0]-80)&(B['y0']-O[1]<C[1]+80)&(B['y1']-O[1]>C[1]-80))[0]:
            if rr[i,1]<3: continue
            q=shapely.Polygon(VV[rr[i,0]-v0:rr[i,0]-v0+rr[i,1]]).distance(pt); top=float(zz[i]+B['h'][i]); dm=min(dm,(q,top))
            if q<6 and cz<top+3: bad.append(f'building {q:.1f} m away, top {top:.0f}')
    lm=int(ras('land_mask_10.tif',x-5,y+5,10,1,1,rs=0)[0,0]); d=np.where(zb>0,1/np.maximum(zb,1e-9),1e9); near_=float(np.percentile(d,1)); sky=float((zb==0).mean())
    if cz<max(g,g5)+1.6: bad.append('below ground')
    if can and cz<max(g,g5)+can+2: bad.append(f'tree canopy {can} m')
    sg=np.load(D+'signs.npy',mmap_mode='r'); sd=np.hypot(sg['x']-O[0]-C[0],sg['y']-O[1]-C[1]); k=(sd<sg['w']/2+1.6)&(np.abs(sg['z']-cz)<sg['h']/2+.6); bad+=['inside a sign']*bool(k.any())
    print(f'{name}: z {cz:.0f} ground {g:.0f}/{g5:.0f} {"land" if lm else "WATER"} heading {np.degrees(hd)%360:.0f} tilt {np.degrees(el):.0f} nearest building {dm[0]:.0f} m (top {dm[1]:.0f}) closest 1% {near_:.0f} m sky {sky:.2f} {time.time()-t0:.0f}s  {"PROBLEM "+"; ".join(bad) if bad else "free"}',flush=True); return bad
if __name__=='__main__':
    arg=lambda k,d: type(d)(sys.argv[sys.argv.index(k)+1]) if k in sys.argv else d
    i=min([sys.argv.index(k) for k in('--w','--out') if k in sys.argv] or [len(sys.argv)]); N=sys.argv[1:i] or [os.path.basename(p)[:-5] for p in sorted(glob.glob(HERE+'/cams/*.json'))]
    for n in N:
        try: frame(n,arg('--w',1000),arg('--out','') or None)
        except Exception as e: import traceback; print(n,'FAILED'); traceback.print_exc()
