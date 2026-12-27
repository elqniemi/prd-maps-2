"""canopy_gaps.py masks | holes | fill | write FILE [OLD] | tiles | check | kinds | merge: holes in canopy_4.tif that are forest in both land covers.
The canopy source (Meta/WRI v2) marks cells as invalid with a mask; the import (src/terrain/s5_canopy.py) turned them into 0, so the map had no trees there. A second kind: places on steep N to NW slopes, in closed forest and green in the satellite mosaic, where the source itself says 0 (shadow in its photo, probably).
masks: outlines of the invalid cells -> data/tmp_ground/canopy/masks.pkl; holes: treeless forest patches of 0.5 ha and more on a 20 m grid -> holes.pkl, shade.npy; fill: new heights -> cells.pkl (window, values, kind); write: puts them into a copy.
Kind 1 = value of the source under its mask (where at least half of the cells within 40 m have trees, the height fits the forest around and the surface is as rough as real crowns; clouds give smooth, flat heights), 2 = estimated from the forest around, with the crown texture of forest nearby. Both are q 2. Cells outside the holes stay as they are."""
import os,sys,glob,pickle,time,numpy as np,rasterio,shapely; from rasterio.windows import Window; from rasterio.features import rasterize,shapes; from rasterio.transform import from_origin,Affine; from rasterio.warp import transform,transform_bounds,reproject,Resampling; from scipy import ndimage as nd; from shapely import STRtree
A='/home/user/prd-atlas/'; sys.path[:0]=[A+'src/common']; from proj import ll2xy,xy2ll,PRDTM
S=A+'data/staging_edge/'; G=A+'data/tmp_ground/canopy/'; X0,Y1=-158520.,120000.; t0=time.time(); say=lambda *a: print(*a,round(time.time()-t0),flush=True)
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_TIMEOUT='40',GDAL_HTTP_MAX_RETRY='4',GDAL_HTTP_RETRY_DELAY='3',GDAL_CACHEMAX='256'); U='/vsicurl/https://s3.us-west-2.amazonaws.com/us-west-2.opendata.source.coop/tge-labs/meta-chm-v2/chm/%s.tif'; CRS=rasterio.CRS.from_proj4(PRDTM)
op=lambda f: rasterio.open(f)
def rd(d,c0,r0,w,h): return d.read(1,window=Window(c0,r0,w,h),boundless=True,fill_value=0)
def masks():
    import pyarrow.parquet as pq; O=[]
    T=[x for x in pq.read_table(A+'data/work/chm_tiles.parquet',columns=['quadkey','bbox']).to_pylist() if x['bbox']['xmax']>112.0 and x['bbox']['xmin']<115.1 and x['bbox']['ymax']>21.6 and x['bbox']['ymin']<24.08]
    for x in T:
        s=rasterio.open(U%x['quadkey'],OVERVIEW_LEVEL=1); m=s.read_masks(1)==0
        for g,_ in shapes(m.astype('u1'),mask=m,transform=s.transform,connectivity=8):
            g=shapely.geometry.shape(g)
            def f(p): lo,la=transform('EPSG:3857','EPSG:4326',p[:,0],p[:,1]); return np.column_stack(ll2xy(np.array(lo),np.array(la)))
            O.append((x['quadkey'],shapely.transform(g,f).buffer(0)))
        say(x['quadkey'],len(O))
    pickle.dump(O,open(G+'masks.pkl','wb'))
def holes():
    L=op(S+'landcover_10.tif'); C=op(S+'canopy_4.tif'); D=op(S+'dem_10.tif'); al=op(S+'albedo_10.tif'); wc=op(A+'data/raw/terrain/wc2021_10.tif'); h,w=L.height//2,L.width//2; M=np.zeros((h,w),bool)
    for r in range(0,h,200):
        n=min(200,h-r); t=(L.read(1,window=Window(0,r*2,w*2,n*2))==2)
        v=np.full(t.shape,10,'u1'); a=wc.read(1,window=Window(0,r*2,w*2-852,n*2),boundless=True,fill_value=0) if r*20<240000 else np.zeros((n*2,w*2-852),'u1'); v[:,852:]=np.where(a==0,10,a); t&=v==10      # outside WorldCover's cut only the merged land cover (made from it) is known
        c=C.read(1,window=Window(0,r*5,w*5,n*5)); M[r:r+n]=(t.reshape(n,2,w,2).sum((1,3))>=3)&((c>=3).reshape(n,5,w,5).sum((1,3),dtype='i4')<=1)
    P=pickle.load(open(G+'masks.pkl','rb')); g1=[]
    for i,(q,g) in enumerate(P):
        b=g.bounds; c0,c1=max(0,int((b[0]-X0)//20)),min(w,int((b[2]-X0)//20)+1); r0,r1=max(0,int((Y1-b[3])//20)),min(h,int((Y1-b[1])//20)+1)
        if c1>c0 and r1>r0 and ((rasterize([(g,1)],out_shape=(r1-r0,c1-c0),transform=from_origin(X0+20*c0,Y1-20*r0,20,20),dtype='u1')>0)&M[r0:r1,c0:c1]).sum()*.04>=.5: g1.append(i)
    say('masks',len(P),'with 0.5 ha of forest',len(g1)); l,n=nd.label(M); a=np.bincount(l.ravel()); a[0]=0; bx=nd.find_objects(l); T=STRtree([P[i][1] for i in g1]); K=[]
    for k in np.nonzero(a>=13)[0]:
        s=bx[k-1]; r0,r1,c0,c1=max(0,s[0].start-5),min(h,s[0].stop+5),max(0,s[1].start-5),min(w,s[1].stop+5); H,W=r1-r0,c1-c0
        if a[k]>8000: continue                                                      # larger than 3 km2: open country, not a hole
        q=l[r0:r1,c0:c1]==k; ring=nd.binary_dilation(q,iterations=3)&~nd.binary_dilation(q); z=D.read(1,window=Window(c0*2,r0*2,W*2,H*2)).astype('f4').reshape(H,2,W,2).mean((1,3)); gy,gx=np.gradient(z,20.); sl=np.degrees(np.arctan(np.hypot(gx,gy)))
        if np.median(sl[q])<=25: continue
        an=np.arctan2(-gx,gy)[q]; asp=np.degrees(np.arctan2(np.sin(an).mean(),np.cos(an).mean()))%360; i,j=np.nonzero(q); near=len(T.query(shapely.box(X0+20*c0,Y1-20*r1,X0+20*c1,Y1-20*r0),predicate='intersects'))>0
        if not (asp>=292.5 or asp<=(45 if near else 22.5)): continue
        t=(C.read(1,window=Window(c0*5,r0*5,W*5,H*5))>=5).reshape(H,5,W,5).mean((1,3)); f=float((t[ring]>=.6).mean()); p=al.read(window=Window(c0*2,r0*2,W*2,H*2)).astype('f4').reshape(3,H,2,W,2).mean((2,4)); red=(p[0][q].mean()/p[1][q].mean())/(p[0][ring].mean()/p[1][ring].mean())
        if f>=(.6 if near else .7) and red<1.05: K.append((k,a[k]*.04,X0+20*(c0+j.mean()),Y1-20*(r0+i.mean()),near)); 
    lk=np.isin(l,[k[0] for k in K]); say('shade gaps',len(K),round(sum(k[1] for k in K)),'ha, beside a mask',sum(k[4] for k in K)); pickle.dump(dict(g1=g1,shade=K),open(G+'holes.pkl','wb')); np.save(G+'shade.npy',np.packbits(lk,axis=1))
if __name__=='__main__' and sys.argv[1] in('masks','holes'): globals()[sys.argv[1]]()
EX=set(range(3,19))|set(range(20,26))|{27,29,30,31,32,33,39,51}|set(range(42,49))|set(range(55,63))     # mapped ground without wood: rock, water, fields, sports, roads, yards, grass and scrub
class Box:   # items by their box
    def __init__(s,I,k): b=np.stack([np.asarray(I[n],'f4')[k] for n in('x0','y0','x1','y1')],1); o=np.argsort(b[:,0],kind='stable'); w=(b[:,2]-b[:,0])[o]; s.k=k; s.b=b; s.n=o[w<=600]; s.f=o[w>600]; s.x=b[s.n,0]
    def __call__(s,q): a,c=np.searchsorted(s.x,(q[0]-600,q[2])); c=np.r_[s.n[a:c],s.f]; b=s.b[c]; return s.k[c[(b[:,2]>q[0])&(b[:,0]<q[2])&(b[:,3]>q[1])&(b[:,1]<q[3])]]
def tables():
    from PIL import Image,ImageDraw
    f=lambda n: np.load(S+n+'.npy',mmap_mode='r'); AI,AR,AV=f('ar_items'),f('ar_rings'),f('ar_verts'); BI,BR,BV=f('bld_items'),f('bld_rings'),f('bld_verts'); LI,LV=f('ln_items'),f('ln_verts'); c=np.asarray(LI['cls']); ab=Box(AI,np.nonzero(np.isin(AI['cls'],list(EX)))[0]); bb=Box(BI,np.nonzero(np.asarray(BI['h'])>0)[0]); lb=Box(LI,np.nonzero(((c>=1)&(c<=9)|(c>=22)&(c<=26))&((np.asarray(LI['flags'])&2)==0))[0])
    def ex(c0,r0,w,h):
        x,y=X0+4*c0,Y1-4*r0; q=(x,y-4*h,x+4*w,y); g=lambda p: [((u-x)/4,(y-v)/4) for u,v in p[:,:2].tolist()]; im=Image.new('1',(w,h)); d=ImageDraw.Draw(im)
        for i in ab(q):
            R=AR[int(AI['ring0'][i]):int(AI['ring0'][i])+int(AI['nring'][i])].astype(int); m=Image.new('1',(w,h)); e=ImageDraw.Draw(m)
            for n,(s,k) in enumerate(R):
                if k>2: e.polygon(g(np.asarray(AV[s:s+k],float)),fill=int(n==0),outline=int(n==0))
            im.paste(1,mask=m)
        d=ImageDraw.Draw(im)
        for i in lb(q): v=np.asarray(LV[LI['v0'][i]:LI['v0'][i]+LI['nv'][i]],float); d.line(g(v),fill=1,width=max(2,int(np.ceil((LI['width'][i]+4)/4))))
        for i in bb(q): s,k=(int(v) for v in BR[int(BI['ring0'][i])]); p=g(np.asarray(BV[s:s+k],float)); d.polygon(p,fill=1); d.line(p+p[:1],fill=1,width=2)
        return np.array(im)
    return ex
gs=lambda a,s: nd.gaussian_filter(np.asarray(a,'f4'),s,truncate=2.5)
NZ={}
def smooth_noise(at,sh,s):
    """smooth noise of size s, fixed to the ground (repeats after 8 km), so that neighbouring windows fit"""
    if s not in NZ: n=nd.gaussian_filter(np.random.default_rng(int(s*100)).standard_normal((2048,2048)).astype('f4'),s,mode='wrap'); NZ[s]=n/n.std()
    return NZ[s][np.ix_((at[1]+np.arange(sh[0]))%2048,(at[0]+np.arange(sh[1]))%2048)]
def under(P,c0,r0,w,h):
    """values of the canopy source without its mask, on our grid (upper quartile, as in s5_canopy.py)"""
    o=np.zeros((h,w),'u1'); x,y=X0+4*c0,Y1-4*r0; b=transform_bounds(CRS,'EPSG:3857',x,y-4*h,x+4*w,y,densify_pts=21)
    for q in sorted({q for q,_ in P}):
        s=SRC.setdefault(q,None) or rasterio.open(U%q); SRC[q]=s; t=s.transform; i0,i1=max(0,int((b[0]-t.c)/t.a)-4),min(s.width,int((b[2]-t.c)/t.a)+5); j0,j1=max(0,int((t.f-b[3])/-t.e)-4),min(s.height,int((t.f-b[1])/-t.e)+5)
        if i1<=i0 or j1<=j0: continue
        a=s.read(1,window=Window(i0,j0,i1-i0,j1-j0)); a[a>60]=0; e=np.zeros((h,w),'u1'); reproject(a,e,src_transform=t*Affine.translation(i0,j0),src_crs=s.crs,dst_transform=from_origin(x,y,4,4),dst_crs=CRS,resampling=Resampling.q3); o=np.maximum(o,e)
    return o
SRC={}
def one(P,shade,c0,r0,w,h,F,seed):
    """P: masks (quadkey, outline) in the window; shade: 20 m cells of kind 2. Returns new values (0 = leave) and kinds"""
    C=rd(F['can'],c0,r0,w,h); x,y=X0+4*c0,Y1-4*r0; tr=from_origin(x,y,4,4); K1=rasterize([(g,1) for _,g in P],out_shape=(h,w),transform=tr,dtype='u1')>0 if P else np.zeros((h,w),bool)
    yy,xx=np.mgrid[0:h,0:w].astype('i4'); pick=lambda d,ox,px: rd(d,int((x-ox)//px)-1,int((Y1-y)//px)-1,int(w*4/px)+4,int(h*4/px)+4)[((yy*4+2+(Y1-y))//px).astype(int)-int((Y1-y)//px)+1,((xx*4+2+x-ox)//px).astype(int)-int((x-ox)//px)+1]
    lc=pick(F['lc'],X0,10); wc=pick(F['wc'],-150000,10); wk=pick(F['wk'],-150000,10); lm=pick(F['lm'],X0,10); wood=(lc==2)&((wc==10)|(wc==0)); sh=shade[np.minimum((r0+yy)//5,shade.shape[0]-1),np.minimum((c0+xx)//5,shade.shape[1]*8-1)//8]>>(7-np.minimum((c0+xx)//5,shade.shape[1]*8-1)%8)&1 if shade is not None else np.zeros((h,w),bool)
    ok=wood&(lm==1)&(wk==0)&~F['ex'](c0,r0,w,h); K1=nd.binary_dilation(K1,iterations=2)&(C<3)|K1; K2=nd.binary_dilation(sh>0,iterations=9)&nd.binary_propagation(sh>0,mask=C<3)&~K1&(C<3); fill=(K1|K2)&ok&(C<3); tgt=K1|K2
    if fill.sum()<30: return None
    # height of the forest around
    kn=wood&~tgt&(C>=3); H4,W4=-(-h//5),-(-w//5); pad=lambda a: np.pad(np.asarray(a,'f4'),((0,H4*5-h),(0,W4*5-w))).reshape(H4,5,W4,5).mean((1,3)); kc,vc=pad(kn),pad(C*kn); H=np.zeros((H4,W4),'f4'); rem=np.ones((H4,W4),'f4')
    for s in(1.5,5,14,40): a=gs(kc,s); q=np.clip(a/.2,0,1); H+=rem*q*gs(vc,s)/(a+1e-6); rem*=1-q
    med=float(np.median(C[kn])) if kn.sum()>500 else 9.; H+=rem*med; H0=nd.zoom(H,5,order=1,mode='nearest',grid_mode=True)[:h,:w]
    rimc=nd.binary_dilation(fill,iterations=3)&~tgt&ok&(C<.65*H0); fill|=rimc; tgt=tgt|rimc                                  # low values right at the edge of a hole (12 m) belong to it
    # crown texture from forest nearby
    B=64; lowk=gs(kn,12); hp=np.where(kn|(wood&~tgt),C-gs(C*kn,12)/(lowk+1e-3),0); near=(C>=3)&wood&~tgt; I=np.pad(near.astype('i4').cumsum(0).cumsum(1),((1,0),(1,0))); D=[]
    if h>B and w>B: sm=(I[B:,B:]-I[:-B,B:]-I[B:,:-B]+I[:-B,:-B])/B**2; D=np.argwhere(sm[::8,::8]>=.93)*8; D=next((d for d in(D,*(np.argwhere(sm[::8,::8]>=z)*8 for z in(.8,.65))) if len(d)>=6),D)
    tex=np.zeros((h+2*B,w+2*B),'f4'); hw=np.sqrt(np.outer(*[np.sin(np.pi*(np.arange(B)+.5)/B)**2]*2))
    if len(D)>=3:
        for i in range(-(r0-B)%(B//2),h+B,B//2):                                       # places fixed to the ground as well
            for j in range(-(c0-B)%(B//2),w+B,B//2):
                if not fill[max(0,i-B):max(0,i),max(0,j-B):max(0,j)].any(): continue
                r=np.random.default_rng((r0+i,c0+j,seed)); p,q=D[r.integers(len(D))]; e=hp[p:p+B,q:q+B]; e=e[::-1] if r.random()<.5 else e; e=e[:,::-1] if r.random()<.5 else e; sc=float(np.clip(H0[min(h-1,max(0,i-B//2)),min(w-1,max(0,j-B//2))]/max(3.,C[p:p+B,q:q+B].mean()),.6,1.4)); u=tex[i:i+B,j:j+B]; u+=(hw*e*sc)[:u.shape[0],:u.shape[1]]
        tex=tex[B:B+h,B:B+w]
    else: tex=H0*.16*smooth_noise((c0,r0),(h,w),2)
    top=float(np.percentile(C[kn],99.5)) if kn.sum()>500 else 18.; syn=np.clip(H0*(1+.10*smooth_noise((c0,r0),(h,w),26))+tex,0,top)
    wt=np.zeros((h,w),'f4')
    if P:
        rough=lambda a,k: nd.uniform_filter(np.where(k,abs(a-nd.uniform_filter(a,3)),0).astype('f4'),21)/(nd.uniform_filter(k.astype('f4'),21)+1e-3); q=nd.uniform_filter(kn.astype('f4'),21)>.8; rq=float(np.median(rough(C.astype('f4'),kn)[q])) if q.sum()>500 else .35      # smooth, flat heights are cloud tops, not crowns
        v=under(P,c0,r0,w,h).astype('f4'); m=K1&wood; n=nd.uniform_filter(m.astype('f4'),21)+1e-4; g=(v>=3)&m; sg=nd.uniform_filter(g.astype('f4'),21); hm=nd.uniform_filter(np.where(g,v,0),21)/(sg+1e-4); good=m&(sg/n>=.5)&(hm>.5*H0)&(hm<1.9*H0)&(rough(v,m)>.6*rq); good=nd.binary_opening(good,iterations=4); wt=np.clip(gs(good,3)*2-.5,0,1)*K1; new=wt*v+(1-wt)*syn
    else: new=syn
    # borders towards ground without trees: uneven, and lower at the rim. Towards roads, houses, water and mapped rock the border stays where it is
    share=nd.uniform_filter(((C>=3)|fill).astype('f4'),9); T0=~fill&(C<3)&(share<.6); hard=nd.binary_opening(T0&wood&ok,iterations=4); rag=np.zeros((h,w),bool); rim=np.ones((h,w),'f4')
    for z,am in((T0&~wood,6.),(hard,15.)):
        if z.any(): d=nd.distance_transform_edt(~z); t=am*np.clip(.5+.42*smooth_noise((c0,r0),(h,w),7 if am>10 else 4),0,1)+1.2*np.clip(smooth_noise((c0,r0),(h,w),1.5),-1,1); rag|=d<t; rim=np.minimum(rim,.5+.5*np.clip((d-t)/6,0,1))
    rag&=~nd.binary_closing(np.pad((C>=3)|(fill&~rag),8,mode='edge'),np.hypot(*np.mgrid[-4:5,-4:5])<=4.3)[8:-8,8:-8]                            # no thin treeless strips between new and existing trees
    new=np.where(fill&~rag,new*rim,0); new=np.clip(np.round(new),0,60).astype('u1'); new[new<=C]=0; return new,np.where(new>0,np.where(wt>=.5,1,2),0).astype('u1'),tgt
def fill():
    P=pickle.load(open(G+'masks.pkl','rb')); J=pickle.load(open(G+'holes.pkl','rb')); sh=np.load(G+'shade.npy'); F=dict(can=op(S+'canopy_4.tif'),lc=op(S+'landcover_10.tif'),wc=op(A+'data/raw/terrain/wc2021_10.tif'),wk=op(A+'data/raw/terrain/waterkind_10.tif'),lm=op(S+'land_mask_10.tif'),ex=tables()); full=shapely.box(X0,Y1-4*F['can'].height,X0+4*F['can'].width,Y1)
    g1=[(P[i][0],P[i][1].intersection(full)) for i in J['g1']]; U_=np.unpackbits(sh,axis=1); l,n=nd.label(U_); s2=[shapely.box(X0+20*s[1].start,Y1-20*s[0].stop,X0+20*s[1].stop,Y1-20*s[0].start) for s in nd.find_objects(l)]; del U_,l
    allg=[g for _,g in g1]+s2; T=STRtree([g.buffer(60) for g in allg]); par=list(range(len(allg)))
    def root(a):
        while par[a]!=a: a=par[a]
        return a
    for a,b in zip(*T.query([g.buffer(60) for g in allg],predicate='intersects')): par[root(a)]=root(b)
    cl={}; [cl.setdefault(root(a),[]).append(a) for a in range(len(allg))]; say('masks',len(g1),'shade gaps',len(s2),'places',len(cl)); O=[]
    only=[tuple(map(float,q.split(','))) for q in sys.argv[2:]]
    for z,(k,m) in enumerate(cl.items()):
        b=shapely.total_bounds([allg[a] for a in m]); 
        if only and not any(b[0]-50<q[0]<b[2]+50 and b[1]-50<q[1]<b[3]+50 for q in only): continue
        c0,r0,c1,r1=(int(v) for v in(max(0,(b[0]-X0-60)//4),max(0,(Y1-b[3]-60)//4),min(F['can'].width,(b[2]-X0+60)//4+1),min(F['can'].height,(Y1-b[1]+60)//4+1))); big=(c1-c0+300)*(r1-r0+300)>3e6; stp=1000 if big else 10**6
        for rr in range(r0,r1,stp):
            for cc in range(c0,c1,stp):
                re,ce=min(r1,rr+stp),min(c1,cc+stp); bx=shapely.box(X0+4*cc,Y1-4*re,X0+4*ce,Y1-4*rr); n=[a for a in m if allg[a].intersects(bx)]
                if not n: continue
                mg=250 if big else 150; w0,h0,w1,h1=max(0,cc-mg),max(0,rr-mg),min(F['can'].width,ce+mg),min(F['can'].height,re+mg); wb=shapely.box(X0+4*w0,Y1-4*h1,X0+4*w1,Y1-4*h0); n=[a for a in m if allg[a].intersects(wb)]
                q=one([g1[a] for a in n if a<len(g1)],sh if any(a>=len(g1) for a in n) else None,w0,h0,w1-w0,h1-h0,F,z)
                if q is None: continue
                c=np.s_[rr-h0:re-h0,cc-w0:ce-w0]; new,kd,tg=(v[c] for v in q); i,j=np.nonzero(tg)
                if not (new>0).any(): continue
                k_=np.s_[i.min():i.max()+1,j.min():j.max()+1]; O.append((cc+int(j.min()),rr+int(i.min()),new[k_].copy(),kd[k_].copy(),np.packbits(tg[k_],axis=1))); say(z,'cells',(new>0).sum(),'source',(kd==1).sum(),'size',w1-w0,h1-h0) if z%40==0 or only or big else None
    pickle.dump(O,open(G+('test.pkl' if only else 'cells.pkl'),'wb')); a=[(o[3]==1).sum()*16e-4 for o in O]; b=[(o[3]==2).sum()*16e-4 for o in O]; say('places',len(O),'filled ha',round(sum(a)+sum(b)),'from the source',round(sum(a)),'estimated',round(sum(b)))
def write(f,src=S+'canopy_4.tif',cells=G+'cells.pkl'):
    """copy of src with the new heights; works for both canopy files, which share the grid"""
    import shutil; shutil.copyfile(src,f); d=rasterio.open(f,'r+'); ox,oy=round((d.transform.c-X0)/4),round((Y1-d.transform.f)/4); t=0
    for c0,r0,new,kd,_ in pickle.load(open(cells,'rb')):
        x,y=c0-ox,r0-oy; a,b=max(0,x),max(0,y); c,e=min(d.width,x+new.shape[1]),min(d.height,y+new.shape[0])
        if c<=a or e<=b: continue
        w=Window(a,b,c-a,e-b); v=d.read(1,window=w); q=new[b-y:e-y,a-x:c-x]; v=np.where(q>0,q,v); t+=(q>0).sum(); d.write(v,1,window=w)
    d.update_tags(canopy_gaps='src/ground/canopy_gaps.py: holes in forest filled, q 2, see docs/ground.md'); d.close(); say(f,'cells',t)
if __name__=='__main__' and sys.argv[1]=='fill': fill()
if __name__=='__main__' and sys.argv[1]=='write': write(*sys.argv[2:])
def borders(C,x,y,near,mn=60.,tol=5.):
    """straight pieces of the border between trees and no trees near the given cells: (length, x0, y0, x1, y1)"""
    t=nd.uniform_filter((C>=3).astype('f4'),3)>=.5; o=[]
    for g,_ in shapes(t.astype('u1'),mask=t,transform=from_origin(x,y,4,4)):
        if len(g['coordinates'][0])<12: continue
        for q in g['coordinates']:
            p=np.array(shapely.simplify(shapely.LineString(q),tol).coords); a,b=p[:-1],p[1:]; L=np.hypot(*(b-a).T); 
            for i in np.nonzero(L>=mn)[0]:
                m=np.linspace(a[i],b[i],max(3,int(L[i]//8))); c=((m[:,0]-x)//4).astype(int).clip(0,C.shape[1]-1); r=((y-m[:,1])//4).astype(int).clip(0,C.shape[0]-1)
                if near[r,c].mean()>.6 and (m[:,0]>x+30).all() and (m[:,0]<x+4*C.shape[1]-30).all() and (m[:,1]<y-30).all() and (m[:,1]>y-4*C.shape[0]+30).all(): o.append((float(L[i]),*map(float,(*a[i],*b[i]))))
    return o
def check(f=S+'canopy_4.new.tif',old=S+'canopy_4.tif'):
    a,b=op(old),op(f); assert a.shape==b.shape and a.transform==b.transform and a.dtypes==b.dtypes; O=pickle.load(open(G+'cells.pkl','rb')); T=np.zeros((a.height//4+1,a.width//4+1),bool); say('size, grid and type equal')
    n=out=low=0; W=a.width
    from collections import defaultdict; by=defaultdict(list)
    for o in O:
        for k in range(o[1]//512,(o[1]+o[2].shape[0]-1)//512+1): by[k].append(o)
    for k in range(-(-a.height//512)):
        h=min(512,a.height-k*512); w=Window(0,k*512,W,h); p,q=a.read(1,window=w),b.read(1,window=w); d=p!=q; n+=int(d.sum()); low+=int((q<p).sum())
        for c0,r0,new,kd,tg in by[k]:
            t=np.unpackbits(tg,axis=1)[:,:new.shape[1]]>0; i0,i1=max(0,r0-k*512),min(h,r0-k*512+new.shape[0]); t=t[i0+k*512-r0:i1+k*512-r0]&(new[i0+k*512-r0:i1+k*512-r0]>0); d[i0:i1,c0:c0+new.shape[1]]&=~t
        out+=int(d.sum())
    say('changed cells',n,round(n*16e-4),'ha; changed outside the holes',out,'; lowered',low); ex=tables(); R=[]; R0=[]
    for c0,r0,new,kd,tg in O:
        m=12; h,w=new.shape[0]+2*m,new.shape[1]+2*m; t=np.zeros((h,w),bool); t[m:-m,m:-m]=np.unpackbits(tg,axis=1)[:,:new.shape[1]]>0; t=nd.binary_dilation(t,iterations=4); x,y=X0+4*(c0-m),Y1-4*(r0-m); e=nd.binary_dilation(ex(c0-m,r0-m,w,h),iterations=3)
        for d,Z in((a,R0),(b,R)):
            for s in borders(rd(d,c0-m,r0-m,w,h),x,y,t):
                u=np.linspace(s[1:3],s[3:5],20); i=((y-u[:,1])//4).astype(int).clip(0,h-1); j=((u[:,0]-x)//4).astype(int).clip(0,w-1); Z.append((*s,float(e[i,j].mean())))
    for n_,Z in(('before',R0),('after',R)):
        Z.sort(key=lambda s:-s[0]); q=[s for s in Z if s[5]<.5]; print(n_,'straight borders >=60 m',len(Z),'not along mapped ground, roads or houses',len(q),'>=100 m',sum(s[0]>=100 for s in q),'>=150 m',sum(s[0]>=150 for s in q)); [print('  ',round(s[0]),'m',[round(float(v),4) for v in xy2ll((s[1]+s[3])/2,(s[2]+s[4])/2)],[round(v) for v in s[1:5]]) for s in q[:15]]
    pickle.dump((R0,R),open(G+'borders.pkl','wb'))
if __name__=='__main__' and sys.argv[1]=='check': check(*sys.argv[2:])
def tiles(f=G+'tiles.json',M=45.,cells=G+'cells.pkl'):
    """tiles whose picture can change: cells with new heights of 3 m and more (below that no tree is drawn), at ground and crown height, 45 m wider for crowns, shadows and lamp light"""
    import json; from proj import Camera; K=json.load(open(A+'src/carto/products/tiles.json'))['grids']; J=Camera(12,55,5.,1.0,-157286.4,104857.6); D=op(S+'dem_30.tif'); Z=D.read(1); T={g:{} for g in K}; ok={g:{(c,a) for a,b,e in K[g]['runs'] for c in range(b,e+1)} for g in K}
    for c0,r0,new,kd,tg in pickle.load(open(cells,'rb')):
        i,j=np.nonzero(new>=3)
        if not len(i): continue
        x,y=X0+4*(c0+j+.5),Y1-4*(r0+i+.5); z=np.nan_to_num(Z[((D.transform.f-y)//30).astype(int).clip(0,D.height-1),((x-D.transform.c)//30).astype(int).clip(0,D.width-1)].astype(float)); u,v=J.uv(x,y,z); u2,v2=J.uv(x,y,z+new[i,j])
        for g in K:
            s=2048*K[g]['m_per_px']; e=set()
            for a,b in((u,v),(u2,v2)):
                for du in(-M,M):
                    for dv in(-M,M): e|=set(np.unique(np.floor((a+du-J.u0)/s).astype(np.int64)*100000+np.floor((J.v0-b-dv)/s).astype(np.int64)+50000).tolist())
            for k in e:
                t=(k//100000,k%100000-50000)
                if t in ok[g]: T[g][t]=T[g].get(t,0)+1
    json.dump({g:sorted(map(list,T[g])) for g in K},open(f,'w')); say({g:len(T[g]) for g in K})
if __name__=='__main__' and sys.argv[1]=='tiles': tiles(*sys.argv[2:])
def kinds(f=S+'canopy_fill_4.tif'):
    """where the canopy was filled: 0 not touched, 1 source under its mask, 2 estimated; both q 2"""
    d=op(S+'canopy_4.tif'); p=d.profile; p.update(sparse_ok=True,nodata=None)
    with rasterio.open(f+'.tmp','w',**p) as o: o.update_tags(values='0 as in the source, 1 source value under its mask, 2 estimated from the forest around; 1 and 2 are q 2')
    o=rasterio.open(f+'.tmp','r+')
    for c0,r0,new,kd,_ in pickle.load(open(G+'cells.pkl','rb')): w=Window(c0,r0,kd.shape[1],kd.shape[0]); o.write(np.maximum(o.read(1,window=w),kd),1,window=w)
    o.close(); os.replace(f+'.tmp',f); say(f,os.path.getsize(f))
def merge(other=A+'data/raw/terrain/joints/tiles.json',f=A+'data/derived/tiles_rivers_forest.json'):
    """one list for the renderer: river correction (terrain) and forest. todo = tiles that exist already and must be drawn again"""
    import json,re; a,b=json.load(open(other)),json.load(open(G+'tiles.json')); K=json.load(open(A+'src/carto/products/tiles.json'))['grids']; ok={g:{(c,r) for r,x,e in K[g]['runs'] for c in range(x,e+1)} for g in K}; O={}
    for g in K:
        q,w=({tuple(t) for t in z.get(g,[])} for z in(a,b)); t=(q|w)&ok[g]; have=lambda p: {tuple(map(int,m.groups())) for n in os.listdir(A+'out/tiles/'+p) if (m:=re.match(r'base_(\d+)_(\d+)\.jpg$',n))}; e=t
        if g=='wall': e={x for x in t&have('wall/base') if 51<=x[0]<=69}
        if g in('wall_far','overview'): e=t&have(g+'/base')
        O[g]=dict(rivers=len(q&ok[g]),forest=len(w&ok[g]),all=sorted(map(list,t)),todo=sorted(map(list,e))); print(g,{k:(v if isinstance(v,int) else len(v)) for k,v in O[g].items()})
    json.dump(O,open(f+'.tmp','w')); os.replace(f+'.tmp',f)
if __name__=='__main__' and sys.argv[1] in('kinds','merge'): globals()[sys.argv[1]](*sys.argv[2:])
def extra(f=G+'edges.pkl',o=G+'cells2.pkl'):
    """holes picked by eye along straight forest edges (edges.pkl: number -> column, row, 20 m cells); same filling, always estimated"""
    E=pickle.load(open(f,'rb')); F=dict(can=op(S+'canopy_4.tif'),lc=op(S+'landcover_10.tif'),wc=op(A+'data/raw/terrain/wc2021_10.tif'),wk=op(A+'data/raw/terrain/waterkind_10.tif'),lm=op(S+'land_mask_10.tif'),ex=tables()); O=[]
    for k,(c,r,K) in E.items():
        sh=np.zeros((F['can'].height//5,F['can'].width//5),bool); sh[r:r+K.shape[0],c:c+K.shape[1]]=K; i,j=np.nonzero(K); c0,r0,c1,r1=(int(v) for v in((c+j.min())*5-150,(r+i.min())*5-150,(c+j.max()+1)*5+150,(r+i.max()+1)*5+150)); new,kd,tg=one([],np.packbits(sh,axis=1),c0,r0,c1-c0,r1-r0,F,k); i,j=np.nonzero(tg); q=np.s_[i.min():i.max()+1,j.min():j.max()+1]
        O.append((c0+int(j.min()),r0+int(i.min()),new[q].copy(),kd[q].copy(),np.packbits(tg[q],axis=1))); say(k,'ha',round(float((new>0).sum()*16e-4),1))
    pickle.dump(O,open(o,'wb'))
if __name__=='__main__' and sys.argv[1]=='extra': extra(*sys.argv[2:]); tiles(G+'tiles2.json',45.,G+'cells2.pkl')
if __name__=='__main__': import resource; say('memory MB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024)
