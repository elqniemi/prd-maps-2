"""camera + atlas data -> scene directory for the lumen path tracer. usage: build_scene.py views.json name out_dir [--w 1600] [--ld 1]. See docs/lumen.md"""
import glob,sys,os,json,time,numpy as np,numba as nb,rasterio,shapely,pyarrow.parquet as pq
from rasterio.windows import from_bounds,Window
from rasterio.enums import Resampling
from rasterio.features import rasterize
from rasterio.transform import from_origin
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,'/home/user/prd-atlas/src/common'); sys.path.insert(1,'/home/user/prd-atlas/data/raw/lumen/py'); sys.path.insert(2,os.path.dirname(os.path.abspath(__file__)))
from proj import ll2xy,EXTENT,A; import mapbox_earcut as earcut; import meshes; from meshes import PM,hx
D=A+'/data/derived/'; X0,Y0,X1,Y1=EXTENT; t0=time.time()
def stamp():
    import hashlib,glob; h=hashlib.sha1(json.dumps([dict(json.load(open(sys.argv[1])).get('default',{}),**json.load(open(sys.argv[1]))[sys.argv[2]]),sys.argv[sys.argv.index('--w')+1] if '--w' in sys.argv else 0],sort_keys=True).encode())
    for f in [os.path.abspath(__file__),A+'/src/lumen/courts.py',A+'/src/lumen/tiledeck.py',A+'/src/lumen/bridge_light.py',A+'/src/lumen/model_light.py',A+'/src/lumen/walldir.py',A+'/src/lumen/brackets.py',A+'/src/lumen/joints.py',A+'/src/lumen/factory_walls.py',A+'/src/lumen/halves.py',A+'/src/lumen/landmark_walls.py',A+'/src/lumen/noshop.py',D+'signs_inside.npy',D+'noshop.parquet',A+'/src/lumen/boats.py',A+'/src/lumen/portitems.py',A+'/src/lumen/fronts.py',A+'/src/lumen/fronts.json',A+'/src/lumen/fronts_rule.json',A+'/src/lumen/works.py',A+'/src/lumen/slivers.py',A+'/src/lumen/seamarks.py',A+'/src/lumen/vessels.py',A+'/src/lumen/relief.py',A+'/src/views/extras.py',A+'/src/lumen/deckfit.py',*sorted(glob.glob(D+'views_models/*.npz')),A+'/src/views/rail_mesh.py',A+'/src/views/people.py',A+'/src/views/vehicles.py',A+'/src/views/bridge_spans.py',D+'bridge_nopier.json',D+'water_poly.parquet',*[os.path.join(os.path.dirname(os.path.abspath(__file__)),q) for q in('meshes.py','street.py','hks.py','curtain.py')],*sorted(glob.glob(A+'/data/models/index_??.json')),*[D+n for n in('dem_30.tif','dem_hk5.tif','landcover_10.tif','canopy_4.tif','ln_items.npy','ar_items.npy','pt_items.npy','hks_ar_items.npy','hks_ln_items.npy','rail_phys.npy')]]:
        if os.path.exists(f): q=os.stat(f); h.update(f'{f}{int(q.st_mtime)}{q.st_size}'.encode())
    v_=json.load(open(sys.argv[1])); v_=dict(v_.get('default',{}),**v_[sys.argv[2]]); x_,y_=map(float,ll2xy(v_['lon'],v_['lat'])); R_=float(v_.get('range',12000))+500   # the large tables count only with their rows inside the range of the view
    for n,a,b in(('bld_items.npy','x0','y0'),('signs.npy','x','y'),('lights.npy','x','y')):
        if not os.path.exists(D+n): continue
        t_=np.load(D+n,mmap_mode='r')
        for i in range(0,len(t_),1000000): q=np.asarray(t_[i:i+1000000]); h.update(q[(np.abs(q[a]-x_)<R_)&(np.abs(q[b]-y_)<R_)].tobytes())
    return h.hexdigest()[:16]
STAMP=stamp()
if '--if-stale' in sys.argv and os.path.exists(sys.argv[3]+'/scene.json') and json.load(open(sys.argv[3]+'/scene.json')).get('stamp')==STAMP: print('scene is up to date'); sys.exit(0)
Image.MAX_IMAGE_PIXELS=None
def log(*a): print(f'{time.time()-t0:6.1f}s',*a,flush=True)
views=json.load(open(sys.argv[1])); V=dict(views.get('default',{}),**views[sys.argv[2]]); OUT=sys.argv[3]; os.makedirs(OUT,exist_ok=True); arg=lambda k,d: type(d)(sys.argv[sys.argv.index(k)+1]) if k in sys.argv else d
for f in os.listdir(OUT):
    if f.endswith('.bin') or f=='scene.json': os.remove(os.path.join(OUT,f))
# ---------------------------------------------------------------- rasters
CD=A+'/data/tmp_lumen/cache/'; CR=60.; CN=(int((X1-X0)/CR),int((Y1-Y0)/CR))
def coarse(name):
    """60 m copy of a whole layer (heights of both terrain models merged), made once and renewed when the source changes"""
    src=[D+'dem_30.tif',D+'dem_hk5.tif'] if name=='dem' else [D+name]; f=f"{CD}{name}_{'_'.join(str(int(os.path.getmtime(q))) for q in src)}.npy"
    if not os.path.exists(f):
        os.makedirs(CD,exist_ok=True)
        for o in glob.glob(f'{CD}{name}_*.npy'): os.remove(o)
        if name=='dem':
            a=np.zeros((CN[1],CN[0]),'f4')
            for j in range(0,CN[1],500):
                for i in range(0,CN[0],500): h_,w_=min(500,CN[1]-j),min(500,CN[0]-i); a[j:j+h_,i:i+w_]=dem(X0+i*CR,Y1-j*CR,CR,w_,h_,fine=True)
        else:
            rs={'landcover_10.tif':Resampling.nearest}.get(name,Resampling.average)
            with rasterio.open(D+name) as d: nb_=3 if name.startswith('albedo') else 1; a=np.stack([d.read(b+1,out_shape=(CN[1],CN[0]),window=from_bounds(X0,Y0,X1,Y1,d.transform),boundless=d.bounds!=(X0,Y0,X1,Y1),fill_value=0,resampling=rs) for b in range(nb_)]); a=a if nb_>1 else a[0]
        t=f'{f}.{os.getpid()}.npy'; np.save(t,a); os.replace(t,f)
    return np.load(f,mmap_mode='r')
def cgrid(name,x0,y1,res,w,h,band,near):
    """window of the 60 m copy at a coarser resolution"""
    a=coarse(name); a=a if a.ndim==3 else a[None]; x=x0+(np.arange(w)+.5)*res; y=y1-(np.arange(h)+.5)*res; o=[]; u,v=(x-X0)/CR-.5,(Y1-y)/CR-.5; ok=((x>X0)&(x<X1))[None]&((y>Y0)&(y<Y1))[:,None]
    for b in ([band] if np.isscalar(band) else band):
        q=a[b-1]
        if near: r=np.asarray(q[np.ix_(np.round(v).astype(int).clip(0,CN[1]-1),np.round(u).astype(int).clip(0,CN[0]-1))])
        else:
            i,j=np.floor(u).astype(int).clip(0,CN[0]-2),np.floor(v).astype(int).clip(0,CN[1]-2); fu,fv=(u-i).clip(0,1).astype('f4'),(v-j).clip(0,1).astype('f4')[:,None]; r0,r1=np.asarray(q[np.ix_(j,np.r_[i])]).astype('f4'),np.asarray(q[np.ix_(j+1,i)]).astype('f4'); r0=r0*(1-fu)+np.asarray(q[np.ix_(j,i+1)])*fu; r1=r1*(1-fu)+np.asarray(q[np.ix_(j+1,i+1)])*fu; r=r0*(1-fv)+r1*fv; r=np.round(r) if q.dtype.kind!='f' else r
        o.append(np.where(ok,r,0).astype(q.dtype))
    return o[0] if np.isscalar(band) else np.stack(o)
def grid(name,x0,y1,res,w,h,band=1,rs=Resampling.bilinear,fill=np.nan):
    if res>=CR and name in('albedo_10.tif','landcover_10.tif','land_mask_10.tif','canopy_4.tif'): return cgrid(name,x0,y1,res,w,h,band,rs==Resampling.nearest)
    return fgrid(name,x0,y1,res,w,h,band,rs,fill)
def fgrid(name,x0,y1,res,w,h,band=1,rs=Resampling.bilinear,fill=np.nan):
    """window of a raster resampled to a given grid"""
    with rasterio.open(D+name) as d:
        W=from_bounds(x0,y1-h*res,x0+w*res,y1,d.transform); a=d.read(band,window=W,out_shape=((h,w) if np.isscalar(band) else (len(band),h,w)),boundless=True,fill_value=0,resampling=rs if res>=d.res[0]*.99 or rs==Resampling.bilinear else Resampling.nearest); return a
def dem(x0,y1,res,w,h,fine=False):
    if res>=CR and not fine: return cgrid('dem',x0,y1,res,w,h,1,False)
    a=grid('dem_30.tif',x0,y1,res,w,h).astype('f4')
    if x0+w*res>12750 and x0<76680 and y1>-84390 and y1-h*res<-36150:
        b=grid('dem_hk5.tif',x0,y1,res,w,h).astype('f4'); ok=np.isfinite(b)&(b!=0)&(b>-50); a=np.where(ok,b,a)
    return np.nan_to_num(a,nan=-3.)
cx,cy=ll2xy(V['lon'],V['lat']); lx,ly=ll2xy(*V['look'][:2]); O=np.array([round(float(cx)),round(float(cy))],float); W_=arg('--w',int(V.get('w',1600))); asp=V.get('aspect',2.0); H_=int(round(W_/asp/2)*2)
g0=float(dem(cx-15,cy+15,30,1,1)[0,0]); cz=V['z'] if 'z' in V else max(g0,1.)+V['h']; tz=V['look'][2]; hd=np.arctan2(lx-cx,ly-cy); dist=float(np.hypot(lx-cx,ly-cy)); el=0. if V.get('level') else np.arctan2(tz-cz,dist)
f=np.array([np.sin(hd)*np.cos(el),np.cos(hd)*np.cos(el),np.sin(el)]); r=np.array([np.cos(hd),-np.sin(hd),0.]); u=np.cross(r,f); fov=np.radians(V['hfov']); T=np.tan(fov/2); cyy=V.get('cy',.5); R=V.get('range',14000.); NR=V.get('near',350.)
CAMJ=dict(r=[float(q) for q in r],u=[float(q) for q in u],f=[float(q) for q in f],t=float(T)); hv=np.array([np.sin(hd),np.cos(hd)]); rv=np.array([np.cos(hd),-np.sin(hd)]); C=np.array([cx,cy],float)-O
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import curtain,slivers; NSL=[0]
HOTELS=dict(mo_londoner=3.7,mo_galaxy=6.,mo_city_of_dreams=3.6,mo_studio_city=3.5,mo_wynn_palace=5.,mo_mgm_cotai=3.6,mo_wynn_macau=4.5,mo_sands=3.6,mo_altira=3.6,mo_mgm_macau=3.)      # models with glass hotel towers: spacing of the fins (m)
from scipy.spatial import cKDTree
def infr(x,y,mar=30.,rad=0.,extra=.10,mx=None):
    """inside the horizontal view wedge (plus margin) or near the camera"""
    dx,dy=x-C[0],y-C[1]; z=dx*hv[0]+dy*hv[1]; s=np.abs(dx*rv[0]+dy*rv[1]); k=T*(1+extra); return ((z>-mar)&(s<z*k+(mar+rad)*np.sqrt(1+k*k))&(z<(mx or R)+rad))|(dx*dx+dy*dy<(NR+rad)**2)
pix=2*T/W_; log(V.get('title',sys.argv[2]),'camera',(float(cx),float(cy),float(cz)),'heading',np.degrees(hd)%360,'px',W_,H_)
WALLTONE=[(114.17421,22.29345,95.,(.46,.43,.39))]   # Regent Hong Kong: pale stone
pm=PM(); FT=open(OUT+'/tri.bin','wb'); FI_=open(OUT+'/tinfo.bin','wb'); NTRI=0; 
def add(t,kind,ids):
    if len(t)==0: return
    t=np.asarray(t,'f4').reshape(-1,3,3); i_=(np.broadcast_to(np.asarray(ids),(len(t),)).astype('u4')&0x0fffffff)|np.uint32(kind<<28); k_=np.isfinite(t).all((1,2)); global NTRI
    if not k_.all(): log('dropped',int((~k_).sum()),'invalid triangles of kind',kind); t,i_=t[k_],i_[k_]
    t.tofile(FT); i_.tofile(FI_); NTRI+=len(t)
region=int(grid('region_30.tif',cx-15,cy+15,30,1,1,rs=Resampling.nearest)[0,0]) or int(grid('region_30.tif',lx-15,ly+15,30,1,1,rs=Resampling.nearest)[0,0]); left=region in(1,2)
RG_=np.asarray(grid('region_30.tif',cx-9000,cy+9000,60,300,300,rs=Resampling.nearest)); rgat=lambda x,y: RG_[np.clip((9000-(np.asarray(y)+O[1]-cy))/60,0,299).astype(int),np.clip((np.asarray(x)+O[0]-cx+9000)/60,0,299).astype(int)]      # 0 mainland, 1 Hong Kong, 2 Macau
rgv=int(rgat(lx-O[0],ly-O[1])) if np.hypot(lx-cx,ly-cy)<8900 else region; vleft=rgv in(1,2)      # vehicles of the place that the camera looks at; every road drives on the side of its own place
# ---------------------------------------------------------------- ground paint
LCOL={0:0x9fb0a0,1:0x5f8f9a,2:0x3f5a34,3:0x93a86c,4:0xb3b97e,5:0x86aaa6,6:0xb4aea6,7:0xc9b596,8:0x7f9c70,9:0xb8a98c}; LK={1:1,2:6,3:3,4:3,5:1,6:9,8:3}
AC={1:(0x86a266,3),2:(0x7ea860,3),3:(0x7cae58,3),4:(0xe0d2a8,0),5:(0x6a9a55,3),6:(0x4f7f86,0),7:(0xa8503e,0),8:(0x5cb4d0,1),9:(0x8b8b8c,2),10:(0xb9aea2,5),11:(0xa9a298,5),12:(0xdccda2,0),13:(0xa89c8c,0),14:(0x56585c,2),15:(0x6c6e72,2),16:(0x9a9b9c,2),17:(0x8a8c8e,5),18:(0xb39a78,0),19:(0x9aa582,3),20:(0x8f8a86,2),21:(0x2e3c5c,0),22:(0x7f9f9c,1),23:(0x5f8f9a,1),24:(0x5f8f9a,1),25:(0x5f8f9a,1),26:(0x7d9668,3),28:(0x43603a,6),29:(0x829a62,3),30:(0x8fae66,3),31:(0xadb374,3),32:(0x86a060,3),33:(0xc9d0cc,0),39:(0x9b958a,0),41:(0x8f8a86,0),44:(0x8b8b8c,2),46:(0x6f8f90,1),48:(0xb98a64,5),51:(0xb0a9a2,5),55:(0x6f6f72,2),56:(0x6fb4cc,1),57:(0x7fa05c,3),58:(0x8aa066,3),53:(0xb8a690,5),59:(0xb0a294,5),60:(0x8f9460,0),61:(0xaaa59b,9),62:(0x8b915c,0)}
BASE={13,27,34,35,36,37,38,40,42,43,45,47,49,50,52,54}     # classes that keep the colour of the land-cover map (or have a body of their own)
LSTY={1:(0x626367,2,9),2:(0x646569,2,8),3:(0x67686b,2,7),4:(0x6b6c6e,2,6),5:(0x707072,2,5),6:(0x767676,2,4),7:(0x828180,2,3),8:(0xb1a698,5,3),9:(0xa08e6c,0,1),10:(0xaaa297,5,2),11:(0x9c8560,0,1),12:(0xa8a097,5,2),13:(0x7f6a62,2,2),14:(0x626367,2,8),15:(0x646569,2,7),16:(0x68696b,2,6),17:(0x6e5850,2,5),18:(0xa89a86,0,3),20:(0x6c6e72,2,5),21:(0x56585c,2,6),22:(0x8a8178,0,4),23:(0x8a8178,0,3),24:(0x9a948c,0,4),25:(0x9a948c,0,4),30:(0x5f8f9a,1,0),31:(0x5f8f9a,1,0),32:(0x6f979c,1,0),33:(0x6f979c,1,0)}
AI=np.load(D+'ar_items.npy',mmap_mode='r');AR=np.load(D+'ar_rings.npy',mmap_mode='r');AV=np.load(D+'ar_verts.npy',mmap_mode='r');LI=np.load(D+'ln_items.npy',mmap_mode='r');LV=np.load(D+'ln_verts.npy',mmap_mode='r')
aib=[np.asarray(AI[k]) for k in('x0','y0','x1','y1')]; lib=[np.asarray(LI[k]) for k in('x0','y0','x1','y1')]; aic=np.asarray(AI['cls']); aip=np.asarray(AI['pr']); lic=np.asarray(LI['cls']); lif=np.array(LI['flags']); lif[lif&128>0]&=254; liw=np.asarray(LI['width'])
def qbox(b,x0,y0,x1,y1): return np.nonzero((b[0]<x1)&(b[2]>x0)&(b[1]<y1)&(b[3]>y0))[0]
import courts; AT_=np.load(D+'ar_attr.npy',mmap_mode='r')
def courtlist(x0,y0,x1,y1): return [(aring(i),int(aic[i]),int(AT_['sport'][i]),int(AI['seed'][i])) for i in qbox(aib,x0,y0,x1,y1) if aic[i] in(5,6) and AI['layer'][i]>=0 and 60<AI['area'][i]<12000]
def aring(i):
    s,c=AR[AI['ring0'][i]]; hol=[AV[a:a+b] for a,b in AR[AI['ring0'][i]+1:AI['ring0'][i]+AI['nring'][i]]] if AI['nring'][i]<200 else []; return shapely.Polygon(AV[s:s+c],hol)
for k_ in range(40):   # the two files are written one after the other: wait until they belong together
    PTI=np.load(D+'pt_items.npy'); PTA=np.load(D+'pt_attr.npy')
    if len(PTI)==len(PTA): break
    time.sleep(5)
LH=np.load(D+'ln_hks.npy'); HKS=None; PL=[]
if region==1: import hks as HKS; HPI,HPA=np.load(D+'hks_pt_items.npy'),np.load(D+'hks_pt_attr.npy')
WP=pq.read_table(D+'water_poly.parquet'); wpb=[WP[k].to_numpy() for k in('x0','y0','x1','y1')]; wpk=WP['kind'].to_numpy(); wpg=WP['geometry']
TIDAL={}
def tidal(j):
    """river or basin on the level of the sea: it meets a water polygon of the sea or of a big river, and the 10 m raster shows water in most of it"""
    if j in TIDAL: return TIDAL[j]
    TIDAL[j]=False; b=[float(q[j]) for q in wpb]; k=np.nonzero((wpb[0]<b[2]+2)&(wpb[2]>b[0]-2)&(wpb[1]<b[3]+2)&(wpb[3]>b[1]-2)&np.isin(wpk,(1,2)))[0]
    if len(k) and (b[2]-b[0])*(b[3]-b[1])>2500:
        g=shapely.make_valid(shapely.from_wkb(wpg[int(j)].as_py()))
        if any(shapely.distance(g,shapely.from_wkb(wpg[int(q)].as_py()))<2 for q in k):
            r=max(5.,(b[2]-b[0])/600,(b[3]-b[1])/600); w,h=int((b[2]-b[0])/r)+1,int((b[3]-b[1])/r)+1; m=rasterize([(g,1)],out_shape=(h,w),transform=from_origin(b[0],b[3],r,r))>0; TIDAL[j]=bool(m.any() and (grid('land_mask_10.tif',b[0],b[3],r,w,h,rs=Resampling.nearest)[m]<.5).mean()>.5)
    return TIDAL[j]
def water(x0,y0,x1,y1):
    """vector water: (polygon, kind), breakwaters last"""
    i=np.nonzero((wpb[0]<x1)&(wpb[2]>x0)&(wpb[1]<y1)&(wpb[3]>y0))[0]; b=shapely.box(x0,y0,x1,y1); o=[]
    for j in i[np.argsort(wpk[i]==0,kind='stable')]:
        g=shapely.from_wkb(wpg[int(j)].as_py()); shapely.prepare(g)
        if not g.is_valid: g=shapely.make_valid(g)
        g=g if b.contains(g) else shapely.intersection(g,b)
        for q in shapely.get_parts(shapely.get_parts(g)):
            if q.geom_type=='Polygon' and q.area>1: o.append((q,2 if wpk[j]==3 and tidal(j) else int(wpk[j])))
    for g in V.get('addwater',[]): # mouths of creeks that are open to the river, missing in the shoreline data: [[lon,lat],...]
        q=shapely.intersection(shapely.Polygon(np.stack(ll2xy(*np.array(g).T),1)),b); o+=[(q_,2) for q_ in shapely.get_parts(q) if q_.geom_type=='Polygon' and q_.area>1]
    return o
def srgb(h): return (h>>16&255,h>>8&255,h&255)
def lattice(x0,y1,res,n,cell,sd):
    """smooth noise -1..1 on a lattice fixed to the map, so that all ground levels agree"""
    i0,j0=int(np.floor(x0/cell))-2,int(np.floor((y1-n*res)/cell))-2; m=int(n*res/cell)+6; i,j=np.meshgrid(np.arange(i0,i0+m,dtype='i8'),np.arange(j0,j0+m,dtype='i8')); h=(i*73856093^j*19349663^sd*83492791)&0xffffffff; h=(h^(h>>15))*2246822519&0xffffffff; h=(h^(h>>13))*3266489917&0xffffffff; return ((h^(h>>16))/2147483648.-1).astype('f4'),i0*cell,j0*cell,cell
def paint(res,n,ox,oy,detail):
    x0,y1=round((O[0]+ox)/res)*res-n*res/2,round((O[1]+oy)/res)*res+n*res/2; tr=from_origin(x0,y1,res,res); out=np.zeros((n,n,4),'u1')
    lr=max(res,5.); lc=grid('landcover_10.tif',x0,y1,lr,max(1,int(n*res/lr)),max(1,int(n*res/lr)),rs=Resampling.nearest); al=grid('albedo_10.tif',x0,y1,max(res,5.),max(1,int(n*res/max(res,5.))),max(1,int(n*res/max(res,5.))),band=[1,2,3])
    lut=np.zeros((256,4),'u1'); 
    for k,c in LCOL.items(): lut[k]=(*srgb(c),LK.get(k,0))
    base=lut[lc]; hh_,ww_=base.shape[:2]; al8=np.asarray(Image.fromarray(np.moveaxis(al,0,2)).resize((ww_,hh_),Image.BILINEAR)); del al; st_=al8[::4,::4]; m=(st_.sum(2,dtype='i4')>0)&(base[::4,::4,3]!=1); mean=st_[m].astype('f8').mean(0) if m.any() else np.ones(3); mm_=max(float(mean.mean()),1)
    for j_ in range(0,hh_,512):
        bs_=base[j_:j_+512]; a=al8[j_:j_+512].astype('f4'); m=(a.sum(2)>0)&(bs_[...,3]!=1); q=bs_[...,:3].astype('f4'); fo=(bs_[...,3]==6)[...,None]; k=np.where(fo,q*(.55+.45*(a.mean(2,keepdims=True)/mm_)),q*.55+(a*(128/np.maximum(mean,1)).astype('f4')*.45)); ba_=(lc[j_:j_+512]==6)[...,None]; k=np.where(ba_,q*.50+a*np.float32(128/mm_*.36),k); # bare ground keeps the hue of the satellite picture (the mean of a tile with much water is blue and would turn it pink)
        q[m]=k[m]; bs_[...,:3]=np.clip(q,0,255)
    if lr<=12: # grassland of the land cover on hillsides: rough grass (12); grey in the satellite image, steep and beside buildings: a cut slope (13) in the colour of that image
        from scipy.ndimage import maximum_filter,uniform_filter
        gr_=lc==3; re_=max(lr,10.); we_,he_=int(ww_*lr/re_)+1,int(hh_*lr/re_)+1; sl_=np.hypot(*np.gradient(grid('dem_10.tif',x0,y1,re_,we_,he_).astype('f4'),re_)); js_,is_=((np.arange(hh_)+.5)*lr/re_).astype(int).clip(0,he_-1),((np.arange(ww_)+.5)*lr/re_).astype(int).clip(0,we_-1); sl_=sl_[js_][:,is_]
        a=al8.astype('f4'); gn_=uniform_filter(a[...,1]-a[...,0],3); k=int(150/lr); by_=maximum_filter(np.asarray(lc==6),2*k+1); ct_=gr_&(sl_>.42)&(gn_<13)&(a.mean(2)>80)&by_; rg_=gr_&~ct_&(sl_>.17); base[rg_,3]=12; base[ct_,3]=13; base[ct_,:3]=np.clip(a[ct_]*1.12,0,255); del a
    del al8; wp=water(x0,y1-n*res,x0+n*res,y1) if V.get('shore',1) and res<=8 else []
    if res<3.5 and any(k_ in(1,2) for _,k_ in wp): # strip behind a built-up quay: 10 m cells mix water, grass and bare ground there; it is paved in one tone (mapped lawns and paths are drawn over it)
        from scipy.ndimage import distance_transform_edt,maximum_filter
        w_=rasterize([(g_,1) for g_,k_ in wp if k_ in(1,2)],(hh_,ww_),transform=from_origin(x0,y1,lr,lr),dtype='u1')>0
        if w_.any(): k_=(~w_)&(distance_transform_edt(~w_)*lr<24)&(lc!=2)&(lc!=6)&maximum_filter(np.asarray(lc==6),2*int(45/lr)+1)
        if w_.any() and k_.any(): ji_=distance_transform_edt(lc!=6,return_distances=False,return_indices=True); base[k_]=base[ji_[0][k_],ji_[1][k_]]; del k_,ji_   # same tone as the built ground beside it (one fixed light tone showed as pale patches)
        del w_
    if V.get('shore',1) and res<=8: # water of the land cover outside the water polygons is a wrong cell (shade, dark roofs): near real water it is paved, inland it takes the ground beside it; done before the borders are mixed, so that no blue seam stays
        f1_=base[...,3]==1
        if f1_.any() and not f1_.all():
            from scipy.ndimage import distance_transform_edt
            w_=rasterize([(g_,1) for g_,_ in wp],(hh_,ww_),transform=from_origin(x0,y1,lr,lr),dtype='u1')>0 if wp else np.zeros((hh_,ww_),bool); nw_=distance_transform_edt(~w_)*lr<24 if w_.any() else w_
            ji_=distance_transform_edt(f1_,return_distances=False,return_indices=True); p_=f1_&nw_; q_=f1_&~nw_; base[q_]=base[ji_[0][q_],ji_[1][q_]]; base[p_]=(168,163,153,0)
            if p_.any() and (lc==6).any(): d6_,j6_=distance_transform_edt(lc!=6,return_indices=True); q6_=p_&(d6_*lr<60); base[q6_]=base[j6_[0][q6_],j6_[1][q6_]]; del d6_,j6_,q6_
            del ji_,w_,nw_,p_,q_
        del f1_
    if res<3.5: # borders of the 10 m land cover are bent by noise and frayed, as in the maps, so that no cells show
        def ax_(t):   # lattice cell and smooth weight along one axis
            i_=np.floor(t).astype('i4'); f_=(t-i_).astype('f4'); return i_,f_*f_*(3-2*f_)
        N_=[]; xs_=(np.arange(n)+.5)*res; hb_,wb_=base.shape[:2]; bs_=base.reshape(-1,4)
        for c_,a_,sd_ in ((21.,13.,3),(8.,4.5,13),(2.2,1.6,23))[:3 if res<1 else 2]:
            for s_ in (sd_,sd_+1):
                g_,lx,ly,_=lattice(x0,y1,res,n,c_,s_); i_,f_=ax_((x0+xs_-lx)/c_); N_.append(((g_[:,i_]*(1-f_)+g_[:,i_+1]*f_)*np.float32(a_),*ax_((y1-xs_-ly)/c_)))
        for j_ in range(0,n,128):
            r_=slice(j_,min(n,j_+128)); D_=[0.,0.]
            for q_,(g_,i_,f_) in enumerate(N_): f=f_[r_][:,None]; D_[q_&1]=D_[q_&1]+g_[i_[r_]]*(1-f)+g_[i_[r_]+1]*f
            u_=((xs_.astype('f4')[None]+D_[0])/lr-.5).clip(0,wb_-1.001); v_=((xs_[r_].astype('f4')[:,None]+D_[1])/lr-.5).clip(0,hb_-1.001); a_=u_.astype('i4'); b_=v_.astype('i4'); f=(u_-a_)[...,None]; g=(v_-b_)[...,None]; k_=b_*wb_+a_
            out[r_][...,:3]=(bs_[k_,:3]*((1-f)*(1-g))+bs_[k_+1,:3]*(f*(1-g))+bs_[k_+wb_,:3]*((1-f)*g)+bs_[k_+wb_+1,:3]*(f*g)+.5).astype('u1'); out[r_][...,3]=bs_[k_+(f[...,0]>.5)+wb_*(g[...,0]>.5),3]
        del N_
    elif base.shape[0]!=n:
        im=Image.fromarray(base[...,:3]).resize((n,n),Image.BICUBIC); out[...,:3]=np.asarray(im); out[...,3]=np.asarray(Image.fromarray(base[...,3]).resize((n,n),Image.NEAREST))
    else: out[:]=base
    if res>8: return dict(x0=x0-O[0],y1=y1-O[1],res=res,w=n,h=n,c=4),out
    sh=[]
    ids=qbox(aib,x0,y1-n*res,x0+n*res,y1); ids=ids[np.argsort(aip[ids],kind='stable')]; un_=set(aic[ids].tolist())-set(AC)-BASE     # new rows stand at the end of the table: painted by their priority
    if un_: log('GROUND CLASSES WITHOUT A MATERIAL',sorted(un_))
    for i in ids:
        c=int(aic[i])
        if c in AC and AI['area'][i]>res*res*6 and (AI['layer'][i]>=0) and c!=11: sh.append((aring(i),c))
    idx=np.zeros((n,n),'u1')
    if wp: rasterize([(g_,{0:165,1:164,2:164}.get(k_,166)) for g_,k_ in wp],out=idx,transform=tr); del wp
    m=(idx==0)&(out[...,3]==1) if V.get('shore',1) else None
    if m is not None: out[m]=(168,163,153,0); del m
    wv=idx==164
    if sh: rasterize(sh,out=idx,transform=tr)
    if res<1:
        ca_,cl_=courts.paint(courtlist(x0,y1-n*res,x0+n*res,y1),res,.05 if VEC else None); cv=cl_ if VEC else []
        for q in((ca_,) if VEC else (ca_,cl_)):
            if q: rasterize(q,out=idx,transform=tr)
    wv&=~np.isin(idx,(10,11,17,42,43,48,51,60,61,62)); idx[wv]=164   # (44, the outline of a bridge, is not land: the deck is a body of its own) port, park and building land in OSM often reaches into the water; only decks, piers and dams stand in it
    ids=qbox(lib,x0,y1-n*res,x0+n*res,y1); L=[]
    for i in ids:
        c=int(lic[i])
        if c not in LSTY or lif[i]&(1|2|8) or liw[i]<res*.35 or (HKS and LH[i]>128): continue
        L.append((LSTY[c][2],c,i))
    L.sort(key=lambda t:t[0]); s2=[]; mk=[]; kerb=[]
    for _,c,i in L:
        v=LV[LI['v0'][i]:LI['v0'][i]+LI['nv'][i],:2]; g=shapely.LineString(v); w=float(liw[i])
        if res<1 and c<=6 or c in(14,15,16) and res<1: kerb.append((g.buffer(w/2+(2.6 if c in(3,4,5,6) else .5),cap_style='flat',quad_segs=3),100))
        s2.append((g.buffer(max(w,res)/2,cap_style='round',quad_segs=3),100+c))
        if detail and c in(1,2,3,4,5,14,15,16) and g.length>12:
            one=lif[i]&4; nl=max(1,int(round(w/3.4))); 
            for j in range(1,nl):
                o=(j-nl/2)*w/nl; k=g.parallel_offset(abs(o),'left' if o>0 else 'right') if abs(o)>.05 else g; mid=(not one) and abs(o)<.3
                for p in (k.geoms if hasattr(k,'geoms') else [k]):
                    if p.is_empty: continue
                    if mid: mk.append((p.buffer(.10,cap_style='flat'),201)); continue
                    for s in np.arange(3,p.length-3,9 if c>2 else 12): mk.append((shapely.ops.substring(p,s,s+(3 if c>2 else 5)).buffer(.07,cap_style='flat'),201))
            for o in (w/2-.3,-(w/2-.3)):
                k=g.parallel_offset(abs(o),'left' if o>0 else 'right')
                if not k.is_empty: mk.append((k.buffer(.06,cap_style='flat'),200+(2 if left and c>2 else 1)))
    hkm=None; ha=HKS.areas(x0,y1-n*res,x0+n*res,y1,res*res*5) if HKS else []
    if ha: hkm=rasterize([(g_,1) for g_,_ in ha],(n,n),transform=tr,dtype='u1')>0
    if detail:
        x_,y_=PTI['x'],PTI['y']; w_=(x_>x0)&(x_<x0+n*res)&(y_>y1-n*res)&(y_<y1)&(PTI['cls']==21)&np.isfinite(PTA['dir'])
        for i in np.nonzero(w_)[0]:
            k_=PTA['sub'][i]&15; 
            if k_ not in(2,3,4,5): continue
            if hkm is not None and k_!=4 and hkm[min(max(int((y1-y_[i])/res),0),n-1),min(max(int((x_[i]-x0)/res),0),n-1)]: continue   # surveyed paint is there
            e_=np.radians(PTA['dir'][i]); d_=np.array([np.cos(e_),np.sin(e_)]); p_=np.array([-d_[1],d_[0]]); c_=np.array([x_[i],y_[i]],float); L_=float(PTA['len'][i]) if PTA['len'][i]>2 else 8.; B_=float(PTA['wid'][i]) or 3.8
            if left and k_==4: # two rows of studs
                for s_ in(-1,1):
                    for o_ in np.arange(-L_/2+.3,L_/2,.6): q_=c_+p_*o_+d_*s_*B_*.42; mk.append((shapely.box(q_[0]-.07,q_[1]-.07,q_[0]+.07,q_[1]+.07),201))
            else:
                for o_ in np.arange(-L_/2+.35,L_/2-.1,1.): q_=c_+p_*o_; mk.append((shapely.LineString([q_-d_*B_/2,q_+d_*B_/2]).buffer(.25,cap_style='flat'),201))
            for s_ in(-1,1): q_=c_+d_*s_*(B_/2+1.1); mk.append((shapely.LineString([q_-p_*L_*.48,q_+p_*L_*.48]).buffer(.15,cap_style='flat'),201))
    if ha and detail: mk+=HKS.paint(x0,y1-n*res,x0+n*res,y1,0. if VEC else res,O+C,(520. if res<.3 else 1100.) if VEC else 420. if res<.3 else 0.)
    if VEC and detail:
        if ha and res<.3: mk+=HKS.symbol_polys(O+C,HPI,HPA)
        pv_=[g_ for g_,k_ in ha or () if 152<=k_<=157 or k_==161]   # pavements and islands: road paint ends at the kerb
        if pv_ and mk:
            pv_=np.array(pv_,object); tv_=shapely.STRtree(pv_); gm_=np.array([g_ for g_,_ in mk],object); c_=shapely.centroid(gm_); near_=np.hypot(shapely.get_x(c_)-(O+C)[0],shapely.get_y(c_)-(O+C)[1])<260; hit_={}
            for a_,b_ in tv_.query(gm_[near_],predicate='intersects').T: hit_.setdefault(np.nonzero(near_)[0][a_],[]).append(b_)
            for a_,b_ in hit_.items(): gm_[a_]=shapely.difference(gm_[a_],shapely.union_all(pv_[b_]).buffer(.02))
            mk=[(g_,k_) for g_,(_,k_) in zip(gm_,mk) if not g_.is_empty]
        MKV.append((shapely.box(x0,y1-n*res,x0+n*res,y1),[(g_,201) for g_,_ in cv]+[(g_,160) for g_,k_ in ha or () if k_==160]+[(g_,161) for g_,k_ in ha or () if k_==161]+mk)); mk=[]
    for q in (kerb,s2,[(g_,152 if k_==161 else k_) for g_,k_ in ha if k_!=160] if ha and VEC and detail else ha,mk):
        if q: rasterize(q,out=idx,transform=tr)
    idx[wv&(idx>=100)&(idx<150)]=164; del wv     # ends of paths and roads that reach over the water: bridges are bodies of their own, a painted strip would leave a thin plate of land hanging there
    if ha and res<.3 and not VEC: log('road symbols',HKS.symbols(idx,x0,y1,res,O+C,HPI,HPA))
    lut=np.zeros((256,4),'u1')
    for c,(h,k) in AC.items(): lut[c]=(*srgb(h),k)
    for c,(h,k,_) in LSTY.items(): lut[100+c]=(*srgb(h),k)
    lut[164]=(95,143,154,7); lut[165]=(143,138,128,0); lut[166]=(95,143,154,1)
    if HKS: HKS.lut(lut)
    courts.lut(lut)
    lut[100]=(168,162,154,5); lut[201]=(226,226,222,4); lut[202]=(222,190,80,4)
    grn=np.zeros(256,bool); grn[[c for c,(h,k) in AC.items() if k==3]]=True   # woods inside parks keep the colour of woods
    # but only where the canopy raster shows crowns: tree cells of the 10 m land cover without any height are lawn there
    from scipy.ndimage import maximum_filter,uniform_filter
    cr_=max(4.,res); cw_=int(n*res/cr_); cv_=grid('canopy_4.tif',x0,y1,cr_,cw_,cw_,rs=Resampling.average).astype('f4'); cv_=uniform_filter(maximum_filter(cv_,3),3)
    rd_=max(30.,res); rw_=int(n*res/rd_)+1; ze_=grid('dem_10.tif',x0,y1,rd_,rw_,rw_,rs=Resampling.average).astype('f4'); sl_=np.hypot(*np.gradient(ze_,rd_)); st_=(uniform_filter(sl_,3)>.17)&(uniform_filter(sl_,3)<3); jr_=((np.arange(cw_)+.5)*cr_/rd_).astype(int).clip(0,rw_-1); cv_[st_[jr_][:,jr_]]=9.    # a hillside that the land cover calls wood is wood or closed shrub, however low; lawns with single trees lie on flat ground
    xc_=(((np.arange(n)+.5)*res/cr_-.5).clip(0,cw_-1.001)).astype('f4'); ic_=xc_.astype('i4'); fc_=xc_-ic_
    for a in range(0,n,1024):
        q=idx[a:a+1024]; w6=grn[q]&(out[a:a+1024,:,3]==6)
        if w6.any(): j_=ic_[a:a+1024]; g_=fc_[a:a+1024][:,None]; top=cv_[j_][:,ic_]*(1-fc_)+cv_[j_][:,ic_+1]*fc_; bot=cv_[j_+1][:,ic_]*(1-fc_)+cv_[j_+1][:,ic_+1]*fc_; w6&=(top*(1-g_)+bot*g_)>3.
        w6|=grn[q]&(out[a:a+1024,:,3]>=12)      # so do rough grass and cut slopes
        m=(q>0)&~w6; out[a:a+1024][m]=lut[q[m]]
    return dict(x0=x0-O[0],y1=y1-O[1],res=res,w=n,h=n,c=4),out
import shapely.ops,shapely.affinity,zlib
def pack(a,f):
    """u32 per 16 x 16 tile (bit 31: number of a stored tile, else none), u32 colour per tile, then blocks of 256 tiles deflated"""
    h,w=a.shape[0]//16,a.shape[1]//16; tab=np.zeros((h*w,2),'<u4'); n=0; bl=[]; pend=[]
    for j in range(0,h,64):
        q=np.ascontiguousarray(a[j*16:min(j+64,h)*16,:w*16]).view('<u4')[...,0]; k=q.shape[0]//16; t=q.reshape(k,16,w,16).swapaxes(1,2).reshape(-1,256); c=(t==t[:,:1]).all(1); r=slice(j*w,j*w+len(t)); tab[r,1]=t[:,0]; m=np.nonzero(~c)[0]; tab[j*w+m,0]=(1<<31)|(n+np.arange(len(m))); n+=len(m); pend.append(t[m]); p=np.concatenate(pend); e=len(p)//256*256 if j+64<h else len(p); bl+=[zlib.compress(p[z:z+256].tobytes(),1) for z in range(0,e,256)]; pend=[p[e:]]
    with open(f,'wb') as o: o.write(np.array([w,h,n,len(bl)],'<u4').tobytes()); o.write(np.array([len(b) for b in bl],'<u4').tobytes()); o.write(tab.tobytes()); [o.write(b) for b in bl]
VEC=True; MKV=[]; lev=[]; gm=V.get('ground',[[.15,6000,300],[.6,6000,1500],[3.,5000,6000],[12.,5000,24000],[60.,3600,60000]])
for i,(res,n,fw) in enumerate(gm):
    m,a=paint(res,n,*(C+hv*fw),res<1); m['file']=f'gr{i}.gz'; pack(a,OUT+'/'+m['file']); lev.append(m); log('ground',res,n)
    if i==2: GL=(m,a[...,3].copy())
    if i==1: GN=(m,a[...,3].copy())
    if i==0: GF=(m,a[...,3].copy())
    del a
gn=V.get('groundnear') or ([.03,2816,36] if float(V.get('h',99))<12 else None)
if gn: # road paint and kerbs right in front of a camera at eye height, or [cell m, cells, metres ahead] for a low view over streets
    m,a=paint(gn[0],gn[1],*(C+hv*gn[2]),True); m['file']='grn.gz'; pack(a,OUT+'/grn.gz'); lev.insert(0,m); log('ground near'); del a
XING=[]
def crossings(far=420.):
    """fields of the crossings near the camera in scene axes: yellow bars of the survey, else the box of the mapped point"""
    c=O+C; g=[a.buffer(.75) for a,k in HKS.areas(c[0]-far,c[1]-far,c[0]+far,c[1]+far,.1) if k==160] if HKS else []; o=[shapely.union_all(g).buffer(-.65)] if g else []
    if not HKS:
        for i in np.nonzero((PTI['cls']==21)&np.isfinite(PTA['dir'])&(np.hypot(PTI['x']-c[0],PTI['y']-c[1])<far))[0]:
            e=np.radians(PTA['dir'][i]); L=float(PTA['len'][i]) if PTA['len'][i]>2 else 8.; B=float(PTA['wid'][i]) or 3.8; o.append(shapely.affinity.translate(shapely.affinity.rotate(shapely.box(-B/2,-L/2,B/2,L/2),e,origin=(0,0),use_radians=True),PTI['x'][i],PTI['y'][i]))
    if not o: return
    u=shapely.affinity.translate(shapely.union_all(o),-O[0],-O[1]); shapely.prepare(u); w=u.buffer(.8); shapely.prepare(w); XING[:]=[u,w]
crossings()
def marks():
    """road paint and court lines as triangles in the plane (the renderer looks them up at every sample: sharp at any size); the finer level wins inside its square"""
    import mapbox_earcut as ec
    T=[];K=[]; done=None
    for bx_,q in MKV:
        q=[(g,k) for g,k in q if not g.is_empty]
        if not q: continue
        g=np.array([a for a,_ in q],object); k=np.array([b for _,b in q]); c_=shapely.centroid(g); cx_,cy_=shapely.get_x(c_)-O[0],shapely.get_y(c_)-O[1]; b=shapely.bounds(g); r_=np.hypot(b[:,2]-b[:,0],b[:,3]-b[:,1])/2; m=infr(cx_,cy_,10.)|(r_>25); g,k=g[m],k[m]
        if done is None: g=np.where(shapely.covers(bx_,g),g,shapely.intersection(g,bx_)) if len(g) else g
        else: i_=shapely.intersects(done,g); g[i_]=shapely.difference(g[i_],done)
        done=bx_ if done is None else done
        for a,b_ in zip(g,k):
            for p in shapely.get_parts(shapely.get_parts(a)):
                if p.geom_type!='Polygon' or p.area<1e-4: continue
                R=[np.array(p.exterior.coords)[:-1]]+[np.array(h.coords)[:-1] for h in p.interiors]; v=np.concatenate(R)-O; i=ec.triangulate_float64(v,np.cumsum([len(h) for h in R]).astype('u4')); T.append(v[i].reshape(-1,6).astype('f4')); K.append(np.full(len(i)//3,b_))
    if not T: return 0
    T=np.concatenate(T); K=np.concatenate(K); col={160:(216,176,74,4),161:(0xc3,0xa0,0x52,10),201:(226,226,222,4),202:(222,190,80,4),163:(74,74,72,2)}; q=np.zeros(len(T),dtype=[('t','f4',6),('c','u1',4)]); q['t']=T; lt=np.zeros((256,4),'u1')
    for a,b in col.items(): lt[a]=b
    q['c']=lt[K]; q[q['c'][:,3]>0].tofile(OUT+'/marks.bin'); return len(q)
log('road paint, triangles',marks()); del MKV
def gcls(x,y):
    o=gcls_(x,y)
    if V.get('woodnear'): o[(o==3)&(np.hypot(x-C[0],y-C[1])<V['woodnear'])]=6   # overgrown slope right at the camera
    return o
def gcls_(x,y):
    o=np.zeros(len(x),'u1')
    for m,a in(GL,GN,GF):
        i=((x-m['x0'])/m['res']).astype(int); j=((m['y1']-y)/m['res']).astype(int); k=(i>=0)&(j>=0)&(i<m['w'])&(j<m['h']); o[k]=a[j[k],i[k]]
    o[o==7]=1; return o
# ---------------------------------------------------------------- terrain
SEA=.35
def vecwet(xa,ya,res,n,m):
    """water after the vector shoreline on a grid of points; xa, ya = first point"""
    wp=water(xa-res/2,ya+res/2-m*res,xa-res/2+n*res,ya+res/2); ix_=np.zeros((m,n),'u1')
    if wp: rasterize([(g_,1 if k_ else 0) for g_,k_ in wp],out=ix_,transform=from_origin(xa-res/2,ya+res/2,res,res))
    return ix_>0
def shoreflat(z,wet,res):
    """the terrain models slope down to the sea bed over the last metres of a quay: low land at the shore takes the height of the ground just behind it"""
    from scipy.ndimage import distance_transform_edt
    if not wet.any() or wet.all(): return z
    in_=~wet&(distance_transform_edt(~wet)*res>14+res*.5)
    if not in_.any(): return z
    d_,(j_,i_)=distance_transform_edt(~in_,return_indices=True); q_=z[j_,i_]; k_=~wet&~in_&(d_*res<30+res*1.5)&(q_<6)&(q_>z); z=z.copy(); z[k_]=q_[k_]; return z
def terrain(ext,res,inner,canopy):
    c=C+0; n=int(2*ext/res); x0=np.floor((O[0]+c[0]-ext)/res)*res; y1=np.ceil((O[1]+c[1]+ext)/res)*res; z=dem(x0-res/2,y1+res/2,res,n+1,n+1); lm=grid('land_mask_10.tif',x0-res/2,y1+res/2,res,n+1,n+1,rs=Resampling.nearest if res<=10 else Resampling.average); ld=lm>=.5 if res<=10 else lm>.5
    if res<=40 and V.get('shore',1): # what the vector shoreline calls land is land, even where the 10 m raster has water (quays)
        wt_=vecwet(x0,y1,res,n+1,n+1); from scipy.ndimage import binary_dilation; ld=~wt_&binary_dilation(ld,iterations=max(1,int(np.ceil(60/res)))); z=shoreflat(np.where(ld,np.maximum(z,1.3),z),wt_|~ld,res)
    z=np.where(ld,np.maximum(z,1.3),np.minimum(z,-1.2))
    if res<=40 and V.get('shore',1): # land reaches a little beyond the raster shoreline, the vector shoreline cuts it in the tracer
        from scipy.ndimage import grey_dilation
        z=np.where(ld,z,np.minimum(z,-1.2))
        for _ in range(2 if res<=10 else 1): q_=grey_dilation(np.where(ld,z,-99.),size=(3,3)); m_=~ld&(q_>-90); z[m_]=np.minimum(q_[m_],5.5); ld=ld|m_      # not over 5.5 m: the tracer opens land over water only up to 6 m, and higher plates would show their dark underside in the water
    if canopy:
        k=grid('canopy_4.tif',x0-res/2,y1+res/2,res,n+1,n+1,rs=Resampling.average).astype('f4'); cl=grid('landcover_10.tif',x0-res/2,y1+res/2,res,n+1,n+1,rs=Resampling.nearest); rn=np.random.default_rng(1).random(z.shape); xx_=x0+res*np.arange(n+1)-O[0]-C[0]; yy_=y1-res*np.arange(n+1)-O[1]-C[1]; far_=np.hypot(xx_[None,:],yy_[:,None])   # single trees stand up to 4 km, thin ones up to 9 km; only beyond them the ground carries the crowns
        z+=np.where((cl==2)&ld,k*(.55+.75*rn)*np.where(far_<4000,0,np.where(far_<9000,.4,1)) if 'treefar' not in V else 0,0)
    if canopy and 'treefar' in V: # woods beyond the single trees: a smooth, full canopy, so that ridges stay calm
        from scipy.ndimage import uniform_filter; z+=np.where((cl==2)&ld&(far_>V['treefar']),uniform_filter(k,3)*(.86+.14*rn),0)
    xs=x0-O[0]+np.arange(n+1)*res; ys=y1-O[1]-np.arange(n+1)*res; gy,gx=np.gradient(z,res); N=np.stack([-gx,gy,np.ones_like(z)],-1); N/=np.linalg.norm(N,axis=-1)[...,None]; N8=np.zeros((n+1,n+1,4),'i1'); N8[...,:3]=np.round(N*127)
    X,Y=np.meshgrid(xs,ys); mx,my=X[:-1,:-1]+res/2,Y[:-1,:-1]-res/2; k=infr(mx,my,60.,res*1.5,mx=1.7e5); 
    if inner: k&=~((np.abs(mx-inner[0])<inner[2]-res*.01)&(np.abs(my-inner[1])<inner[3]-res*.01))
    dz=(z[:-1,:-1]>-1)|(z[1:,1:]>-1)|(z[:-1,1:]>-1)|(z[1:,:-1]>-1); k&=dz|(np.hypot(mx-C[0],my-C[1])<400); j,i=np.nonzero(k); P=np.stack([X,Y,z],-1).astype('f4')
    a,b,c_,d=P[j,i],P[j,i+1],P[j+1,i+1],P[j+1,i]; na,nb_,nc,nd=N8[j,i],N8[j,i+1],N8[j+1,i+1],N8[j+1,i]
    T1=np.concatenate([np.stack([a,d,c_],1),np.stack([a,c_,b],1)]); N1=np.concatenate([np.stack([na,nd,nc],1),np.stack([na,nc,nb_],1)]); mid=(x0-O[0]+n*res/2,y1-O[1]-n*res/2,n*res/2,n*res/2)
    # skirt around the inner hole hides the change of resolution
    return T1,N1,mid,(x0,y1,res,z)
TN=[];nt=0;inner=None;ZR=[]; rings=V.get('terrain',[[700,10,0],[3000,20,0],[9000,40,1],[24000,100,1],[60000,300,1],[170000,1000,1]]); 
for q,(ext,res,cn) in enumerate(rings):
    if q and ext>(R*7.7 if float(V.get('h',99))<12 else 2e5): break   # land runs on to the edge of the data, far beyond the last buildings
    a,n_,inner,zz=terrain(ext,res,inner,cn); 
    if q==0: ZN=zz
    ZR.append(zz)
    if q and len(a): pass
    add(a,3,nt+np.arange(len(a))); TN.append(n_); nt+=len(a); log('terrain',ext,res,len(a))
np.concatenate(TN).tofile(OUT+'/tn.bin')
s=4.e5; q=np.array([[-s,-s,SEA],[s,-s,SEA],[s,s,SEA],[-s,s,SEA]]); add([q[[0,1,2]],q[[0,2,3]]],7,0)
DR=V.get('demres',20.); DN=2000; dx0,dy1=np.floor((O[0]+C[0]+hv[0]*DR*DN*.42-DR*DN/2)/DR)*DR,np.ceil((O[1]+C[1]+hv[1]*DR*DN*.42+DR*DN/2)/DR)*DR; DG=dem(dx0,dy1,DR,DN,DN); lm=grid('land_mask_10.tif',dx0,dy1,DR,DN,DN,rs=Resampling.nearest); np.where(lm>0,np.maximum(DG,.4),np.minimum(DG,-.5)).astype('f4').tofile(OUT+'/dem.bin'); demj=dict(file='dem.bin',x0=dx0-O[0],y1=dy1-O[1],res=DR,w=DN,h=DN)
Z30=None
def zmesh(x,y):
    """height of the drawn land, from the finest ring that holds the point"""
    x,y=np.asarray(x,float),np.asarray(y,float); h=np.full(x.shape,-99.); td=np.ones(x.shape,bool)
    for x0_,y1_,rs_,z_ in ZR:
        a=(x+O[0]-x0_)/rs_; b=(y1_-y-O[1])/rs_; m=td&(a>=0)&(b>=0)&(a<z_.shape[1]-1)&(b<z_.shape[0]-1)
        if m.any(): i,j=a[m].astype(int),b[m].astype(int); f,g=a[m]-i,b[m]-j; h[m]=(z_[j,i]*(1-f)+z_[j,i+1]*f)*(1-g)+(z_[j+1,i]*(1-f)+z_[j+1,i+1]*f)*g; td&=~m
    return h
def zat(x,y):
    """terrain height (msl) at scene coordinates, from the finest data"""
    global Z30
    x,y=np.atleast_1d(np.asarray(x,float)),np.atleast_1d(np.asarray(y,float))
    if Z30 is None:
        a=max(R,3000)*1.05; r=10. if R<9000 else 20.; n=int(2*a/r); xa=np.floor((O[0]+C[0]-a)/r)*r; ya=np.ceil((O[1]+C[1]+a)/r)*r; z_=np.maximum(dem(xa,ya,r,n,n),1.3); Z30=(xa-O[0],ya-O[1],r,shoreflat(z_,vecwet(xa+r/2,ya-r/2,r,n,n),r) if V.get('shore',1) else z_)
    xa,ya,r,z=Z30; i=((x-xa)/r-.5).clip(0,z.shape[1]-1.01); j=((ya-y)/r-.5).clip(0,z.shape[0]-1.01); a,b=i.astype(int),j.astype(int); p,q=i-a,j-b; h=(z[b,a]*(1-p)+z[b,a+1]*p)*(1-q)+(z[b+1,a]*(1-p)+z[b+1,a+1]*p)*q
    x0,y1,r,z=ZN; i=(x+O[0]-x0)/r; j=(y1-O[1]-y)/r; k=(i>=0)&(j>=0)&(i<z.shape[1]-1)&(j<z.shape[0]-1)     # near ring: exactly the drawn triangles, so that nothing floats or sinks
    if k.any():
        i,j=i[k],j[k]; a,b=i.astype(int),j.astype(int); p,q=i-a,j-b; A_,B_,C_,D_=z[b,a],z[b,a+1],z[b+1,a+1],z[b+1,a]; g=np.where(q>=p,A_+(D_-A_)*q+(C_-D_)*p,A_+(B_-A_)*p+(C_-B_)*q); h=h.copy(); h[k]=np.where(np.minimum(np.minimum(A_,B_),np.minimum(C_,D_))>=1.,g,h[k])
    return h
# ---------------------------------------------------------------- landmarks
NHOME=[0]; HWC=np.array([hx(q_) for q_ in(0xe4dccb,0xdccfbb,0xd6c6b2,0xe6e2d8,0xcfc8bd,0xd8c0ae,0xc6c1b8,0xdfd2b0,0xc4ccca,0xd3b8a4,0xb9b0a4,0xe9e4da)])
NSTEP=[0]
def stepped(t,ids,fl=2.95):
    """Leaning walls of the official meshes (5 to 17 degrees, back from the street) are storeys that step back; the mesh draws only the plane through them.
    Within 3 km each such wall is cut at the floors: every storey stands upright on the line of its lower edge and has a ledge at its top."""
    n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]).astype(float); l=np.maximum(np.linalg.norm(n,axis=1),1e-9); n/=l[:,None]; ce=t.mean(1); k=(n[:,2]>.09)&(n[:,2]<.3)&(np.ptp(t[...,2],axis=1)>3.5)&(l>8.)&(np.hypot(ce[:,0]-C[0],ce[:,1]-C[1])<3000)
    if not k.any(): return t,ids
    T_,I_=[t[~k]],[ids[~k]]
    for q,i,m in zip(t[k].astype(float),ids[k],n[k]):
        z0,z1=q[:,2].min(),q[:,2].max(); h=m[:2]/np.hypot(*m[:2]); s_=m[2]/np.hypot(*m[:2]); zz=np.r_[z0,np.arange(np.floor(z0/fl)+1,np.ceil(z1/fl))*fl,z1]; out=[]
        for a,b in zip(zz[:-1],zz[1:]):
            if b-a<.02: continue
            P=[tuple(p) for p in q]
            for lim,sg in((a,1),(b,-1)): # cut the triangle to this storey
                R=[]
                for u,v in zip(P,P[1:]+P[:1]):
                    du,dv=sg*(u[2]-lim),sg*(v[2]-lim)
                    if du>=0: R.append(u)
                    if du*dv<0: w=du/(du-dv); R.append(tuple(np.array(u)+(np.array(v)-np.array(u))*w))
                P=R
                if len(P)<3: break
            if len(P)<3: continue
            P=np.array(P); U=P.copy(); U[:,:2]+=h*((P[:,2]-a)*s_)[:,None]   # upright, on the line of the lower edge of the storey
            out+=[[U[0],U[j],U[j+1]] for j in range(1,len(U)-1)]
            for j in range(len(P)): # sides, and the ledge where an edge lies on the floor above
                p0,p1,u0,u1=P[j],P[(j+1)%len(P)],U[j],U[(j+1)%len(P)]; out+=[[p0,u1,u0],[p0,p1,u1]]
        T_.append(np.array(out,'f4').reshape(-1,3,3)); I_.append(np.full(len(out),i,ids.dtype)); NSTEP[0]+=1
    T_=np.concatenate(T_).astype(t.dtype); I_=np.concatenate(I_); g=np.linalg.norm(np.cross(T_[:,1]-T_[:,0],T_[:,2]-T_[:,0]),axis=1)>1e-4; return T_[g],I_[g]
def homes_at(t,every=False):
    """number of the home (building class 1, or a slender tower of the classes trade and public: flats or a hotel) that each triangle belongs to, -1 for all others: the nearest outline within 6 m of the point half a metre behind the wall"""
    I_=np.load(D+'bld_items.npy',mmap_mode='r'); c_=t.mean(1); n_=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); l_=np.maximum(np.hypot(n_[:,0],n_[:,1]),1e-9); X_=c_[:,0]-n_[:,0]/l_*.5+O[0]; Y_=c_[:,1]-n_[:,1]/l_*.5+O[1]; o_=np.full(len(t),-1,'i8')
    k_=np.nonzero((I_['x1']>X_.min()-2)&(I_['x0']<X_.max()+2)&(I_['y1']>Y_.min()-2)&(I_['y0']<Y_.max()+2)&(I_['h']>12))[0]
    if not len(k_): return o_
    R_=np.load(D+'bld_rings.npy',mmap_mode='r'); V_=np.load(D+'bld_verts.npy',mmap_mode='r'); g_=[]
    for i_ in k_: s_,n2_=int(R_[I_['ring0'][i_],0]),int(R_[I_['ring0'][i_],1]); g_.append(shapely.Polygon(np.asarray(V_[s_:s_+n2_]).astype('f8')))
    q_=I_[k_]; ar_=shapely.area(np.array(g_)); ho_=(q_['cls']==1)|((q_['cls']==0)&(q_['h']>60))|(np.isin(q_['cls'],(5,8,9))&(q_['h']>55)&(ar_<1000))|every
    pt_=shapely.points(X_,Y_); a_,b_=shapely.STRtree(g_).query(pt_,predicate='dwithin',distance=5.)
    if not len(a_): return o_
    ds_=shapely.distance(pt_[a_],np.array(g_)[b_]); top_=t[:,:,2].max(1)-zat(X_-O[0],Y_-O[1]); ds_=ds_+np.where(np.asarray(q_['h'])[b_]<top_[a_]-12,50.,0.)+np.where(q_['h'][b_]>top_[a_]*3+20,1.5,0.)   # a tower on its podium: the wall belongs to the outline that is tall enough
    n_=np.lexsort((ds_,a_)); a_,b_=a_[n_],b_[n_]; f_=np.r_[True,a_[1:]!=a_[:-1]]; a_,b_=a_[f_],b_[f_]; m_=ho_[b_]; o_[a_[m_]]=k_[b_[m_]]; return o_
vr=max(R,6000)+1500; vc,vw=int((O[0]-vr-X0)//30),int((Y1-O[1]-vr)//30); vn=int(2*vr/30); VI=rasterio.open(D+'night_30.tif').read(1,window=Window(vc,vw,vn,vn),boundless=True,fill_value=0); vat=lambda x,y: VI[((Y1-O[1]-y)/30-vw).astype(int).clip(0,vn-1),((x+O[0]-X0)/30-vc).astype(int).clip(0,vn-1)]
sys.path.insert(0,A+'/src/lumen'); import carpack,bridge_light,model_light,walldir,deckfit,noshop,landmark_walls,brackets,halves; LMW=[]; PODB=[]; NOSHOP=noshop.Mask(C[0]+O[0]-6000,C[1]+O[1]-6000,C[0]+O[0]+6000,C[1]+O[1]+6000); UTIL=noshop.Mask(C[0]+O[0]-9000,C[1]+O[1]-9000,C[0]+O[0]+9000,C[1]+O[1]+9000,'utility'); VENUE=noshop.Mask(C[0]+O[0]-9000,C[1]+O[1]-9000,C[0]+O[0]+9000,C[1]+O[1]+9000,('amenity=theatre','building=theatre')); NUT=[0]; NVE=[0]; DKT=[]; DKM=[]; BAYS=[[0.,0.,1.,0.,0.,0.,0.,0.]]; MPOST=[]; BRL=[]; NMAST=[0]; NQU=[0]; TWR=[]; lmid=json.load(open(D+'bld_lm.json')) if os.path.exists(D+'bld_lm.json') else {}; have=set(); tex=[]; XT=[]; XA=[]; TT=[]; ntt=0; MD=A+'/data/models/'; nlm=0; nsav=0
import tiledeck; TDK=tiledeck.Decks(); LWALL={}; VT_=[e_ for e_ in (json.load(open(D+'views_models/index_views.json')) if V.get('viewtiles') else []) if e_['slug'][8:].replace('_','-').upper() in V['viewtiles']]; VTR=sorted({i_ for e_ in VT_ for i_ in e_['rows']})     # official tiles that only the views use (src/views/view_tiles.py), and the footprints they replace
for ip in sorted(glob.glob(MD+'index*.json'))+(['views'] if VT_ else []):
    try: L=VT_ if ip=='views' else json.load(open(ip))
    except Exception as e: log(ip,e); continue
    for e in L:
        if e['slug'] in V.get('hide',()): have.add(e['slug']); continue   # the building the camera stands in
        x,y=ll2xy(e['lon'],e['lat']); x-=O[0]; y-=O[1]; p=MD+e['slug']+'.npz'
        if os.path.exists(D+'views_models/'+e['slug']+'.npz'): p=D+'views_models/'+e['slug']+'.npz'   # finer version for the views (src/views/bridge_detail.py)
        if not os.path.exists(p): continue
        rad=float(np.hypot(*(np.array(e['bbox'])[[3,4]]-np.array(e['bbox'])[[0,1]])))/2 if 'bbox' in e else 160.
        if not infr(np.float64(x),np.float64(y),60.,min(rad,2500.) if 'bridge' in e['slug'] or 'tile' in e['slug'] else rad): 
            have.add(e['slug']); continue
        try: z=np.load(p); v,f_,c,m=z['v'].astype('f8'),z['f'],z['c'],z['m']
        except Exception as ex: log('skip',e['slug'],ex); continue
        have.add(e['slug']); d=max(float(np.hypot(x-C[0],y-C[1]))-rad,20.); cell=.5*d*pix
        if cell>.12 and len(f_)>5000 and 'tile' in e['slug']: # corners closer than half a pixel become one, faces without area go; landmarks and everything that emits light stay as they are
            g_=np.round(v/cell).astype(np.int64); g_-=g_.min(0); s_=g_.max(0)+1; key=(g_[:,0]*s_[1]+g_[:,1])*s_[2]+g_[:,2]; _,fi_,iv_=np.unique(key,return_index=True,return_inverse=True); f2_=iv_.ravel()[f_]; kp=(f2_[:,0]!=f2_[:,1])&(f2_[:,1]!=f2_[:,2])&(f2_[:,0]!=f2_[:,2]); srt=np.sort(f2_,1); _,un=np.unique((srt[:,0].astype(np.int64)*len(fi_)+srt[:,1])*len(fi_)+srt[:,2],return_index=True); u_=np.zeros(len(f_),bool); u_[un]=True; kp&=u_; li_=(z['e'].max(1)>0) if 'e' in z.files and len(z['e'])==len(f_) else np.zeros(len(f_),bool); li_|=m==3; kp|=li_; nsav+=int((~kp).sum()); f2_=np.where(li_[:,None],f_+len(fi_),f2_); v=np.concatenate([v[fi_],v]); f_=f2_[kp]; c=c[kp]; m=m[kp]
        else: kp=None
        hall_=None; ro=np.radians(e.get('rot',0) or 0); X=v[:,0]*np.cos(ro)-v[:,1]*np.sin(ro)+x; Y=v[:,0]*np.sin(ro)+v[:,1]*np.cos(ro)+y; zb=0. if str(e.get('zref','')).startswith(('abs','msl')) else e.get('z0'); zb=float(max(zat(x,y)[0],0)) if zb is None else zb; LMW.append((e['slug'],x,y,zb,ro)) if e['slug'] in landmark_walls.W and np.hypot(x-C[0],y-C[1])<400 else None
        P=np.stack([X,Y,v[:,2]+zb],1); t=P[f_]
        if any(e['slug']==e_['slug'] for e_ in VT_): c=np.array(c); c[TDK.add(t,c)]=(102,103,106)
        PODB.append((e['slug'],X.min(),Y.min(),X.max(),Y.max(),zb)) if e['slug'].startswith('mo_') and 'bridge' not in e['slug'] else None
        if 'lamps' in z.files and len(z['lamps']): q_=z['lamps'].astype(float); MPOST.append(np.c_[q_[:,0]*np.cos(ro)-q_[:,1]*np.sin(ro)+x,q_[:,0]*np.sin(ro)+q_[:,1]*np.cos(ro)+y,q_[:,2]+zb,q_[:,3]*np.cos(ro)-q_[:,4]*np.sin(ro),q_[:,3]*np.sin(ro)+q_[:,4]*np.cos(ro)])
        cl=(c/255.); cl=np.where(cl<=.04045,cl/12.92,((cl+.055)/1.055)**2.4); E_=(z['e'] if kp is None or len(z['e'])!=len(kp) else z['e'][kp]) if 'e' in z.files else np.zeros((0,3)); em=E_.astype('f4') if len(E_)==len(f_) else np.zeros((len(f_),3),'f4'); em[(m==3)&(em.sum(1)==0)]=np.array([.6,.5,.36]); sd=int(e.get('id',0) or 0)*7919%100000+1; tile='tile' in e['slug'] or e.get('kind')=='tile'
        if e['slug']=='hk_hkcec' and em.any(): # light the whole glass front, not single triangles of it, and the shell roof softly (levels by rule)
            nq=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); aq=np.linalg.norm(nq,axis=1); nq/=np.maximum(aq,1e-9)[:,None]; ce_=t.mean(1); le=em.max(1)>0; ve=np.abs(nq[:,2])<.35
            from scipy.spatial import cKDTree
            pt_=t[le].reshape(-1,3); fe_=np.repeat(np.nonzero(le)[0],3); dq,jq=cKDTree(pt_).query(t.reshape(-1,3),distance_upper_bound=.6); dq=dq.reshape(-1,3); jq=jq.reshape(-1,3); hit=np.isfinite(dq); near2=hit.sum(1)>=2; ref=fe_[np.where(hit.any(1),jq[np.arange(len(t)),np.where(hit,dq,9e9).argmin(1)],0)]; fill=~le&ve&near2&((nq*nq[ref]).sum(1)>.90); em[fill]=em[ref[fill]]; roof_=~le&(nq[:,2]>.2)&(ce_[:,2]>22)&(aq>0); em[roof_]=np.array([.030,.026,.021]); hall_=(le|fill)&ve
            for _ in range(3): # long panes that touch the lit front with one corner only
                ih_=np.nonzero(hall_)[0]; dh_,jh_=cKDTree(t[ih_].reshape(-1,3)).query(t.reshape(-1,3),distance_upper_bound=.6); dh_=dh_.reshape(-1,3); jh_=jh_.reshape(-1,3); bh_=np.where(np.isfinite(dh_),dh_,9e9).argmin(1); an_=np.isfinite(dh_).any(1); rh_=ih_[np.minimum(jh_[np.arange(len(t)),bh_],3*len(ih_)-1)//3]; mo_=~hall_&ve&an_&(aq>40)&((nq*nq[rh_]).sum(1)>.90); hall_|=mo_
                if not mo_.any(): break
            rs_=np.nonzero(roof_&(nq[:,2]>.35))[0]; _,iv_=np.unique(np.round(t[rs_].reshape(-1,3),1),axis=0,return_inverse=True); iv_=iv_.ravel().reshape(-1,3); ed_=np.sort(np.r_[iv_[:,:2],iv_[:,1:],iv_[:,[2,0]]],1); pe_=np.r_[t[rs_][:,:2],t[rs_][:,1:],t[rs_][:,[2,0]]]; _,fi_,cn_=np.unique(ed_,axis=0,return_index=True,return_counts=True); pe_=pe_[fi_[cn_==1]]; pe_=pe_[np.linalg.norm(pe_[:,1]-pe_[:,0],axis=1)>1.5]; up_=np.array([0,0,.55])   # light line along the open edge of the shell roof
            if len(pe_) and V.get('modelgain',{}).get('hk_hkcec',1)>.5: add(np.r_[np.stack([pe_[:,0],pe_[:,1],pe_[:,1]+up_],1),np.stack([pe_[:,0],pe_[:,1]+up_,pe_[:,0]+up_],1)],0,pm((.8,.8,.78),(2.6,2.2,1.6))); log('HKCEC roof edge lights',len(pe_),'edges')
            if len(pe_): dr_=cKDTree(np.concatenate([pe_[:,0]*(1-u__)+pe_[:,1]*u__ for u__ in(0,.25,.5,.75,1)])).query(ce_[roof_])[0]; em[roof_]=np.array([.085,.070,.050])*(np.exp(-dr_/5.)+.05)[:,None]      # shells: a graze of light along the rim only
            em[hall_]=np.array([1.,.70,.40])*.62; log('HKCEC filled',int(fill.sum()),'roof',int(roof_.sum()),'hall glass',int(hall_.sum()),int((le|fill).sum()))
        if e.get('kind')=='bridge': q_=np.hypot(*(t.mean(1)[:,:2]-C).T)<2600; DKT.append(t[q_]) if q_.any() else None; DKM.append(t[q_]) if q_.any() and not e['slug'].startswith('hk_') and 'footbridge' not in e['slug'] else None
        if e.get('kind')=='bridge' and not e['slug'].startswith('hk_') and not any(k_ in e['slug'] for k_ in('footbridge','haixin_bridge','rainbow')): # the deck beside the carriageway is concrete, not white metal: level faces of the colour that covers the largest area
            n_=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); a_=np.linalg.norm(n_,axis=1); u_=(n_[:,2]>.9*np.maximum(a_,1e-9))&(np.asarray(m)==2)
            if u_.any(): k_=np.asarray(c).astype(int)@(65536,256,1); v_,i_=np.unique(k_[u_],return_inverse=True); q_=u_&(k_==v_[np.bincount(i_.ravel(),a_[u_]).argmax()]); m=np.asarray(m).copy(); m[q_]=0; cl=cl.copy(); cl[q_]=(.36,.355,.33); em=np.array(em); em[q_]=0
        if e['slug']=='gz_haixinsha': # the two mapped masts by the island stand without the boxes that the model puts on them
            z_=t[...,2]-zb; q_=(np.abs(np.asarray(c).astype(int)-(0xc9,0xcd,0xce)).max(1)<2)&(z_.min(1)>35.5)&(z_.max(1)<43.5); t=t.copy(); t[q_]=t[q_][:,:1]
        if e.get('kind')=='bridge': m=np.where((m==6)|(m==7),0,m); sd=0; hv_=v[:,2]>max(v[:,2].max()*.6,55.); TWR.append(np.c_[P[hv_][:,:2]] if hv_.any() else np.zeros((0,2)))   # structures have no rooms
        if e['slug']=='sz_pingan': # ribs as matt light stone instead of bare metal that mirrors the sky; pale tip; glass a little deeper, so that the ribs read
            m=np.asarray(m).copy(); ch_=np.asarray(c).astype(int); nr_=lambda h: (np.abs(ch_-np.array([int(h[i:i+2],16) for i in(0,2,4)]))<=4).all(1); cl=cl.copy(); q_=nr_('d6d2c8')|nr_('e3e0d8')|nr_('cfd4d6'); m[q_]=0; cl[q_]=np.array([.80,.78,.73]); q_=nr_('c9cdcf')|nr_('d9dcdd'); m[q_]=0; cl[q_]=np.array([.50,.52,.53]); q_=(t[...,2].mean(1)-zb>556)&(m!=1); cl[q_]=np.array([.84,.85,.85]); cl[m==1]*=.62
        if e['slug'].startswith('sz_') and len(em)==len(f_): em,q_=model_light.relight(e['slug'],P,f_,np.asarray(c),np.asarray(m),em.astype(float)); BRL.append(q_); em=em.astype('f4')
        if e['slug']=='sz_convention_center': # halls behind the glass front with bays and columns, dimmer than one even sheet; the long upper storeys stay in weak light
            n_=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); q_=(np.asarray(m)==1)&(np.abs(n_[:,2])<=.4*np.maximum(np.linalg.norm(n_,axis=1),1e-9)); z_=t.mean(1)[:,2]-zb; em=np.array(em); hall_=q_&(z_<30); em[hall_]=np.array([1.,.88,.70])*.26; em[q_&~hall_]*=.22; u_=(np.asarray(m)==1)&(np.abs(n_[:,2])>.7*np.linalg.norm(n_,axis=1)); m=np.asarray(m).copy(); m[u_]=2; em[u_]=0; cl=np.asarray(cl).copy(); cl[u_]=cl[u_].mean(0); log('halls of the convention centre',int(hall_.sum()),int((q_&~hall_).sum()))
        if e['slug'] in bridge_light.BR: em,q_=bridge_light.relight(e['slug'],P,f_,np.asarray(m),z['ti'] if 'ti' in z.files and len(z['ti'])==len(f_) else np.full(len(f_),-1),em.astype(float),zat); BRL.append(q_); em=em.astype('f4'); m=np.where(m==2,0,m)   # cables are painted, not bare metal
        mg_=V.get('modelgain',{}); em=em*mg_.get(e['slug'],mg_.get('*',1.)) if (e['slug'].startswith(('hk_','sz_')) or e['slug'] in mg_) and not tile and not e['slug'].startswith('mo_') else em   # drawn light of the landmark models, by view
        if e['slug'].startswith('mo_') and em.any() and 'bridge' not in e['slug']: # the Macau models carry floodlight for the map, five to eight times that of the other landmarks: same scale here, thin bright lines keep a share (level by rule)
            l_=np.maximum(em@np.array([.2126,.7152,.0722]),1e-6); em=(em*(mg_.get(e['slug'],{'mo_grand_lisboa':.14,'mo_hotel_lisboa':.12}.get(e['slug'],.085))*l_**-.15)[:,None]).astype('f4'); z_=np.maximum(t.mean(1)[:,2]-zb,0); em*=(np.where(l_<2.,.55+.9*np.exp(-z_/38.),1.)*(1.08-.22*np.abs(((z_/7.3)%1)-.5)))[:,None]; em*=np.where((z_<48)&(l_<2.)&(np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)>90),.5,1.)[:,None]; l_=em@np.array([.2126,.7152,.0722]); n_=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); n_=n_/np.maximum(np.linalg.norm(n_,axis=1),1e-9)[:,None]; em*=np.where(l_<2.,.55+.60*np.abs(n_@np.array([.62,-.74,-.25])),1.)[:,None]; l_=em@np.array([.2126,.7152,.0722]); g_=.06 if 'lisboa' in e['slug'] and 'palace' not in e['slug'] else .28; em=(em*(1-g_)+l_[:,None]*np.array([1.06,1.,.86])*g_).astype('f4'); n_=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); q_=(np.abs(n_[:,2])>.95*np.linalg.norm(n_,axis=1))&(n_[:,2]>0)&(np.linalg.norm(n_,axis=1)/2>12)&(em[:,2]<=em[:,0]*1.05); em[q_]=0   # flat roofs are dark, pools keep their light
            if e['slug']=='mo_grand_lisboa': em*=np.array([1.12,.90,.70],'f4')     # deep gold: the tone curve pulls bright yellow towards cream
            if e['slug']=='mo_wynn_macau': em[(np.maximum(t.mean(1)[:,2]-zb,0)<48)&(np.linalg.norm(n_,axis=1)/2>150)]*=.22     # wide plain walls of the podium
            if e['slug']!='mo_grand_lisboa': # one light per wall and per window: the light belongs to single triangles, which showed as slanted patches
                from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
                n_=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); a_=np.linalg.norm(n_,axis=1); n_=n_/np.maximum(a_,1e-9)[:,None]; _,iv_=np.unique(np.round(t.reshape(-1,3)*100).astype(np.int64),axis=0,return_inverse=True); iv_=iv_.ravel().reshape(-1,3); ed_=np.sort(np.concatenate([iv_[:,[0,1]],iv_[:,[1,2]],iv_[:,[2,0]]]),1); ow_=np.tile(np.arange(len(t)),3); od_=np.lexsort((ed_[:,1],ed_[:,0])); ed_,ow_=ed_[od_],ow_[od_]
                k_=(ed_[1:]==ed_[:-1]).all(1); i_,j_=ow_[:-1][k_],ow_[1:][k_]; ck_=np.asarray(c).astype(int)@(65536,256,1)+np.asarray(m).astype(int)*2**24; k_=(ck_[i_]==ck_[j_])&((n_[i_]*n_[j_]).sum(1)>.999); _,lb_=connected_components(coo_matrix((np.ones(int(k_.sum())),(i_[k_],j_[k_])),shape=(len(t),len(t))),directed=False); w_=np.bincount(lb_,a_)+1e-9; em=np.stack([np.bincount(lb_,a_*em[:,q_])/w_ for q_ in range(3)],1)[lb_].astype('f4')
            if e['slug']=='mo_parisian': # lattice tower lit by projectors inside its legs and on its platforms: inner faces bright, outer faces dark, fading above each platform
                c0_=np.asarray(c).astype(int); w_=np.zeros(len(t),bool)
                for h_x in((143,122,85),(179,154,108),(192,168,120),(201,178,131),(164,140,96)): w_|=np.abs(c0_-np.array(h_x)).max(1)<4
                w_&=np.asarray(m)==2; i_=np.nonzero(w_)[0]; g_=t[i_].mean(1)-np.array([x,y,zb]); nl_=n_[i_]/np.maximum(np.linalg.norm(n_[i_],axis=1),1e-9)[:,None]; lo_=g_[:,2]<66.
                f4_=g_[lo_&(g_[:,2]<20)]; a4_=np.angle(np.mean(np.exp(4j*np.arctan2(f4_[:,1],f4_[:,0]))))/4; qd_=np.floor((np.arctan2(g_[:,1],g_[:,0])-a4_)/(np.pi/2)+.5).astype(int)%4; kb_=np.where(lo_,(g_[:,2]//5).astype(int)*4+qd_,-1); ax_=np.zeros((len(i_),3)); ax_[:,2]=g_[:,2]-3.5
                for k_ in np.unique(kb_[lo_]): j_=kb_==k_; ax_[j_,:2]=(g_[j_,:2].min(0)+g_[j_,:2].max(0))/2
                dv_=ax_-g_; dv_/=np.maximum(np.linalg.norm(dv_,axis=1),1e-9)[:,None]; zz_=g_[:,2]; pf_=np.array([0.,28.,57.,135.]); z1_=zz_-pf_[(np.searchsorted(pf_,zz_,'right')-1).clip(0)]
                f_l=(.05+1.0*np.maximum((nl_*dv_).sum(1),0)**1.6)*(.30+1.05*np.exp(-z1_/9.)); f_l*=np.where(np.abs(nl_[:,2])>.9,.45,1.); em[i_]=(np.array([1.,.60,.24])*(.50*f_l)[:,None]).astype('f4'); log('lattice tower lit from inside',len(i_),round(float(a4_),2))
        if e['slug']=='hk_m_plus': # body round the light wall: faint light of the park and the streets on the podium, a trace on walls and roof edges, so that the wall does not float
            z_=t.mean(1)[:,2]-zb; n_=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); u_=n_[:,2]>.7*np.maximum(np.linalg.norm(n_,axis=1),1e-9); v_=np.where(u_,.0045,.0085); em=(v_[:,None]*np.array([1.,.93,.82])).astype('f4')
            if 'ti' in z.files and len(z['ti'])==len(t): # rooms are lit only where the official photograph shows glass: the two storeys below the podium and the set-back storey on the terrace
                nl_=np.maximum(np.linalg.norm(n_,axis=1),1e-9); o_=np.degrees(np.arctan2(n_[:,1],n_[:,0])); w_=(z['ti']>=0)&(np.abs(n_[:,2])<.3*nl_); ce_=t.mean(1)-np.array([x,y,zb]); q_=np.zeros(len(t),bool)
                for az_,z0_,z1_,u0_,u1_ in((-86,.3,7.2,-62,57),(-86,7.3,14,-8,5.5),(-86,7.3,14,16,38),(-176,7.3,14,36,70),(94,7.3,14,-8.5,18)): r_=np.radians(az_); u_=ce_[:,0]*-np.sin(r_)+ce_[:,1]*np.cos(r_); q_|=w_&(np.abs((o_-az_+180)%360-180)<7)&(z_>z0_)&(z_<z1_)&(u_>u0_)&(u_<u1_)
                em[q_]=np.array([1.,.86,.66])*.11; v_=ce_[:,:2]@np.array([np.cos(np.radians(-86)),np.sin(np.radians(-86))]); q_=w_&(z_>27.)&(z_<29.4)&(v_>22)&(v_<37.5); em[q_]=np.array([1.,.88,.70])*.045
            WJ=json.load(open(A+'/data/tex/hk_m_plus_wall.json')); i_=Image.open(A+'/data/tex/hk_m_plus_wall.png').convert('RGB'); i_=i_.resize((i_.width//2,i_.height//2),Image.BOX); pl_=V.get('lwall_plain'); i_=Image.new('RGB',(8,8),tuple(int(round(255*(1.055*(c_/max(pl_))**(1/2.4)-.055))) for c_ in pl_)) if pl_ else i_; open(OUT+'/lwall.bin','wb').write(i_.tobytes()); a_=np.array(WJ['p0'][:2]); b_=np.array(WJ['p1'][:2]); u_=b_-a_; k_=u_/np.linalg.norm(u_)
            LWALL.update(file='lwall.bin',w=i_.width,hh=i_.height,p=[float(a_[0]+x),float(a_[1]+y),float(WJ['p0'][2]+zb)],u=[float(q) for q in u_],n=[float(k_[1]),float(-k_[0])],h=float(WJ['top']-WJ['p0'][2]),e=float(max(pl_) if pl_ else WJ['nits']/60.),day=float(V.get('lwall_day',.36)),pitch=float(WJ['pitch'])); log('light wall in the louvres of M+')     # drawn on the faces of the model itself
        if V.get('plantdark') and em.any(): # no light on roof plant and on the arches of the Children's Palace, library brighter at the foot (view key plantdark)
            z_=t.mean(1)[:,2]-zb; c_=np.asarray(c).astype(int); em=np.array(em)
            if e['slug']=='gz_gtland_summer': em[(z_>160.)&(c_.max(1)<230)]=0
            if e['slug']=='gz_childrens_palace': q_=em.max(1)>.2; em[q_]=0
            if e['slug']=='gz_library': em*=(.55+.75*np.exp(-np.maximum(z_,0)/14.))[:,None]
        if e['slug']=='gz_haixinsha' and em.any(): # sails: floodlight from the foot and from one side in place of an even glow, so that curve and seams show (finer division: src/views/haixinsha_fine.py); grandstand roof dimmer (levels by rule)
            n_=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); n_=n_/np.maximum(np.linalg.norm(n_,axis=1),1e-9)[:,None]; w_=np.abs(n_@np.array([.55,-.83,0.])); z_=np.maximum(t.mean(1)[:,2]-zb,0); em=np.array(em); s_=np.abs(np.asarray(c).astype(int)-[238,241,241]).max(1)<2; q_=(em.max(1)>.8)&~s_; em[q_]*=.07; q_=np.abs(np.asarray(c).astype(int)-[223,227,228]).max(1)<2; em[q_]=np.array([1.,.96,.90])*(.055*(.25+1.1*np.exp(-z_[q_]/20.)))[:,None]*(em[q_].max(1)>0)[:,None]
            em[s_]=np.array([1.,.96,.90])*(.55*(.010+.125*w_[s_]**2)*(.35+1.1*np.exp(-z_[s_]/24.)))[:,None]     # weak and neutral, no source
            q_=np.zeros(len(em),bool)
            for h_ in([69,121,166],[79,134,181],[217,220,220],[230,230,226]): q_|=np.abs(np.asarray(c).astype(int)-h_).max(1)<3
            em[q_]=0     # seats and gangways carry no light of their own
            q_=np.abs(np.asarray(c).astype(int)-[236,238,237]).max(1)<2; em[q_]=np.array([1.,.95,.87])*(.014+.012*np.abs(n_[q_][:,2:])); q_=np.abs(np.asarray(c).astype(int)-[201,207,209]).max(1)<2; em[q_]=np.array([1.,.93,.80])*.062     # the light sits under the roof: its top stays dim, its underside lights the seats
        if e['slug'] in landmark_walls.W: n_=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); em=np.where((np.abs(n_[:,2])<.3*np.maximum(np.linalg.norm(n_,axis=1),1e-9))[:,None],np.array([.0125,.0113,.0098]),0).astype('f4')     # walls in the stray light of the street: even, no steps between triangles
        if e['slug']=='hk_standard_chartered': em=np.asarray(em).astype('f4').copy(); em[t[...,2].min(1)>177.]=np.array([.25,.23,.21])*.12     # roof box: one even, dim light over the whole panel
        if tile and (m==7).any(): # dark walls of the official meshes are glass only where no homes stand: in homes the wall gets windows of flats and the paint of its building
            q_=np.nonzero(m==7)[0]; h_o=homes_at(t[q_]); k_=h_o>=0; m=np.asarray(m).copy(); m[q_[k_]]=6; cl=cl.copy(); cl[q_[k_]]=HWC[h_o[k_]%len(HWC)]*np.where((h_o[k_]*7919%97)/97.<.50,.70+.30*((h_o[k_]*104729%89)/89.),.20+.25*((h_o[k_]*104729%89)/89.))[:,None]; NHOME[0]+=int(k_.sum())
        for a_ in V.get('dark_at',()): # buildings seen without light: plain dark walls
            if tile: q_=np.hypot(*(t.mean(1)[:,:2]+O[:2]-np.array(ll2xy(*a_[:2]))).T)<a_[2]; m=np.where(q_&((m==6)|(m==7)),0,m); cl=np.where(q_[:,None],np.minimum(cl,.10),cl); em=np.where(q_[:,None],0,em).astype('f4')
        if tile: # wall tone of single buildings whose official photographs were taken in blue shade: only the bluish faces, middle, reach in metres, paint (q 3)
            for lo_,la_,r_,rg_ in WALLTONE: q_=(np.hypot(*(t.mean(1)[:,:2]+O[:2]-np.array(ll2xy(lo_,la_))).T)<r_)&(m==6)&(cl[:,2]>1.2*cl[:,:2].max(1)); cl=np.where(q_[:,None],np.array(rg_),cl)
        if tile and V.get('onewall') and d<V['onewall']+200: # one house, one paint from the pavement to the roof
            q_=np.nonzero((m==6)&(np.hypot(*(t.mean(1)[:,:2]-C).T)<V['onewall']))[0]
            if len(q_):
                h_o=homes_at(t[q_],True); ar_=np.linalg.norm(np.cross(t[q_][:,1]-t[q_][:,0],t[q_][:,2]-t[q_][:,0]),axis=1); cl=cl.copy()
                # outlines that stand on each other in one flat wall (podium and tower) are one house
                nq=np.cross(t[q_][:,1]-t[q_][:,0],t[q_][:,2]-t[q_][:,0]); nq/=np.maximum(np.linalg.norm(nq,axis=1),1e-9)[:,None]; k_=(np.abs(nq[:,2])<.2)&(h_o>=0); IV={}
                for i_ in np.flatnonzero(k_):
                    an=np.arctan2(nq[i_,1],nq[i_,0]); ca,sa=np.cos(np.round(np.degrees(an)/3)*np.radians(3)),np.sin(np.round(np.degrees(an)/3)*np.radians(3)); w_=t[q_[i_]].astype(float); al=-w_[:,0]*sa+w_[:,1]*ca; of=(w_[:,0]*nq[i_,0]+w_[:,1]*nq[i_,1]).mean(); e_=IV.setdefault((int(np.round(np.degrees(an)/3))%120,int(np.round(of/.7))),{}).setdefault(int(h_o[i_]),[9e9,-9e9]); e_[0]=min(e_[0],al.min()); e_[1]=max(e_[1],al.max())
                UN={}
                def root(b):
                    while UN.get(b,b)!=b: b=UN[b]
                    return b
                for e_ in IV.values():
                    l_=list(e_.items())
                    for i_ in range(len(l_)):
                        for j_ in range(i_): (a_,(a0,a1)),(b_,(b0,b1))=l_[i_],l_[j_]; (min(a1,b1)-max(a0,b0)>.6*max(min(a1-a0,b1-b0),2.)) and UN.__setitem__(root(a_),root(b_))
                h_o=np.array([root(b) if b>=0 else -1 for b in h_o.tolist()])
                for b_ in np.unique(h_o[h_o>=0]): j_=h_o==b_; c_=cl[q_[j_]]; o_=np.argsort(c_.sum(1)); w_=np.cumsum(ar_[j_][o_]); cl[q_[j_]]=c_[o_[min(np.searchsorted(w_,w_[-1]/2),len(o_)-1)]]
        conv_=np.zeros(len(t),bool); pla_=conv_.copy(); pc_=float(V.get('photocoarse',3.))
        if pc_ and 'ti' in z.files and d<(900 if tile else 700):
            ti0_=z['ti'].astype(int); ti0_=ti0_ if kp is None or len(ti0_)!=len(kp) else ti0_[kp]; dq_=np.hypot(*(t.mean(1)[:,:2]-C).T)
            q_=np.nonzero((ti0_>=0)&(dq_<(900 if tile else 600)))[0] if len(ti0_)==len(f_) else np.zeros(0,int)
            if len(q_):
                uv_=z['uv'].reshape(-1,3,2); uv_=(uv_ if kp is None or len(uv_)!=len(kp) else uv_[kp])[q_]; nq_=np.cross(t[q_][:,1]-t[q_][:,0],t[q_][:,2]-t[q_][:,0]); a2_=np.maximum(np.linalg.norm(nq_,axis=1),1e-6); up_=np.abs(nq_[:,2])<.3*a2_
                ua_=np.abs((uv_[:,1,0]-uv_[:,0,0])*(uv_[:,2,1]-uv_[:,0,1])-(uv_[:,2,0]-uv_[:,0,0])*(uv_[:,1,1]-uv_[:,0,1])); den_=np.zeros(len(q_)); col_=np.zeros((len(q_),3)); w3_=np.array([[1,1,1],[4,1,1],[1,4,1],[1,1,4]],float); w3_/=w3_.sum(1,keepdims=True)
                for k_ in np.unique(ti0_[q_]):
                    jp=(D+"views_models/" if ip=='views' else MD)+f"{e['slug']}_t{k_}.jpg"; s_=ti0_[q_]==k_
                    if not os.path.exists(jp): continue
                    im=Image.open(jp); den_[s_]=np.sqrt(ua_[s_]*im.width*im.height/a2_[s_]); im.draft('RGB',(im.width//4,im.height//4)); I_=np.asarray(im.convert('RGB')); h_,w_=I_.shape[:2]; o_=np.einsum('kj,njc->nkc',w3_,uv_[s_])%1.; g_=curtain.lin(I_[(o_[...,1]*h_).astype(int).clip(0,h_-1),(o_[...,0]*w_).astype(int).clip(0,w_-1)].astype(float)); col_[s_]=np.take_along_axis(g_,g_.sum(2).argsort(1)[:,2][:,None,None].repeat(3,2),1)[:,0]; del I_,im
                soft_=up_&(e['slug'] in landmark_walls.W)|up_&(den_*np.maximum(dq_[q_],5.)*pix*W_/max(W_,7680)<1/(pc_ if tile else 2*pc_)); wt_=a2_*up_
                if e['slug']=='hk_m_plus': soft_[:]=False      # always the official surface
                if tile: h_o=homes_at(t[q_],True)
                else: az_=np.round(np.degrees(np.arctan2(nq_[:,1],nq_[:,0]))/10)*10; r_=np.radians(az_); h_o=np.unique(np.c_[az_%360,np.round((t[q_].mean(1)[:,0]*np.cos(r_)+t[q_].mean(1)[:,1]*np.sin(r_))/1.5)],axis=0,return_inverse=True)[1].ravel()   # landmark: one colour per wall
                for b_ in np.unique(h_o[soft_]):
                    j_=(h_o==b_)&up_&(b_>=0)|soft_&(h_o==b_)
                    pp_=False
                    if tile and (wt_[j_].sum()<80 or b_>=0 and wt_[soft_&(h_o==b_)].sum()<.5*wt_[j_].sum()): j_=soft_&(h_o==b_); pp_=True      # a few soft pieces beside sharp ones, stair heads, roof boxes: wall without windows
                    o_=np.nonzero(j_)[0]; o_=o_[np.argsort(col_[o_].sum(1))]; w_=np.cumsum(wt_[o_]); c_=col_[o_[min(np.searchsorted(w_,w_[-1]*.62),len(o_)-1)]]; cl=cl.copy() if not conv_.any() else cl; cl[q_[j_]]=np.clip(c_*1.1,.05,.75); conv_[q_[j_]]=True; pla_[q_[j_]]=pp_
                if conv_.any():
                    gz0_=curtain.curtain(p,z,x+O[0],y+O[1],ro); gz0_=gz0_ if kp is None else gz0_[kp]; m=np.asarray(m).copy(); m[conv_]=np.where((gz0_[conv_]>127)&~pla_[conv_],7,6); log('soft photographs near the camera drawn as modelled walls',int(conv_.sum()),'faces')
        if e['slug'] in landmark_walls.W: cl=np.asarray(cl).copy(); cl[t.mean(1)[:,2]-zb<8.5]=np.array([.36,.355,.34])*.8     # plain cladding of the lowest storeys, same tone on both halves of a wall
        if tile or conv_.any(): # no lit rooms behind narrow sides of recesses, fins and low roof boxes
            q_=np.nonzero((np.asarray(m)==7)&(np.hypot(*(t.mean(1)[:,:2]-C).T)<600)&(tile|conv_))[0]
            if len(q_): q_=slivers.find(t,q_,zat(t[q_].mean(1)[:,0],t[q_].mean(1)[:,1]))
            if len(q_): m=np.asarray(m).copy(); m[q_]=0; cl=cl.copy(); cl[q_]=np.clip(cl[q_]*.5,.03,.12); NSL[0]+=len(q_)
        if tile and d<1500+120: q_=np.nonzero(np.hypot(*(t.mean(1)[:,:2]-C).T)<1500)[0]; m,cl,n_=halves.same(t,m,cl,q_); NQU[0]+=n_   # glass and windows never meet along the diagonal of a wall
        if e['slug']=='hk_m_plus': m=np.zeros_like(np.asarray(m)); sd=0     # glazed terracotta louvres and concrete: no rooms, no storeys, neither by day nor by night
        kind=np.where((m==6)|(m==7)|((m==1)&(not tile)),6,0); mm=m.astype(int); 
        if tile: # painted walls of the official meshes: weathered, so never fully saturated
            v_=cl.max(1); sa=np.where(v_>0,(v_-cl.min(1))/np.maximum(v_,1e-6),0); f__=np.where((kind==6)&(sa>.42),.42/np.maximum(sa,1e-6),1.); cl=v_[:,None]-(v_[:,None]-cl)*f__[:,None]
        if d<700+120: nx_=np.hypot(*(t.mean(1)[:,:2]-C).T)<330; XA.append(t[nx_]) if nx_.any() else None   # walls near the camera, for signs that would cut them
        if hall_ is not None: kind[hall_]=0; mm[hall_]=10; conv_=conv_|hall_
        ma_=np.zeros(len(t),bool)
        if tile and len(t): # slender masts on official roofs: matt grey steel, not a white photo texture. A mast is a closed prism, a narrow strip of wall is open
            lo_,hi_=t.min(1),t.max(1); q_=np.nonzero((np.hypot(*(hi_-lo_)[:,:2].T)<.6)&(hi_[:,2]-lo_[:,2]>4.))[0]
            if len(q_)>5:
                from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; from scipy.spatial import cKDTree
                pr_=cKDTree(np.c_[t[q_].mean(1)[:,:2],hi_[q_][:,2]]).query_pairs(.5,output_type='ndarray'); lb_=connected_components(coo_matrix((np.ones(len(pr_)),(pr_[:,0],pr_[:,1])),(len(q_),)*2),directed=False)[1]; nv_=np.cross(t[q_][:,1]-t[q_][:,0],t[q_][:,2]-t[q_][:,0]); av_=np.linalg.norm(nv_,axis=1)
                for g_ in np.unique(lb_):
                    j_=lb_==g_; e_=t[q_[j_]].reshape(-1,3); w_=np.ptp(e_[:,:2],axis=0).max()
                    if j_.sum()>5 and w_<.9 and np.linalg.norm(nv_[j_].sum(0))<.12*av_[j_].sum(): ma_[q_[j_]]=True
                if ma_.any(): cl=cl.copy(); cl[ma_]=np.array([.20,.21,.22]); kind[ma_]=0; NMAST[0]+=1
        tix_=z['ti'] if 'ti' in z.files else np.zeros(0); dw_=(kind==6)|((tix_ if kp is None or len(tix_)!=len(kp) else tix_[kp])>=0 if len(tix_)>=len(f_) else False)
        if dw_.any(): wd_=walldir.code(p,z['v'],z['f']).astype(int); wd_=wd_ if kp is None else wd_[kp]; mm=mm+np.where(dw_&(wd_>0),(1+(np.round((wd_-1)/8+np.degrees(ro)).astype(int)%360))<<20,0)   # common direction of a flat wall, for the window grid
        if dw_.any() and d<700 and 'tile' in e['slug'] and V.get('bays',1): # curved corners: one window per bay
            bb_,bt_=walldir.bays(p,z['v'],z['f']); bb_=bb_ if kp is None else bb_[kp]; dq_=np.hypot(*(t.mean(1)[:,:2]-C).T); j_=(bb_>1)&(m==6)&(dq_<float(V.get('bayrange',340)))
            i_=(bb_==1)&(m==6)&(dq_<600); mm[i_]=(mm[i_]&0xfffff)|(400<<20)     # notches: plain
            if j_.any():
                u_,i_=np.unique(bb_[j_],return_inverse=True); i_=i_.ravel(); q_=bt_[u_-1]; dn_=np.full(len(u_),9e9); np.minimum.at(dn_,i_,dq_[j_]); rk_=np.empty(len(u_),int); rk_[np.argsort(dn_)]=np.arange(len(u_)); fr_=3680-len(BAYS); ok_=rk_[i_]<fr_; jj_=np.nonzero(j_)[0][ok_]
                cr_,sr_=np.cos(ro),np.sin(ro); mm[jj_]=(mm[jj_]&0xfffff)|((400+len(BAYS)+rk_[i_][ok_])<<20); BAYS+=[[float(a) for a in w_] for w_ in np.c_[q_[:,0]*cr_-q_[:,1]*sr_+x,q_[:,0]*sr_+q_[:,1]*cr_+y,q_[:,2]*cr_-q_[:,3]*sr_,q_[:,2]*sr_+q_[:,3]*cr_,q_[:,4],q_[:,5]*cr_-q_[:,6]*sr_+x,q_[:,5]*sr_+q_[:,6]*cr_+y,q_[:,7]][np.argsort(dn_)][:max(fr_,0)]]
        if dw_.any() and d<700 and 'tile' in e['slug'] and V.get('bays',1) and len(BAYS)<3600:
            wd_f_=wd_; tm_=t.mean(1); dq_=np.hypot(*(tm_[:,:2]-C).T); co_=mm>>20; j_=np.nonzero((m==6)&(co_>0)&(co_<400)&(dq_<float(V.get('wallrange',260))))[0]
            if len(j_):
                g_=t[j_]; nq_=np.cross(g_[:,1]-g_[:,0],g_[:,2]-g_[:,0]); an_=np.radians((wd_f_[j_].astype(float)-1)/8+np.degrees(ro)); ky_=wd_f_[j_].astype(np.int64)*2**33+np.broadcast_to(np.asarray(sd),(len(mm),))[j_].astype(np.int64)%2**32; nx_=np.c_[np.cos(an_),np.sin(an_)]; of_=(tm_[j_][:,:2]*nx_).sum(1); al_=np.einsum('ijk,ik->ij',g_[:,:,:2],np.c_[-nx_[:,1],nx_[:,0]]); a0_,a1_=al_.min(1),al_.max(1); fw__=(nq_[:,:2]*nx_).sum(1)>0
                lab_=np.zeros(len(j_),int); o_=np.lexsort((of_,ky_,fw__)); br_=(np.diff(of_[o_])>.12)|(np.diff(ky_[o_])!=0)|(np.diff(fw__[o_].astype(int))!=0); lab_[o_]=np.r_[0,np.cumsum(br_)]
                o_=np.lexsort((a0_,lab_)); l2_=np.zeros(len(j_),int); hi_=-9e9; cu_=-1; k2_=-1
                for i_ in o_:
                    if lab_[i_]!=cu_ or a0_[i_]>hi_+.1: k2_+=1; hi_=-9e9; cu_=lab_[i_]
                    l2_[i_]=k2_; hi_=max(hi_,a1_[i_])
                nw_=k2_+1; lo_,hi2_,dn_,ofm_,cn2_=np.full(nw_,9e9),np.full(nw_,-9e9),np.full(nw_,9e9),np.zeros(nw_),np.bincount(l2_,minlength=nw_); np.minimum.at(lo_,l2_,a0_); np.maximum.at(hi2_,l2_,a1_); np.minimum.at(dn_,l2_,dq_[j_]); np.add.at(ofm_,l2_,of_); ofm_/=cn2_; nn_=np.zeros((nw_,2)); nn_[l2_]=nx_; wl_=hi2_-lo_
                dn_=np.where((wl_>1.5)&(wl_<200),dn_,9e8); rk_=np.empty(nw_,int); so_=np.argsort(dn_); rk_[so_]=np.arange(nw_); nu_=min(int((dn_<9e8).sum()),3690-len(BAYS)); ok_=rk_[l2_]<nu_; jj_=j_[ok_]; mm[jj_]=(mm[jj_]&0xfffff)|((400+len(BAYS)+rk_[l2_[ok_]])<<20)
                mi_=(lo_+hi2_)/2; pp_=nn_*ofm_[:,None]+np.c_[-nn_[:,1],nn_[:,0]]*mi_[:,None]; BAYS+=[[float(a) for a in q_] for q_ in np.c_[pp_,nn_,-wl_,np.zeros((nw_,3))][so_[:nu_]]]; log('flat walls with whole windows',nu_,'of',nw_)
        if e['slug'] in HOTELS and d<1800 and (kind==6).any() and len(BAYS)<3500: # hotel towers: one room for each bay between two fins and each storey of the model
            j_=np.nonzero((kind==6)&(m==1)&(np.ptp(t[:,:,2],axis=1)>1.5))[0]; g_=t[j_]; xy_=np.round(g_[:,:,:2]*20).astype(np.int64); a_=xy_.reshape(-1,3,2); o_=np.lexsort((a_[:,:,1],a_[:,:,0]),axis=1); lo_=np.take_along_axis(a_,o_[:,:1,None],1)[:,0]; hi_=np.take_along_axis(a_,o_[:,-1:,None],1)[:,0]
            ue_,ie_=np.unique(np.c_[lo_,hi_],axis=0,return_inverse=True); ie_=ie_.ravel(); nh_=0
            for u_ in range(len(ue_)):
                s_=np.nonzero(ie_==u_)[0]; A_,B_=ue_[u_][:2]/20.,ue_[u_][2:]/20.; L_=float(np.hypot(*(B_-A_)))
                if L_<1.2 or len(BAYS)>3690: continue
                zl_=np.unique(np.round(g_[s_][:,:,2].min(1),2)); fl_=np.diff(zl_)
                if len(fl_)<9: continue
                f0_=float(np.median(fl_)); nb_=max(1,int(round(L_/HOTELS[e['slug']]))); w_=(B_-A_)/L_; n__=np.array([w_[1],-w_[0]]); jj_=j_[s_]; mm[jj_]=(m[jj_].astype(int)&255)|(min(nb_,60)+2)<<8|(400+len(BAYS))<<20; BAYS.append([float((A_[0]+B_[0])/2),float((A_[1]+B_[1])/2),float(n__[0]),float(n__[1]),L_,float(zl_[0]),f0_,0.]); nh_+=1
            log('hotel walls with one room per bay',e['slug'],nh_)
        if hall_ is not None: mm[hall_]=10
        if conv_.any(): q_=conv_&(m==6)&(pla_|(not tile)); mm[q_]=(mm[q_]&0xfffff)|(400<<20)     # landmark: cladding without windows of its own
        if tile and V.get('onewall') and d<V['onewall']: # one flat wall, one paint: the triangles of a wall can carry different colours
            wi_=mm>>20; j_=np.nonzero(wi_>400)[0]
            if len(j_):
                a_=np.linalg.norm(np.cross(t[j_][:,1]-t[j_][:,0],t[j_][:,2]-t[j_][:,0]),axis=1); o_=np.lexsort((np.asarray(cl)[j_].sum(1),wi_[j_])); w_=wi_[j_][o_]; b_=np.r_[0,np.nonzero(np.diff(w_))[0]+1,len(o_)]; cl=np.asarray(cl).copy()
                for x0_,x1_ in zip(b_[:-1],b_[1:]): q_=j_[o_[x0_:x1_]]; c_=np.cumsum(a_[o_[x0_:x1_]]); cl[q_]=cl[q_[min(np.searchsorted(c_,c_[-1]/2),len(q_)-1)]]
        ut_=np.zeros(len(t),bool); j_=np.nonzero(kind==6)[0]      # ventilation buildings, substations, pumping stations: plain walls with louvres, no rooms
        if len(j_) and e.get('kind')!='bridge': q_=t[j_].mean(1); ut_[j_]=UTIL(q_[:,0]+O[0],q_[:,1]+O[1])>=0
        if ut_.any(): m=np.asarray(m).copy(); m[ut_]=6; mm=np.array(mm); mm[ut_]=6|(400<<20); em=np.array(em); em[ut_]=0; NUT[0]+=int(ut_.sum()); sd=np.where(ut_,9,np.broadcast_to(np.asarray(sd),(len(t),)))
        if tile and len(j_): # theatres without a model of their own: halls, so no storeys with rooms; plain walls
            q_=t[j_].mean(1); ve_=np.zeros(len(t),bool); ve_[j_]=(VENUE(q_[:,0]+O[0],q_[:,1]+O[1])>=0)&~ut_[j_]&(np.asarray(m)[j_]==6)
            if ve_.any(): mm=np.array(mm); mm[ve_]=6|(400<<20); em=np.array(em); em[ve_]=0; NVE[0]+=int(ve_.sum())
        ids=pm.many(cl,em,mm,sd); TI_=(z['ti'] if kp is None or len(z['ti'])!=len(kp) else z['ti'][kp]) if 'ti' in z.files else np.zeros(0); has=len(TI_)==len(f_) and len(f_)>0
        if has:
            ti=np.where(ma_|conv_,-1,TI_.astype(int)); uv=z['uv'].reshape(-1,6); uv=uv if kp is None else uv[kp]; gz_=curtain.curtain(p,z,x+O[0],y+O[1],ro).astype('u4')*(e['slug']!='hk_m_plus'); gz_=gz_ if kp is None else gz_[kp]
            for k in range(ti.max()+1):
                jp=(D+"views_models/" if ip=='views' else MD)+f"{e['slug']}_t{k}.jpg"; s=ti==k
                if not s.any() or not os.path.exists(jp): continue
                a=uv[s]; ta=np.abs((a[:,2]-a[:,0])*(a[:,5]-a[:,1])-(a[:,4]-a[:,0])*(a[:,3]-a[:,1])).sum(); im=Image.open(jp); ga=np.linalg.norm(np.cross(t[s][:,1]-t[s][:,0],t[s][:,2]-t[s][:,0]),axis=1).sum(); den=np.sqrt(ta*im.width*im.height/max(ga,1e-6)); dr=max(1,int(1/(d*pix*.8*den)) if d*pix*.8*den<1 else 1); f2=d*pix*.8*den
                sc=max(1,int(f2)) if f2>1 else 1; q=np.zeros(int(s.sum()),dtype=[('uv','f4',6),('p','u4'),('m','u4')]); q['uv']=a; q['p']=len(tex); q['m']=ids[s]|gz_[s]<<24; tex.append(dict(src=jp,red=sc,w=im.width,h=im.height)); TT.append(q); XT.append(t[s][np.hypot(*(t[s].mean(1)[:,:2]-C).T)<700]); add(t[s],4,ntt+np.arange(len(q))); ntt+=len(q); kind[s]=-1
        if tile and region==1 and (kind==6).any(): # shop fronts in the lowest storey of official building meshes that face a street
            s=np.nonzero((kind==6)&(m==6))[0]; tq=t[s]; zl=tq[...,2].min(1); nn_=np.cross(tq[:,1]-tq[:,0],tq[:,2]-tq[:,0]); nl_=np.maximum(np.linalg.norm(nn_,axis=1),1e-9); nn_/=nl_[:,None]; ce_=tq.mean(1); lowp=tq[np.arange(len(s)),tq[...,2].argmin(1)]; gz=zat(lowp[:,0],lowp[:,1]); k_=(zl<gz+4.2)&(np.abs(nn_[:,2])<.3)&(np.hypot(ce_[:,0]-C[0],ce_[:,1]-C[1])<1500); st__=np.zeros(len(s),bool)
            for q in(3.,7.,11.,15.):
                for p_ in(ce_,lowp): st__|=gcls(p_[:,0]+nn_[:,0]*q,p_[:,1]+nn_[:,1]*q)==2
            k_&=st__; i_=NOSHOP(ce_[:,0]+O[0],ce_[:,1]+O[1]); NOSHOP.note(i_[k_]); k_&=i_<0; s=s[k_]
            if len(s): mm2=mm[s]+(np.round((gz[k_]+50)*2).astype(int)<<8); ids[s]=pm.many(cl[s],em[s],mm2,sd if np.ndim(sd)==0 else np.asarray(sd)[s])
        for k in(0,6):
            s=kind==k
            if k==6 and tile and s.any(): t6,i6=stepped(t[s],ids[s]); add(t6,k,i6)
            else: add(t[s],k,ids[s])
        nlm+=1
log('faces below half a pixel left out',nsav); log('landmarks',nlm,'textures',len(tex),round(sum(t['w']*t['h']/t['red']**2 for t in tex)/1e6),'million pixels')
skipid={lmid[s] for s in have if s in lmid}
# ---------------------------------------------------------------- buildings
BI0=np.load(D+'bld_items.npy',mmap_mode='r'); BT=np.load(D+'bld_tiles.npy'); sel=[]
for ty in range(120):
    for tx in range(143):
        s_,c_=BT[ty,tx]
        if c_ and infr(np.float64(X0+tx*2000+1000-O[0]),np.float64(Y0+ty*2000+1000-O[1]),100.,2200.): sel.append(np.arange(s_,s_+c_))
log('official tiles for the views',[e_['slug'] for e_ in VT_],'footprints replaced',len(VTR)) if VT_ else None
sel=np.unique(np.concatenate(sel)); BI=np.array(BI0[sel])
for f_,k_ in(('h','bld_h'),('cls','bld_cls')): # heights and classes measured for this view (docs/views.md)
    for i_,v_ in V.get(k_,{}).items(): BI[f_][sel==int(i_)]=v_
log('building candidates',len(sel),'dark walls of homes',NHOME[0],'leaning walls drawn as storeys',NSTEP[0]); bx=[np.asarray(BI[k])-O[i%2] for i,k in enumerate(('x0','y0','x1','y1'))]; mx,my=(bx[0]+bx[2])/2,(bx[1]+bx[3])/2; br=np.hypot(bx[2]-bx[0],bx[3]-bx[1])/2; k=infr(mx,my,60.,0.)|infr(mx,my,60.,br); k&=~np.isin(np.asarray(BI['lm']),list(skipid)) if skipid else True; k&=~np.isin(sel,[int(z_['bld']) for z_ in map(np.load,__import__('glob').glob(D+'views_models/cover_*.npz')) if 'whole' in z_]); k&=~np.isin(sel,VTR+list(V.get('dup',()))+(np.load(D+'bld_hide.npy').tolist() if os.path.exists(D+'bld_hide.npy') else []));   # stations drawn whole from the official model
bid=np.nonzero(k)[0]; bd=np.hypot(mx[bid]-C[0],my[bid]-C[1]); bh=np.asarray(BI['h'])[bid]; k=(bh>1.2)&((bd<5000)|(bh>9)|(br[bid]>18)); hide=V.get('hide',[]); bid=bid[k]; bd=bd[k]
if any(len(q) for q in TWR): # footprints of bridge towers are no houses: the bridge model stands there
    from scipy.spatial import cKDTree
    k=(np.asarray(BI['h'])[bid]>55)&(br[bid]<16)&(cKDTree(np.concatenate(TWR)).query(np.c_[mx[bid],my[bid]],distance_upper_bound=9.)[0]<9.); log('bridge towers taken out of the houses',int(k.sum())); bid=bid[~k]; bd=bd[~k]
HIDB=np.zeros(0,np.int64)
if hide:
    k=np.ones(len(bid),bool)
    for a in[a for a in hide if not isinstance(a,str)]: hx_,hy_=ll2xy(a[0],a[1]); k&=~(np.hypot(mx[bid]+O[0]-hx_,my[bid]+O[1]-hy_)<a[2])
    HIDB=np.asarray(sel)[bid[~k]].astype(np.int64); bid=bid[k];bd=bd[k]
B=BI[bid]; bid=sel[bid]; del BI; BR=np.load(D+'bld_rings.npy',mmap_mode='r'); BV=np.load(D+'bld_verts.npy',mmap_mode='r'); del bx,mx,my,br
s0,sc=np.asarray(BR[B['ring0'],0]).astype(np.int64),np.asarray(BR[B['ring0'],1]).astype(np.int64); cen=np.zeros((len(B),2))
RS=[];RC=[];RB=[]
nr=B['nring'].astype(np.int64); rb=np.repeat(np.arange(len(B)),nr); ri=np.repeat(B['ring0'].astype(np.int64),nr)+np.concatenate([np.arange(n) for n in nr]) if len(nr) else np.zeros(0,int); rq=np.asarray(BR[ri]).astype(np.int64); nv=rq[:,1]; vi=np.repeat(rq[:,0],nv)+(np.arange(nv.sum())-np.repeat(np.r_[0,np.cumsum(nv)[:-1]],nv)); vb=np.repeat(rb,nv); PV=np.asarray(BV[vi]).astype('f8')-O; st=np.r_[0,np.cumsum(nv)]; nxt=np.arange(len(vi))+1; nxt[st[1:]-1]=st[:-1]
outer=np.r_[0,np.cumsum(nr)[:-1]]; a,b=PV,PV[nxt]; cr=a[:,0]*b[:,1]-b[:,0]*a[:,1]; isout=np.isin(np.repeat(np.arange(len(rq)),nv),outer); 
o0=PV[st[outer]][vb]; a2,b2=a-o0,b-o0; cr=(a2[:,0]*b2[:,1]-b2[:,0]*a2[:,1])*isout; ar=np.bincount(vb,cr,len(B)); ar=np.where(np.abs(ar)<1e-3,1e-3,ar); cen=np.stack([np.bincount(vb,(a2[:,i]+b2[:,i])*cr,len(B))/(3*ar) for i in(0,1)],1)+PV[st[outer]]
zb=np.maximum(zat(cen[:,0],cen[:,1]),0); vz=zat(PV[:,0],PV[:,1]); zmin=np.minimum(zb,np.full(len(B),1e9)); np.minimum.at(zmin,vb,vz); zmin-=3
cls=B['cls'].astype(int); H=B['h'].astype(float); seed=B['seed']; reg=rasterio.open(D+'region_30.tif').read(1,window=Window(vc,vw,vn,vn),boundless=True,fill_value=0)[((Y1-O[1]-cen[:,1])/30-vw).astype(int).clip(0,vn-1),((cen[:,0]+O[0]-X0)/30-vc).astype(int).clip(0,vn-1)]
def h_(x): x=x.astype(np.uint64)&0xffffffff; x^=x>>np.uint64(16); x=(x*np.uint64(0x7feb352d))&0xffffffff; x^=x>>np.uint64(15); x=(x*np.uint64(0x846ca68b))&0xffffffff; return x^(x>>np.uint64(16))
def rnd(s,k): return (h_(h_(s)+np.uint64(k*2654435761%4294967296))>>np.uint64(8)).astype(float)/16777216.
WR=[0xe4dccb,0xdccfbb,0xd6c6b2,0xe6e2d8,0xcfc8bd,0xd8c0ae,0xc6c1b8,0xdfd2b0,0xc4ccca,0xd3b8a4,0xb9b0a4,0xe9e4da,0xc9a892,0xa8b4b8]; WV=[0xe2dccf,0xd4c6b4,0xc9b6a2,0xe4e2da,0xb9b2a8,0xd0bba6,0xcfcfcb,0xc4a792]; WI=[0xd4d4d0,0xc4c6c4,0xd2cabb,0xb6bfc3,0xc9c2b4,0xdcdcd8]; WO=[0x9db3bd,0xb1c2c8,0x8fa7b5,0xb4bcba,0x9fb0ab,0xc2c8c8,0x879fae,0xcdd0cc]; RG=[0xa9a69e,0x98968f,0xb6b2a9,0x8f918f,0xa39a8c,0x9aa19f,0xb9b5ac,0x968e84]; RV=[0xa8a298,0x9b958b,0xb0a898,0xa28a76,0xa3796a,0xa6a6a0]; RI=[0xb4b9ba,0xa2adb4,0x7d9fb5,0x6a94b0,0xbcbcb6,0xa9acaa,0xb2ad9e,0x87a4b0]; TI=[0xa06a52,0x8f5f4c,0x84786e,0xa8745c]
def pick(p,s,k): P=np.array([hx(c) for c in p]); return P[(rnd(s,k)*len(p)).astype(int)]
cc=np.where(cls==0,np.where(H>60,1,np.where(H>24,2,3)),cls); wc=pick(WR,seed,1)
for q,p in((3,WV),(4,WO),(6,WI),(8,WI),(9,WI)): m=cc==q; wc[m]=pick(p,seed[m],1)
m=(cc==5)&(rnd(seed,2)<.4); wc[m]=pick(WO,seed[m],1); gl=lambda r,g,b: calm_(np.stack([B[r],B[g],B[b]],1)/255.)
def calm_(c):
    """mapped colours are often pure paint-box values: limit value to .88 and saturation to .45 (.6 for dark ones)"""
    v=c.max(1); mn=c.min(1); sa=np.where(v>0,(v-mn)/np.maximum(v,1e-6),0); lim=np.where(v<.45,.60,.45); k=np.where(sa>lim,lim/np.maximum(sa,1e-6),1.); c=v[:,None]-(v[:,None]-c)*k[:,None]; return c*np.where(v>.88,.88/np.maximum(v,1e-6),1.)[:,None]
o=gl('fr','fg','fb'); m=o.sum(1)>0; wc[m]=np.where(o<=.04045,o/12.92,((o+.055)/1.055)**2.4)[m]*.85; wc*=(.80+.18*rnd(seed,11))[:,None]
rc=pick(RG,seed,4)
for q,p in((3,RV),(6,RI),(8,RI),(9,RI)): m=cc==q; rc[m]=pick(p,seed[m],4)
m=np.isin(cc,(6,8,9))&np.isin(reg,(1,2)); rc[m]=pick(RG,seed[m],4)
m=np.isin(B['roof'],(1,2,3))&(cc!=6); rc[m]=pick(TI,seed[m],4); o=gl('rr','rg','rb'); m=o.sum(1)>0; rc[m]=np.where(o<=.04045,o/12.92,((o+.055)/1.055)**2.4)[m]
vv=vat(cen[:,0],cen[:,1]); lit=np.clip(.45+vv/70.,.45,1.12)*np.where(cc==6,1,.85+.3*rnd(seed,13)); lit[(rnd(seed,14)<.035)]=.12
lit[UTIL(cen[:,0]+O[0],cen[:,1]+O[1])>=0]=0; lit[VENUE(cen[:,0]+O[0],cen[:,1]+O[1])>=0]=0
for i_,v_ in V.get('bld_lit',{}).items(): lit[bid==int(i_)]=v_     # share of lit rooms as seen (docs/views.md)
for i_,v_ in V.get('bld_wall',{}).items(): wc[bid==int(i_)]=hx(int(v_,16))
for i_,v_ in V.get('bld_roof',{}).items(): rc[bid==int(i_)]=hx(int(v_,16))
bl=np.zeros(len(B),dtype=[('w','f4',3),('r','f4',3),('h','f4'),('lit','f4'),('cls','u4'),('seed','u4'),('reg','u4'),('sty','u4')]); bl['w']=wc; bl['r']=rc; bl['h']=H; bl['lit']=lit; bl['cls']=cls; bl['seed']=h_(seed); bl['reg']=reg; bl['sty']=(rnd(seed,15)*16).astype(int); bl.tofile(OUT+'/blds.bin')
# signs in view decide which walls have shops
SG=np.load(D+'signs.npy',mmap_mode='r'); SR=V.get('signs',2600.); k=infr(np.asarray(SG['x'])-O[0],np.asarray(SG['y'])-O[1],40.,0.,mx=SR)|((np.asarray(SG['kind'])==4)&infr(np.asarray(SG['x'])-O[0],np.asarray(SG['y'])-O[1],40.,0.,mx=max(SR,9000.))); SG=np.asarray(SG[k])
import fronts   # boards of the sign data right beside a light front from own observation give way to it
q_=[r_['c'][:2]+[r_['w']] for d_,r_ in fronts.load(sys.argv[2],C,O)[0]] if V.get('fronts',1) else []
if q_: from scipy.spatial import cKDTree; d_,_=cKDTree(np.array(q_)[:,:2]).query(np.c_[SG['x'],SG['y']]); k_=(d_<70)&(SG['w']*SG['h']>25); log('large boards replaced by observed fronts',int(k_.sum())); SG=SG[~k_]
if V.get('adverts') and len(SG): # wide display surfaces near the camera: a lit board with the real name between single advertising panels in a common frame
    d_=np.hypot(SG['x']-O[0]-C[0],SG['y']-O[1]-C[1]); import pyarrow.parquet as pq; txt=pq.read_table(D+'signs.parquet').to_pydict(); k_=np.flatnonzero((SG['kind']==3)&(d_<V['adverts'])&(SG['w']>6)); add_=[]
    BT={}   # names of the tenants of each building, for the lower band of its panels
    for a_,b_ in zip(SG['bld'].tolist(),SG['tid'].tolist()):
        if b_>=0: BT.setdefault(a_,[]).append(b_)
    for i_ in k_:
        s_=SG[i_].copy(); lo_=V.get('adverts_from',0); b0_=float(s_['z']-s_['h']/2); g0_=float(zat(np.array([s_['x']-O[0]]),np.array([s_['y']-O[1]]))[0])+lo_; t0_=float(s_['z']+s_['h']/2)
        if lo_ and b0_<g0_<t0_-2: s_['h']=t0_-g0_; s_['z']=(t0_+g0_)/2   # the lower part lies behind the canopy over the pavement
        w_,h__=float(s_['w']),float(s_['h']); t_=int(s_['tid']); nm_=0.
        if V.get('tenantboards'): # few boards of tenants with their whole name, evenly lit from behind; the wall between them stays
            te_=sorted(set(BT.get(int(s_['bld']),[])),key=lambda q:-len((txt['zh'][q] or '')+(txt['en'][q] or ''))); r_=np.random.default_rng(int(abs(s_['x']*7+s_['y']*3))); n_=min(len(te_),max(1,int(w_/11)),5); ax_=np.array([-s_['ny'],s_['nx']]); te_=[te_[int(q)] for q in r_.permutation(len(te_))[:n_]]
            for j_,q_ in enumerate(te_):
                q=s_.copy(); m_=(-.5+(j_+.5)/n_)*w_; q['x'],q['y']=s_['x']+ax_[0]*m_,s_['y']+ax_[1]*m_; ln_=max(1.6*len(txt['zh'][q_] or ''),.75*len(txt['en'][q_] or ''),3.); q['h']=min(1.7,h__*.4); q['w']=min(max(ln_*.75,2.6),w_/n_*.72,8.); q['z']=b0_+max(g0_-b0_,0)*bool(lo_)+q['h']/2+.5+r_.uniform(0,max(h__-2.6,0)*.6)
                q['tid']=q_; q['kind']=0; q['flags']=0; p_=[((246,243,234),(30,60,120)),((244,240,228),(150,30,30)),((28,62,112),(250,250,244)),((150,32,34),(252,246,230)),((30,96,74),(250,250,240)),((238,196,70),(60,34,20))][int(r_.integers(6))]; q['bg'],q['fg']=p_; q['lb']=.55; q['lf']=.9 if p_[1][0]>200 else .05; add_.append(q)
            continue
# no large name: whose surface it is, is not known
        r_=np.random.default_rng(int(abs(s_['x']*7+s_['y']*3))); nl_=max(1,int(round((w_-nm_)/(h__*r_.uniform(1.1,1.7))))); a_=r_.uniform(.7,1.5,nl_); a_=a_/a_.sum()*(w_-nm_); c_=list(zip(a_,['ad']*nl_))
        if nm_>0: c_.insert(len(c_)//2 if len(c_)>1 else int(r_.integers(0,2)),(nm_,'name'))
        x_=-w_/2; ax_=np.array([-s_['ny'],s_['nx']])
        for b_,kd_ in c_:
            q=s_.copy(); m_=x_+b_/2; x_+=b_; q['x'],q['y']=s_['x']+ax_[0]*m_,s_['y']+ax_[1]*m_; q['w']=b_-.35; q['h']=h__-.3
            if kd_=='ad': te_=BT.get(int(s_['bld']),[]); q['tid']=te_[int(r_.integers(len(te_)))] if te_ else -1; q['flags']=32; q['lb']=float(r_.choice([.22,.34,.46,.6])); q['lf']=0; q['bg']=255
            else: q['kind']=0; q['flags']=int(q['flags'])&~8; q['lb']=min(float(q['lb']),.75); q['lf']=min(float(q['lf']),2.6)
            add_.append(q)
    if add_: SG=np.concatenate([np.delete(SG,k_),np.array(add_,SG.dtype)]); log('display surfaces with panels',len(k_),len(add_))
    k_=(SG['kind']<3)&(SG['lb']>1.5); SG['lb'][k_]*=V.get('whiteboards',1.)   # white boards: lit surface, no glaring sheet
if V.get('boardmax') and len(SG): # which name hangs on a very large panel of the register is not known: such boards, and panels without any name, stay out of the foreground
    d_=np.hypot(SG['x']-O[0]-C[0],SG['y']-O[1]-C[1]); a_=SG['w']*SG['h']; k_=(d_<V.get('boardnear',400))&(SG['kind']<4)&((a_>V['boardmax'])|(a_>6)&(SG['tid']<0)); log('large panels without a proven name left out',int(k_.sum())); SG=SG[~k_]
if V.get('namemax'): k_=(SG['flags']&8>0)&(SG['kind']==0)&(SG['h']>V['namemax']); f_=V['namemax']/SG['h'][k_]; SG['w'][k_]*=f_; SG['h'][k_]*=f_   # free letters on lower walls stay as low as they are there
if V.get('signlevel'): k_=(SG['kind']<3)&(SG['lb']<1.5); SG['lb'][k_]*=V['signlevel']; SG['lf'][k_]*=V['signlevel']
import re
if V.get('vertsigns'): # part of the boards over the pavement stands upright, as the names are written here: characters below each other. The size of these boards is by rule, the names are real
    txt=pq.read_table(D+'signs.parquet').to_pydict(); bi_={int(b):i for i,b in enumerate(bid)}; NP=[(255,70,60),(70,225,255),(110,255,120),(255,205,70),(255,110,190),(245,240,230)]; nv_=0
    for i_ in np.flatnonzero((SG['kind']==1)&(SG['q']!=1)&(SG['tid']>=0)&(SG['w']>SG['h'])&(np.hypot(SG['x']-O[0]-C[0],SG['y']-O[1]-C[1])<1500)):
        z_=re.sub(r'[^\u4e00-\u9fff]','',txt['zh'][int(SG['tid'][i_])] or ''); r_=np.random.default_rng(int(SG['tid'][i_])*31+7)
        if not 2<=len(z_)<=8 or len(z_)!=len((txt['zh'][int(SG['tid'][i_])] or '').strip()) or r_.random()>V['vertsigns']: continue
        w0,h0=float(SG['w'][i_]),float(SG['h'][i_]); w1=float(r_.uniform(1.,1.45)); h1=w1*(len(z_)*.92+.35); j_=bi_.get(int(SG['bld'][i_])); u_=np.array([-SG['ny'][i_],SG['nx'][i_]]); sg_=np.sign(((cen[j_]+O[:2]-[SG['x'][i_],SG['y'][i_]])*u_).sum()) if j_ is not None else 0
        SG['x'][i_]+=u_[0]*sg_*(w0-w1)/2; SG['y'][i_]+=u_[1]*sg_*(w0-w1)/2; SG['z'][i_]+=-h0/2+h1/2+.4; SG['w'][i_],SG['h'][i_]=w1,h1; SG['flags'][i_]|=2; nv_+=1
        if r_.random()<.55: SG['bg'][i_]=(16,17,24); SG['fg'][i_]=NP[int(r_.integers(6))]; SG['lb'][i_]=.1; SG['lf'][i_]=2.6
    log('upright boards',nv_)
if V.get('neon'): k_=(SG['kind']==1)|(SG['kind']==2); k_&=(SG['bg'].max(1)<90); SG['lf'][k_]*=V['neon']; NEO=k_
shopb=set(SG['bld'].tolist())
rh=np.where(B['roof']>0,np.where(B['roofh']>.05,B['roofh'],0),0).astype(float); rh=np.minimum(rh,H*.8); near=bd<1500; par=np.where(near&(B['roof']==0)&(H>9),1.0,0.); e=np.hypot(*(b-a).T); ok=e>.02; ok&=~np.isnan(e)
wl=np.zeros(ok.sum(),dtype=[('o','f4',2),('z','f4'),('d','f4',2),('l','f4'),('h','f4'),('h0','f4'),('b','u4'),('f','u4')]); w=vb[ok]; wa,wb=a[ok],b[ok]; el_=e[ok]; wl['o']=wa; wl['z']=zb[w]; wl['d']=(wb-wa)/el_[:,None]; wl['l']=el_; wl['h']=(H-rh+par)[w]; wl['h0']=B['h0'][w]; wl['b']=w
nos_=NOSHOP(cen[:,0]+O[0],cen[:,1]+O[1]); bshop=np.isin(bid,list(shopb))|((cc==5)&(vv>15)); fr_=rnd(seed,16)<np.clip((vv-20)/70,0,.7); NOSHOP.note(nos_[(bshop|(np.isin(cc,(1,2,3))&fr_))&(bd<1500)]); bshop&=nos_<0; fr_&=nos_<0; log('no shop fronts by rule at',len(NOSHOP.hit),'; '.join(NOSHOP.names())); shop=(bshop|(np.isin(cc,(1,2,3))&fr_))[w]&(el_>3)&(B['h0'][w]<1)
cg=np.zeros(len(w),'u1'); nrm=np.stack([(wb-wa)[:,1],-(wb-wa)[:,0]],1)/el_[:,None]; mp=(wa+wb)/2
for q in(3.,7.,11.): cg|=((gcls(mp[:,0]+nrm[:,0]*q,mp[:,1]+nrm[:,1]*q)==2)|(gcls(mp[:,0]+nrm[:,0]*q,mp[:,1]+nrm[:,1]*q)==5)).astype('u1')
wl['f']=(shop&(cg>0)).astype('u4'); wl.tofile(OUT+'/walls.bin')
lo=np.where(B['h0']>.2,zb+np.minimum(B['h0'],H-.3),zmin)[w]; hi=(zb+H-rh+par)[w]; z4=lambda p,z: np.c_[p,z]; q0,q1,q2,q3=z4(wa,lo),z4(wb,lo),z4(wb,hi),z4(wa,hi); add(np.stack([q0,q1,q2],1),1,np.arange(len(w))); add(np.stack([q0,q2,q3],1),1,np.arange(len(w))); log('buildings',len(B),'walls',len(w))
# roofs
rt=[];rid=[]; rq0=np.r_[0,np.cumsum(nr)]; VV=PV
for i in range(len(B)):
    r0,r1=rq0[i],rq0[i+1]; s,e_=st[r0],st[r1]; v=VV[s:e_]; o_=v[0]; ends=(st[r0+1:r1+1]-s).astype('u4'); top=zb[i]+H[i]-rh[i]
    if rh[i]>.3 and r1-r0==1 and bd[i]<6000:
        P_=shapely.Polygon(v); ob=np.array(shapely.oriented_envelope(P_).exterior.coords)[:4] if P_.is_valid else None
        if ob is not None and P_.area>.6*shapely.Polygon(ob).area:
            e1,e2=ob[1]-ob[0],ob[2]-ob[1]; 
            if np.hypot(*e1)<np.hypot(*e2): ob=np.roll(ob,-1,0); e1,e2=ob[1]-ob[0],ob[2]-ob[1]
            L1,L2=np.hypot(*e1),np.hypot(*e2); ins=0. if B['roof'][i]==1 else min(L2/2,L1/2*.98) if B['roof'][i]==2 else L1/2*.98; m0,m1=(ob[0]+ob[3])/2+e1/L1*ins,(ob[1]+ob[2])/2-e1/L1*ins; c_=ob.mean(0); g=(ob-c_)*(1+.7/max(L2,1))+c_; Q=[np.r_[p,top-.12] for p in g]; M0,M1=np.r_[m0,top+rh[i]],np.r_[m1,top+rh[i]]
            tt=[[Q[0],Q[1],M1],[Q[0],M1,M0],[Q[2],Q[3],M0],[Q[2],M0,M1],[Q[3],Q[0],M0],[Q[1],Q[2],M1]]; rt.append(np.array(tt)); rid.append(np.full(6,i)); continue
    try: q=earcut.triangulate_float64(v-o_,ends).reshape(-1,3)
    except Exception: continue
    if len(q)==0: continue
    p=np.c_[v,np.full(len(v),top+(rh[i]*.5 if rh[i]>.3 else 0))]; t=p[q]; rt.append(t); rid.append(np.full(len(t),i))
    if B['h0'][i]>2 and bd[i]<2500: t=t.copy(); t[...,2]=lo[0]*0+zb[i]+min(B['h0'][i],H[i]-.3); rt.append(t); rid.append(np.full(len(t),i))
if rt: add(np.concatenate(rt),2,np.concatenate(rid)); log('roofs',sum(map(len,rt)))
# ---------------------------------------------------------------- oriented boxes: rooftop plant, air conditioners, lamp posts, sign frames, bridge piers
BX=[]
def obox(c,h,cs,sn,p): n=len(c); q=np.zeros(n,dtype=[('c','f4',3),('h','f4',3),('cs','f4'),('sn','f4'),('p','u4'),('x','u4')]); q['c']=c;q['h']=h;q['cs']=cs;q['sn']=sn;q['p']=p; BX.append(q)
rn=np.random.default_rng(7); i=np.nonzero((bd<3500)&(B['roof']==0)&(H>12)&(np.abs(ar)/2>60))[0]
i_roof=i
if len(i):
    # axis of the longest wall
    lw=np.lexsort((el_,w)); last=np.r_[np.nonzero(np.diff(w[lw]))[0],len(lw)-1]; ax=np.zeros((len(B),2)); ax[w[lw[last]]]=wl['d'][lw[last]]; area=np.abs(ar)/2; con=pm.many(np.clip(np.where((o_f:=wc.max(1)-wc.min(1))[:,None]>.22,wc.mean(1,keepdims=True)*.9+.02,wc*.95),0,1),np.zeros_like(wc),np.zeros(len(wc)))
    import glob as gl_; CVB_=[int(np.load(f)['bld']) for f in gl_.glob(D+'views_models/cover_*.npz')]   # station blocks with tracks and an official roof over them: no roof plant
    gm_=pm(hx(0x9aa0a2)); gd=pm(hx(0x6d7274)); gw=pm(hx(0xd9dad6))
    for kk,(prob,sx,hz,mat,off) in enumerate([(1.,(3.2,2.4),2.2,None,0),(.75,(2.2,2.6),1.4,'w',1),(.8,(1.6,1.1),1.1,'g',2),(.7,(1.4,1.0),.9,'g',3),(.6,(.9,2.4),1.0,'d',4),(.5,(2.,.35),.45,'d',5)]):
        m=i[rn.random(len(i))<prob]; s=np.sqrt(area[m]); lim=np.minimum(s*.30,14); ofs=(rn.random((len(m),2))*2-1)*lim[:,None]*(.35 if kk==0 else 1); p=cen[m]+ax[m]*ofs[:,:1]+np.stack([-ax[m][:,1],ax[m][:,0]],1)*ofs[:,1:]; sc_=np.clip(s/22,.45,1.6); tall=np.where(kk==0,np.clip(H[m]/60,.6,2.0),1.)
        hh=np.stack([sx[0]*sc_,sx[1]*sc_,hz*tall],1); ko_=~np.isin(bid[m],CVB_); obox(np.c_[p,zb[m]+H[m]+hh[:,2]][ko_],hh[ko_],ax[m][ko_,0],ax[m][ko_,1],con[m][ko_] if mat is None else {'w':gw,'g':gm_,'d':gd}[mat])
@nb.njit
def hsh(x):
    M=np.uint64(0xffffffff); x&=M; x^=x>>np.uint64(16); x=(x*np.uint64(0x7feb352d))&M; x^=x>>np.uint64(15); x=(x*np.uint64(0x846ca68b))&M; return x^(x>>np.uint64(16))
@nb.njit
def hs2(a,b):
    M=np.uint64(0xffffffff); q=(np.uint64(b)*np.uint64(0x9e3779b9))&M; q=((q<<np.uint64(7))|(q>>np.uint64(25)))&M; return hsh((np.uint64(a)^((q+np.uint64(0x3c6ef372))&M))&M)
@nb.njit
def rn2(a,b): return float(hs2(a,b)>>np.uint64(8))/16777216.
@nb.njit
def window_kit(n,ox,oy,z,dx,dy,l,h,sd,gfl,hk,cls,out,mats,rack):
    """air conditioners and drying racks set below the windows that facade.rs draws: same hashes, same bays"""
    c=0
    for q in range(n):
        s=sd[q]; vil=cls[q]==3
        if cls[q]==5 and rn2(s,6)<.6: continue
        fl=3.3 if vil else 2.85 if hk[q] else 3.0; bay=(3.4+.6*rn2(s,7)) if vil else 2.9+rn2(s,7); nb_=max(1,int(np.floor(l[q]/bay+.5))); bw=l[q]/nb_; y=.55 if rn2(s,13)<.35 else .95
        for i in range(nb_):
            ci=hs2(hs2(s,i),5); a=rn2(ci,1)
            if a<(.25 if vil else .10) and l[q]>5: continue
            small=(not vil) and a<.34
            if (not vil) and (not hk[q]) and a>.72: continue
            y0=1.25 if small else y; al=.75 if small else rn2(ci,9)
            for k in range(int((h[q]-gfl[q]-1.6)/fl)):
                e=hs2(hs2(s,i+5000),k); r=rn2(e,1)
                if c+8>=len(out): return c
                if r<(.55 if hk[q] else .42)*(.6 if small else 1):
                    u=(i+.5)*bw+(al-.5)*(.3 if small else .9); big=rn2(e,2)<.3; w=.42 if big else .33; hh=.29 if big else .21; dp=.17 if big else .28; o=.02+dp
                    out[c]=(ox[q]+dx[q]*u+dy[q]*o,oy[q]+dy[q]*u-dx[q]*o,z[q]+gfl[q]+k*fl+y0-.10-hh,w,dp,hh,dx[q],dy[q],float(mats[int(rn2(e,3)*3)%3])); c+=1
                elif hk[q] and (not small) and r>.80 and cls[q]!=5:   # drying rack: two arms, three poles, some laundry
                    zz=z[q]+gfl[q]+k*fl+y0-.12
                    for p in range(3): o=.35+p*.42; u=(i+.5)*bw; out[c]=(ox[q]+dx[q]*u+dy[q]*o,oy[q]+dy[q]*u-dx[q]*o,zz,.95,.014,.014,dx[q],dy[q],float(rack[0])); c+=1
                    for p in(-.9,.9): u=(i+.5)*bw+p; out[c]=(ox[q]+dx[q]*u+dy[q]*.62,oy[q]+dy[q]*u-dx[q]*.62,zz-.03,.014,.62,.014,dx[q],dy[q],float(rack[0])); c+=1
                    for p in range(3):
                        if rn2(e,10+p)<.45: u=(i+.5)*bw-.6+p*.55; g=.22+.2*rn2(e,20+p); o=.35+(p%3)*.42; out[c]=(ox[q]+dx[q]*u+dy[q]*o,oy[q]+dy[q]*u-dx[q]*o,zz-g,.20,.012,g,dx[q],dy[q],float(rack[1+int(rn2(e,30+p)*5)%5])); c+=1
    return c
AD=V.get('ac',420.); gz_=(cc==5)&(H>14)&(np.array([rn2(q,5) for q in bl['seed'].astype(np.uint64)])<np.where(np.isin(reg,(1,2))&(H<75),.30,.72)); m=np.nonzero((bd[w]<AD)&(el_>2.6)&np.isin(cc[w],(1,2,3,5))&~gz_[w]&(((mp-C)*nrm).sum(1)<0))[0]
if len(m):
    ob=np.zeros((900000,9),'f8'); gf_=np.where(wl['f'][m]&1,4.4,np.where(H[w[m]]>24,4.0,0.)); n=window_kit(len(m),wa[m][:,0],wa[m][:,1],zb[w[m]],wl['d'][m][:,0].astype('f8'),wl['d'][m][:,1].astype('f8'),el_[m],(H-rh)[w[m]],bl['seed'][w[m]].astype(np.uint64),gf_,np.isin(reg[w[m]],(1,2)),np.where((cc[w[m]]==5)&bool(V.get('ac_all')),1,cc[w[m]]),ob,np.array([pm(hx(0xc9c9c4),seed=2),pm(hx(0xb0aea4),seed=2),pm(hx(0xdcdcd8),seed=2)]),np.array([pm(hx(0x9a9fa2)),pm(hx(0xe6e4de)),pm(hx(0x5f7fa0)),pm(hx(0xa84a44)),pm(hx(0x4a5058)),pm(hx(0xc8b06a))])); q=ob[:n]; obox(q[:,:3],q[:,3:6],q[:,6],q[:,7],q[:,8].astype(int)); del ob; log('window units and racks',n)
import factory_walls; m=np.nonzero((bd[w]<V.get('factory',260.))&(el_>4)&(cc[w]==6)&(((mp-C)*nrm).sum(1)<0)&(UTIL(cen[:,0]+O[0],cen[:,1]+O[1])[w]<0))[0]
if len(m): log('parts on factory walls',factory_walls.draw([(*wa[j][:2],zb[w[j]],*wl['d'][j][:2],el_[j],(H-rh)[w[j]],bl['seed'][w[j]]) for j in m],pm,obox))
# ---------------------------------------------------------------- bridges and flyovers
ids=qbox([lib[0]-O[0],lib[1]-O[1],lib[2]-O[0],lib[3]-O[1]],C[0]-R,C[1]-R,C[0]+R,C[1]+R); nd=0; sys.path.insert(3,A+'/src/views'); import bridge_spans; DKZ=[]
if TDK.ready(): # road viaducts of the official tiles
    if not hasattr(bridge_spans,'inspan0'): bridge_spans.inspan0=bridge_spans.inspan
    bridge_spans.inspan=lambda x_,y_,z_=None,what='pier': bridge_spans.inspan0(x_,y_,z_,what)|(False if z_ is None else np.isfinite(TDK.top(np.asarray(x_,float)-O[0],np.asarray(y_,float)-O[1],z_)))
    k_=np.hypot(*(TDK.T.mean(1)[:,:2]-C).T)<2600; DKT.append(TDK.T[k_]); DKM.append(TDK.T[k_]); log('road structures of the official tiles, faces',len(TDK.T))
cn=pm(hx(0xa9a69f)); asp_=pm(hx(0x66676a)); sd=pm(hx(0xb7b4ac)); sidew=[]; deck=[];side=[];slope=[];line=[]; DRR=[]; DKP=[]
for i in ids:
    c=int(lic[i]); 
    if not lif[i]&1 or c not in LSTY or c in(24,25,30,31,32,33): continue
    p=np.asarray(LV[LI['v0'][i]:LI['v0'][i]+LI['nv'][i]]).astype('f8'); p[:,:2]-=O; p=p[np.isfinite(p[:,2])]
    if len(p)<2 or not infr(p[:,0],p[:,1],60.).any(): continue
    KD=None
    if bridge_spans.inspan(np.r_[p[:,0],(p[:-1,0]+p[1:,0])/2]+O[0],np.r_[p[:,1],(p[:-1,1]+p[1:,1])/2]+O[1],np.r_[p[:,2],(p[:-1,2]+p[1:,2])/2],'deck').any(): # near a bridge model: pieces of 10 m, those with a modelled deck are dropped
        s_=np.r_[0,np.cumsum(np.hypot(*np.diff(p[:,:2],axis=0).T))]; g_=np.unique(np.r_[s_,np.arange(0,s_[-1],10.)]); p=np.stack([np.interp(g_,s_,p[:,k_]) for k_ in(0,1,2)],1); k_=np.r_[True,np.hypot(*np.diff(p[:,:2],axis=0).T)>.05]; p=p[k_]
        if len(p)<2: continue
        q_=(p[:-1]+p[1:])/2; KD=~bridge_spans.inspan(q_[:,0]+O[0],q_[:,1]+O[1],q_[:,2],'deck'); DKZ.append(q_[~KD])
        if DKM and c in(1,2,3,4,5,6,14,15,16) and not KD.all(): # carriageway on the deck of the model
            k_=np.r_[~KD,False]|np.r_[False,~KD]; j_=np.nonzero(k_)[0]; [(DRR.append((p[g_],max(float(liw[i]),3.),c,bool(lif[i]&4))),TDK.u and DKP.append(np.c_[p[g_],np.full(len(g_),max(float(liw[i]),3.)/2)])) for g_ in np.split(j_,np.nonzero(np.diff(j_)>1)[0]+1) if len(g_)>1]
        if not KD.any(): continue
    fill=lif[i]&64>0   # raised road on fill: grass slopes down to the ground in place of parapets and piers
    if fill: p[:,2]=np.maximum(p[:,2],zat(p[:,0],p[:,1])+.08)
    d=np.diff(p[:,:2],axis=0); l=np.hypot(*d.T); k=l>.05; p=np.r_[p[:1],p[1:][k]]; KD=KD[k] if KD is not None else None
    if len(p)<2: continue
    d=np.diff(p[:,:2],axis=0); l=np.hypot(*d.T); t=d/l[:,None]; tv=np.r_[t[:1],(t[:-1]+t[1:])/2,t[-1:]]; tv/=np.maximum(np.hypot(*tv.T),.3)[:,None]; nn=np.stack([-tv[:,1],tv[:,0]],1); wood_=c in(8,9,10,11,12) and (zat(p[:,0],p[:,1])<.6).mean()<.25 and (np.isin(gcls(p[:,0],p[:,1]),(3,6)).mean()>.5 or np.isin(gcls(p[:,0]+12,p[:,1]+12),(3,6)).mean()>.6); hw=max(min(float(liw[i]),3.4) if wood_ and c==8 else float(liw[i]),2.)/2+(.6 if c<=6 or c>=14 else .15); a_,b_=p[:,:2]+nn*hw,p[:,:2]-nn*hw; z=p[:,2]; th=1.5 if hw>3 else .8; pr=.95; Q=lambda xy,dz: np.c_[xy,z+dz]
    def strip(A_,B_,out): k_=KD if KD is not None else slice(None); out.append(np.stack([A_[:-1],B_[:-1],B_[1:]],1)[k_]); out.append(np.stack([A_[:-1],B_[1:],A_[1:]],1)[k_])
    if c in(1,2,3,4,5,6,14,15,16) and np.hypot(p[:,0]-C[0],p[:,1]-C[1]).min()<V.get('decklines',2500.): # lane lines
        s_=np.r_[0,np.cumsum(l)]; W2=max(float(liw[i]),2.)/2; nl_=max(1,int(round(W2*2/3.4))); us_=[(W2-.3,0),(-(W2-.3),0)]+[((k_-nl_/2)*W2*2/nl_,1) for k_ in range(1,nl_)]
        for o_,da_ in us_:
            if s_[-1]<8: continue
            if da_ and not (not lif[i]&4 and abs(o_)<.3): g0=np.arange(3-(p[0,0]*.0),s_[-1]-3,9. if c>2 else 12.); g1=np.minimum(g0+(3. if c>2 else 5.),s_[-1]); hw_=.07
            else: g0=np.r_[0,s_[1:-1]]; g1=np.r_[s_[1:-1],s_[-1]]; hw_=.07
            if not len(g0): continue
            def at_(g): return np.stack([np.interp(g,s_,p[:,k_]) for k_ in(0,1,2)],1),np.stack([np.interp(g,s_,nn[:,k_]) for k_ in(0,1)],1)
            (P0,N0),(P1,N1)=at_(g0),at_(g1); m_=np.ones(len(g0),bool)
            if KD is not None: m_=KD[np.clip(np.searchsorted(s_,(g0+g1)/2)-1,0,len(KD)-1)]
            e0=lambda P,N,w: np.c_[P[:,:2]+N*(o_+w),P[:,2]+.03]; A0,B0,A1,B1=e0(P0,N0,hw_)[m_],e0(P0,N0,-hw_)[m_],e0(P1,N1,hw_)[m_],e0(P1,N1,-hw_)[m_]; line+=[np.stack([A0,B0,B1],1),np.stack([A0,B1,A1],1)]
    if fill:
        strip(Q(a_,0),Q(b_,0),deck); nd+=1
        for e_,sg_ in((a_,1),(b_,-1)):
            dz_=np.zeros(len(z))
            for _ in range(4): f_=e_+nn*(sg_*1.6*dz_)[:,None]; dz_=.5*dz_+.5*np.clip(z-zat(f_[:,0],f_[:,1])+.3,0,14)
            f_=np.c_[e_+nn*(sg_*1.6*dz_)[:,None],z-dz_-.3]; strip(*((f_,Q(e_,0)) if sg_>0 else (Q(e_,0),f_)),slope)
        continue
    s_=np.r_[0,np.cumsum(l)]; g_=np.arange(0,s_[-1]+3,6.); DKP.append(np.c_[np.stack([np.interp(g_,s_,p[:,k_]) for k_ in(0,1,2)],1),np.full(len(g_),hw)]) if hw<30 else None
    side_=sidew if wood_ else side     # paths on wooded slopes: single lane, old grey concrete
    strip(Q(a_,0),Q(b_,0),deck); strip(Q(a_,pr),Q(a_,-th),side_); strip(Q(b_,-th),Q(b_,pr),side_); strip(Q(a_-nn*.25,pr),Q(a_,pr),side_); strip(Q(b_,pr),Q(b_+nn*.25,pr),side_); strip(Q(a_-nn*.25,0),Q(a_-nn*.25,pr),side_); strip(Q(b_+nn*.25,pr),Q(b_+nn*.25,0),side_); strip(Q(b_,-th),Q(a_,-th),side_); nd+=1
    s=np.r_[0,np.cumsum(l)]; 
    if s[-1]>25 and (hw>2 or c in(8,9,10,11,12)):
        g=np.arange(14,s[-1]-6,32) if hw>2 else np.arange(11,s[-1]-6,22); x=np.interp(g,s,p[:,0]);y=np.interp(g,s,p[:,1]);zz=np.interp(g,s,z)-th; zg=zat(x,y); hh=(zz-zg+2)/2; m=(hh>2)&~bridge_spans.inspan(x+O[0],y+O[1],zz); j=np.clip(np.searchsorted(s,g)-1,0,len(t)-1); 
        if m.any(): obox(np.c_[x,y,zg-2+hh][m],np.c_[np.full(m.sum(),.8 if hw>2 else .35),np.full(m.sum(),min(hw*.45,1.6)),hh[m]],t[j][m][:,0],t[j][m][:,1],cn)
if deck: add(np.concatenate(deck),8,asp_); add(np.concatenate(side),0,sd) if side else None; add(np.concatenate(sidew),0,pm(hx(0x6f6d63))) if sidew else None; log('decks',nd)
if DRR:
    if TDK.u: # roads on the official tiles: only the lines
        k_=[np.isfinite(TDK.top(*g_[0].T)).mean()>.5 for g_ in DRR]; w_=TDK.lines([g_ for g_,y_ in zip(DRR,k_) if y_]); DRR=[g_ for g_,y_ in zip(DRR,k_) if not y_]; add(w_,0,pm(hx(0xd8d8d2))) if len(w_) else None; log('lines on the roads of the official tiles',len(w_))
    import deckroad; a_,k_,w_=deckroad.draw(DRR,deckfit.Deck(DKM),True); log('carriageway on bridge models',len(DRR),'pieces of road,',len(a_),'faces')
    if len(a_): add(a_,8,asp_); add(k_,0,sd)
    if len(w_): add(w_,0,pm(hx(0xd8d8d2)))
if slope: add(np.concatenate(slope),0,pm(hx(0x66764a),seed=8)); log('embankment slopes',sum(map(len,slope)))
if line: add(np.concatenate(line),0,pm(hx(0xd8d8d2))); log('lane lines on decks',sum(map(len,line)))
# ---------------------------------------------------------------- lamps
LA=np.load(D+'lights.npy',mmap_mode='r'); LT=np.load(D+'lights_tiles.npy'); LR=V.get('lights',9000.); S=[]
for ty in range(120):
    for tx in range(143):
        s,c=LT[ty,tx]
        if c and infr(np.float64(X0+tx*2000+1000-O[0]),np.float64(Y0+ty*2000+1000-O[1]),100.,1500.,mx=LR): S.append(np.asarray(LA[s:s+c]))
OWN=None; L=np.concatenate(S) if S else np.zeros(0,LA.dtype)
L=L[~((L['kind']==6)&(L['power']==60)&(L['z']==3.5))]     # harbour marks come from seamarks.py with their mapped colours
for k_,f_ in zip('rgb',V.get('lampcol',(1,1,1))): L[k_]=L[k_]*f_
CGL=None
if 'lamptone' in V and len(L): # newer lamps than the mapped sodium light: neutral white in the streets, sodium stays under the closed trees of parks, where only some of the path lamps burn
    lt_=V['lamptone']; from scipy.ndimage import uniform_filter; n_=3000; cp_=grid('canopy_4.tif',C[0]+O[0]-6000,C[1]+O[1]+6000,4.,n_,n_,rs=Resampling.average); w_=uniform_filter((cp_>3).astype('f4'),23); i_=((L['x']-(C[0]+O[0]-6000))/4).astype(int); j_=((C[1]+O[1]+6000-L['y'])/4).astype(int); in_=(i_>=0)&(i_<n_)&(j_>=0)&(j_<n_); wd_=np.zeros(len(L)); wd_[in_]=w_[j_[in_],i_[in_]]; ch_=np.zeros(len(L)); ch_[in_]=cp_[j_[in_],i_[in_]]; pk_=(wd_>.62)&(L['power']<6000)
    r_=np.random.default_rng(12); u_=r_.random(len(L)); col=np.array(lt_['col'],float); col=col/(col@[.2126,.7152,.0722]); c_=np.repeat(col[None],len(L),0); sm_=L['power']<5000; c_[sm_&(u_<.10)]=[1.10,.86,1.15] if V.get('accentcol') else [1.04,.99,.95]; c_[sm_&(u_>.84)]=[.80,1.02,1.28] if V.get('accentcol') else [.93,1.01,1.12]; 
    if 'woodpoly' in V: import shapely; pk_=pk_|shapely.contains_xy(shapely.Polygon([ll2xy(*q_) for q_ in V['woodpoly']]),L['x'],L['y'])&(L['kind']==0); L['power'][shapely.contains_xy(shapely.Polygon([ll2xy(*q_) for q_ in V['woodpoly']]),L['x'],L['y'])&(L['kind']!=0)]=0
    for a_ in V.get('lampdim',()): L['power']=np.where(np.hypot(*(np.c_[L['x'],L['y']]-np.array(ll2xy(*a_[:2]))).T)<a_[2],L['power']*a_[3],L['power'])
    m_=(L['kind']==0)&~pk_&~(sm_&(u_>.10)&(u_<.16)); l_=L['r']*.2126+L['g']*.7152+L['b']*.0722
    for a_,k_ in enumerate('rgb'): L[k_]=np.where(m_,c_[:,a_]*l_,L[k_])
    L['power']=np.where(pk_,L['power']*lt_.get('park',.4),L['power']); g_=m_&(ch_>2.5)&(np.hypot(L['x']-O[0]-C[0],L['y']-O[1]-C[1])<3500); CGL=np.c_[L['x']-O[0],L['y']-O[1],ch_][g_],L['power'][g_]/60./12.6*lt_.get('crown',.35); keep=~pk_|(u_<lt_.get('parkshare',.4)); L=L[keep]; log('lamps: white',int(m_.sum()),'under park trees',int(pk_.sum()),'crowns lit from below',int(g_.sum()))
x,y=L['x']-O[0],L['y']-O[1]
if V.get('roofposts'): # street lamps whose post would come up through the roof of a house: out
    import shapely; FT.flush(); FI_.flush(); t_=np.memmap(OUT+'/tri.bin','f4','r').reshape(-1,3,3); q_=np.fromfile(OUT+'/tinfo.bin','u4')[:len(t_)]>>28; q_=np.nonzero((q_==0)|(q_==2))[0]; t_=np.asarray(t_[q_],'f8'); e_=t_.mean(1); q_=np.hypot(e_[:,0]-C[0],e_[:,1]-C[1])<1800; t_=t_[q_]; n_=np.cross(t_[:,1]-t_[:,0],t_[:,2]-t_[:,0]); t_=t_[np.abs(n_[:,2])>np.maximum(.7*np.linalg.norm(n_,axis=1),.2)]
    i_=np.nonzero((L['kind']==0)&(np.hypot(x-C[0],y-C[1])<1800))[0]; a_,b_=shapely.STRtree(shapely.polygons(t_[:,:,:2])).query(shapely.points(x[i_],y[i_]),predicate='intersects'); h_=t_[b_,:,2].mean(1); g_=zat(x[i_],y[i_])[a_]; k=np.ones(len(L),bool); k[i_[a_[(h_>g_+2.5)&(h_<L['z'][i_][a_]+.4)]]]=False; L=L[k]; x=x[k]; y=y[k]; log('street lamps through a roof: left out',int((~k).sum()))
for q_ in V.get('nolamp',()): # single lamps whose post stands inside a house and whose head sticks out of its wall: [lon, lat, radius]
    k=np.hypot(L['x']-ll2xy(*q_[:2])[0],L['y']-ll2xy(*q_[:2])[1])>q_[2]; log('lamp left out by the camera',int((~k).sum())); L=L[k]; x=x[k]; y=y[k]
k=infr(x,y,80.,0.,mx=LR); L=L[k];x=x[k];y=y[k]; kd=L['kind']; dd=np.hypot(x-C[0],y-C[1]); z=L['z'].astype('f8')
if any(len(q) for q in DKZ): # lamps on a bridge with its own model stand on its deck
    from scipy.spatial import cKDTree
    dk=np.concatenate(DKZ); dq_,iq_=cKDTree(dk[:,:2]).query(np.c_[x,y],distance_upper_bound=30.); on=np.isfinite(dq_)&bridge_spans.inspan(x+O[0],y+O[1],None,'deck'); zd_=dk[np.minimum(iq_,len(dk)-1),2]; on&=(kd==0)&(z<zd_+7.); z[on]=zd_[on]+9.; 
    DK=deckfit.Deck(DKT); nf_=0
    for i in np.nonzero(on&(dd<2400)&(np.hypot(L['dirx'],L['diry'])>.5))[0]: # post into the edge strip of the modelled deck, arm towards the road
        ax_,ay_=float(L['dirx'][i]),float(L['diry'][i]); h_=float(np.hypot(ax_,ay_)); ax_/=h_; ay_/=h_; q_=DK.fit(x[i]-ax_*1.8,y[i]-ay_*1.8,zd_[i],-ay_,ax_,.25)
        if q_: x[i],y[i],z[i]=q_[0]+ax_*1.8,q_[1]+ay_*1.8,q_[2]+9.; nf_+=1
    if MPOST: # the bridge model has its own posts: the lamps hang on them
        mp_=np.concatenate(MPOST); T_=cKDTree(mp_[:,:2]); of_=on&(T_.query(np.c_[x,y],distance_upper_bound=40.)[0]<40)
        if of_.any():
            j_=np.nonzero(of_)[0]; nw=L[np.resize(j_,len(mp_))].copy(); med=np.median(L['power'][j_]); nw['power']=med; nw['x'],nw['y'],nw['z']=mp_[:,0]+mp_[:,3]*1.2+O[0],mp_[:,1]+mp_[:,4]*1.2+O[1],mp_[:,2]-.1; nw['dirx'],nw['diry']=mp_[:,3],mp_[:,4]; k=~of_; L=np.concatenate([L[k],nw]); x=np.r_[x[k],nw['x']-O[0]]; y=np.r_[y[k],nw['y']-O[1]]; z=np.r_[z[k],nw['z'].astype('f8')]; kd=L['kind']; dd=np.hypot(x-C[0],y-C[1]); on=np.r_[on[k],np.zeros(len(mp_),bool)]; OWN=np.r_[np.zeros(k.sum(),bool),np.ones(len(mp_),bool)]; log('lamps on the posts of the model',len(mp_),'instead of',int(of_.sum()))
    log('lamps lifted to a bridge deck',int(on.sum()),'fitted to the model',nf_)
zz=zat(x,y); H0=np.where(kd==0,np.clip(L['z']-zz,3,60),8); 
q=np.zeros(len(L),dtype=[('p','f4',3),('e','f4',3),('n','f4',3),('k','u4'),('r','f4'),('x','u4')]); q['p']=np.c_[x,y,z-.15]; I=L['power']/60.; q['k']=np.where(np.isin(kd,(0,)),0,np.where(np.isin(kd,(2,3,4)),1,np.where(kd==9,0,2))); I=np.where(q['k']==0,I/np.pi,np.where(q['k']==1,I/3.2,I/12.6)); q['e']=np.c_[L['r'],L['g'],L['b']]*I[:,None]; fl=q['k']==1; hn=np.hypot(L['dirx'],L['diry']); q['n']=np.c_[np.where(fl,L['dirx'],0),np.where(fl,L['diry'],0),np.where(hn>0,-.65,-1)]; q['n']/=np.linalg.norm(q['n'],axis=1)[:,None]; q['r']=np.where(L['power']>30000,.45,.20)
n0=len(q); m=(kd==0)&(dd<np.clip(.3/pix,900,2500))&(~OWN if OWN is not None else True)
if m.any(): # posts and arms
    h=np.where(z[m]-zz[m]<14,z[m]-zz[m],9.)
    if DKP: # lamps of a bridge: the post starts on its deck
        dp_=np.concatenate(DKP); e_,j_=cKDTree(dp_[:,:2]).query(np.c_[x[m],y[m]]); u_=z[m]-dp_[j_,2]; o_=(e_<np.hypot(dp_[j_,3]+2.2,3.))&(u_>2.2)&(u_<h+.5); h=np.where(o_,u_,h); log('lamp posts on decks',int(o_.sum()))
    arm=np.where(h>7,1.8,.4); px,py=x[m]-L['dirx'][m]*arm,y[m]-L['diry'][m]*arm; po=pm(hx(0x8a8f92)); he=pm(hx(0x9aa0a4)); lm_=pm((.9,.9,.9)); obox(np.c_[px,py,z[m]-h/2],np.c_[np.full(len(h),.075),np.full(len(h),.075),h/2+.05],1,0,po); a=L['dirx'][m],L['diry'][m]; nz=hn[m]>0
    obox(np.c_[(px+x[m])/2,(py+y[m])/2,z[m]+.10][nz],np.c_[arm/2,np.full(len(h),.04),np.full(len(h),.04)][nz],a[0][nz],a[1][nz],po); obox(np.c_[x[m],y[m],z[m]+.06],np.c_[np.full(len(h),.38),np.full(len(h),.15),np.full(len(h),.05)],np.where(nz,a[0],1),np.where(nz,a[1],0),he)
m=np.isin(kd,(2,3,4))&(dd<2500)&(z-zz>5)
if m.any(): # masts and lamp frames of floodlights (pitches, aprons, port)
    h=z[m]-zz[m]; k_=len(h); a=L['dirx'][m],L['diry'][m]; nz=np.hypot(*a)>0; c_,s_=np.where(nz,a[0],1.),np.where(nz,a[1],0.); r_=np.clip(h/110,.10,.30); po=pm(hx(0x8a8f92)); obox(np.c_[x[m]-c_*.35,y[m]-s_*.35,z[m]-h/2],np.c_[r_,r_,h/2+.2],c_,s_,po); obox(np.c_[x[m]-c_*.22,y[m]-s_*.22,z[m]+.05],np.c_[np.full(k_,.07),np.full(k_,1.1),np.full(k_,.32)],c_,s_,po); log('floodlight masts',k_)
CT=[(shapely.affinity.translate(g_,-O[0],-O[1]),a_,b_,c_) for g_,a_,b_,c_ in courtlist(O[0]+C[0]-1100,O[1]+C[1]-1100,O[0]+C[0]+1100,O[1]+C[1]+1100)]; CT=[(*k_,float(np.hypot(k_[0].centroid.x-C[0],k_[0].centroid.y-C[1]))) for k_ in CT if infr(np.float64(k_[0].centroid.x),np.float64(k_[0].centroid.y),40.)]
if CT: log('courts',len(CT),'parts and fenced',courts.furniture(CT,zat,obox,pm,hx))
LG=[q]+[k_.astype(q.dtype) for k_ in BRL if len(k_)]
if V.get('shopspill'): # light of the shop windows and canopies on the pavement: hidden sources in front of lit ground floors
    k_=np.nonzero((wl['f']&1>0)&(np.hypot(mp[:,0]-C[0],mp[:,1]-C[1])<V.get('spillrange',450)))[0]; P_=[]; r_=np.random.default_rng(23); wk_=[(1.25,.93,.58),(1.15,.96,.70),(1.0,1.0,.95),(1.3,.80,.50)]
    for i_ in k_:
        n_=max(1,int(el_[i_]/5.5)); c_=wk_[int(r_.integers(4))]
        for t_ in(np.arange(n_)+.5)/n_: p_=wa[i_]+(wb[i_]-wa[i_])*t_+nrm[i_]*1.3; P_.append([*p_,wl['z'][i_]+3.1,*(np.array(c_)*V['shopspill']*r_.lognormal(0,.45))])
    if P_: P_=np.array(P_); q_=np.zeros(len(P_),q.dtype); q_['p']=P_[:,:3]; q_['e']=P_[:,3:]; q_['n'][:,2]=-1; q_['k']=2; q_['r']=.02; LG.append(q_); log('light of shops on the pavement',len(P_))
if CGL is not None and len(CGL[0]): # light of the lamps that stands in the crowns above them: hidden sources just over the leaves
    p_,i_=CGL; k_=infr(p_[:,0],p_[:,1],60.,0.); p_,i_=p_[k_],i_[k_]; q_=np.zeros(len(p_),q.dtype); q_['p']=np.c_[p_[:,0],p_[:,1],zat(p_[:,0],p_[:,1])+p_[:,2]+2.5]; q_['e']=np.array([1.0,1.0,.42])*i_[:,None]; q_['n'][:,2]=-1; q_['k']=2; q_['r']=.02; LG.append(q_)
if V.get('streetglow') and len(L): # light of the streets on the walls: lamps, spread over their surroundings (24 m cells, soft kernel), coloured as they are
    from scipy.signal import fftconvolve; r_,n_=24.,int(min(LR,9000.)*2/24.); m_=C[0]+hv[0]*n_*r_*.42,C[1]+hv[1]*n_*r_*.42; x0_,y1_=m_[0]-n_*r_/2,m_[1]+n_*r_/2; i_,j_=((q['p'][:,0]-x0_)/r_).astype(int),((y1_-q['p'][:,1])/r_).astype(int); k_=(i_>=0)&(i_<n_)&(j_>=0)&(j_<n_); a_=np.arange(-12,13)*r_; K_=1/(a_[None]**2+a_[:,None]**2+30.**2)/np.pi*np.exp(-np.hypot(a_[None],a_[:,None])/160.); G_=np.zeros((n_,n_,3),'f4')
    for a in range(3): h_=np.zeros((n_,n_)); np.add.at(h_,(j_[k_],i_[k_]),q['e'][k_,a]); G_[...,a]=np.maximum(fftconvolve(h_,K_,'same'),0)
    l_=G_@np.array([.2126,.7152,.0722]); md_=np.percentile(l_[l_>1e-4],60); G_=G_/md_*np.minimum(1,2.2*md_/np.maximum(l_,1e-9))[...,None]; GLW=(x0_,y1_,r_,n_,l_/md_); gy_,gx_=np.mgrid[0:n_,0:n_]; gd_=np.hypot(x0_+(gx_+.5)*r_-C[0],y1_-(gy_+.5)*r_-C[1]); G_=(G_*.25+.75*(G_@np.array([.2126,.7152,.0722]))[...,None])*np.array(V.get('streetglow_col',[1,1,1]),float)*np.interp(gd_,[1100,1900],[V.get('streetglow_near',1.),1.])[...,None]; np.r_[np.array([n_,n_,x0_,y1_,r_],'f4'),G_.ravel()].astype('f4').tofile(OUT+'/glow.bin'); log('street light on walls, cell of the 60th percentile',float(md_))
    if V.get('accents'): # small shop and roof lights, warm and neutral white (coloured only in the pictures finished before 28 Dec 2026: key accentcol); of the built-up quarters, places by rule: at a corner towards the camera, where the streets are bright
        ac_=V['accents']; r_=np.random.default_rng(19); cx_,cy_=(B['x0']+B['x1'])/2-O[0],(B['y0']+B['y1'])/2-O[1]; d_=np.hypot(cx_-C[0],cy_-C[1]); i_,j_=((cx_-GLW[0])/GLW[2]).astype(int).clip(0,n_-1),((GLW[1]-cy_)/GLW[2]).astype(int).clip(0,n_-1); s_=np.nonzero((d_>ac_.get('min',500))&(d_<ac_.get('range',5000))&(GLW[4][j_,i_]>.55)&(r_.random(len(d_))<ac_['share'])&(B['h']>8))[0]
        if 'woodpoly' in V: s_=s_[~shapely.contains_xy(shapely.Polygon([np.array(ll2xy(*q_),float)-O[:2] for q_ in V['woodpoly']]),cx_[s_],cy_[s_])]
        cs_=[hx(v_) for v_ in((0xe8f0ff,0xff6fb4,0xff3ad0,0xff2a24,0x36f0d8,0x4a6cff,0xffb050) if V.get('accentcol') else (0xe8f0ff,0xffdcae,0xfff0dc,0xffd8a0,0xf4f6ff,0xffe8c8,0xffc88a))]; pr_=ac_.get('mix',[.24,.17,.12,.19,.10,.12,.06]); s_=s_[np.hypot(cx_[s_]+O[0]-ll2xy(*ac_['at'][:2])[0],cy_[s_]+O[1]-ll2xy(*ac_['at'][:2])[1])<ac_['at'][2]] if 'at' in ac_ else s_; Q_=np.zeros(len(s_),q.dtype); Q_['n'][:,2]=-1; Q_['k']=2; Q_['r']=.5
        for t_,b_ in enumerate(s_): e_=B[b_]; g_=BR[e_['ring0']]; v_=np.asarray(BV[g_[0]:g_[0]+g_[1]]).astype('f8')-O[:2]; w_=v_[np.hypot(*(v_-C[:2]).T).argmin()]; u_=np.array(C[:2])-w_; w_=w_+u_/np.hypot(*u_)*1.6; ro_=r_.random()<.22 and e_['h']<90; Q_['p'][t_]=[*w_,float(zat(w_[:1],w_[1:2])[0])+(e_['h']+1.5 if ro_ else r_.uniform(4,11))]; c_=cs_[r_.choice(7,p=pr_)]; Q_['e'][t_]=np.array(c_)/max(np.max(c_),.01)*r_.lognormal(0,.6)*ac_.get('level',7.)*min(1.,(d_[b_]/1100)**1.5)
        if 'from' in ac_: Q_=Q_[np.hypot(Q_['p'][:,0]-C[0],Q_['p'][:,1]-C[1])>ac_['from']]     # none near the camera; the others stay as they are
        LG.append(Q_); log('small coloured lights',len(Q_))
log('lamps',len(q),'on bridges',sum(len(k_) for k_ in BRL))
# ---------------------------------------------------------------- signs
txt=pq.read_table(D+'signs.parquet').to_pydict(); import re; txt['zh']=['7'+z_ if z_ and z_.startswith('天连锁酒店') else z_ for z_ in txt['zh']]   # the clean-up of the names had taken the 7 of 7天连锁酒店 (7 Days Inn) for a number
SG=SG[[t<0 or not re.search(r'\bDr\b|\bDoctor\b|Solicitor|醫生|医生|醫師|医师|牙醫|牙医|律師|律师|^.{2,4}(中醫|中医|牙科|跌打|骨傷|醫務所|診所)',(txt['zh'][t] or '')+' '+(txt['en'][t] or '')) for t in SG['tid'].tolist()]]   # no practices under the name of a private person
ins_=np.load(D+'signs_inside.npy'); k_=(SG['tid']>=0)&(ins_[np.maximum(SG['tid'],0)]>0); a_=k_&(SG['q']==1); a_&=~((np.hypot(SG['x']-O[0]-C[0],SG['y']-O[1]-C[1])<V.get('boardnear',400))&(SG['w']*SG['h']>.8)&(SG['kind']<4)); SG['tid'][a_]=-1; log('names of shops inside buildings: left out',int((k_&~a_).sum()),'surveyed panels without the name',int(a_.sum())); SG=SG[~(k_&~a_)]
if len(HIDB): # signs of a building that is left out go with it
    q_=np.isin(SG['bld'].astype(np.int64),HIDB); SG=SG[~q_]; log('signs of buildings left out',int(q_.sum()))
if V.get('noscreens'): SG=SG[~(((SG['kind']==3)&(SG['tid']<0))|(SG['flags']&32>0))]   # display surfaces without a known content, placed by rule
if V.get('nosign'): SG=SG[[t<0 or not re.search('|'.join(V['nosign']),((txt['zh'][t] or '')+' '+(txt['en'][t] or '')).strip()) for t in SG['tid'].tolist()]]   # names left out in this view
MN_=[]   # names that the official model itself shows on its walls: plain letters in their place and size
for sl_,x_,y_,zb_,ro_ in LMW:
    for r_ in landmark_walls.NAMES.get(sl_,()):
        n_=np.array(r_['n'],float)/np.hypot(*r_['n']); R_=np.array([[np.cos(ro_),-np.sin(ro_)],[np.sin(ro_),np.cos(ro_)]]); p_=R_@(np.array([-n_[1],n_[0]])*r_['s']+n_*(r_['off']+.10)); n_=R_@n_; q_=np.zeros(1,SG.dtype)[0]
        for k_,v_ in dict(x=p_[0]+x_+O[0],y=p_[1]+y_+O[1],z=r_['z']+zb_,nx=n_[0],ny=n_[1],w=r_['w'],h=r_['h'],kind=0,bg=r_['bg'],fg=r_['fg'],lb=r_['lb'],lf=r_['lf'],flags=0,tid=len(txt['en']),bld=-1,q=0).items(): q_[k_]=v_
        c_=(np.array(r_['bg'])/255.)**2.2*r_['lb']; q_['r'],q_['g'],q_['b']=c_
        for k_,v_ in dict(zh='',en=r_['text'],src='model:'+sl_,group=6,region=1).items():
            if k_ in txt: txt[k_].append(v_)
        MN_.append(q_)
if MN_: SG=np.concatenate([SG,np.array(MN_,SG.dtype)]); log('names from the official model',len(MN_))
if len(SG): SG=SG[[t<0 or bool((txt['zh'][t] or '').strip()) or not re.fullmatch(r'(\S+ ){0,3}(Branch|Shop|Store|Office)( \S{1,3})?',(txt['en'][t] or '').strip()) for t in SG['tid'].tolist()]]   # 'Mongkok Branch' is no name

# harbour signs on towers whose official photograph already carries lettering: a panel in the photograph becomes a lit box of the same size, place and wording, other lettering in the photograph stays alone
HP_={'PRUDENTIAL':(0.,-3.1,70.6,8.7,'保誠保險','',(0,140,185),(62,78,92),1.5,.2),'AIA':(-4.25,9.3,20.5,7.7,'友邦保險','',(10,150,165),(112,48,68),1.2,.3),'FWD':(0.,.8,46.5,10.1,'','FWD',(120,126,140),None,.05,None)}   # along the wall, up, width, height, text, colours, light
hb_={t:txt['en'][t] for t in range(len(txt['en'])) if txt['src'][t]=='harbour'}; dr_=np.zeros(len(SG),bool)
for j in np.nonzero(np.isin(SG['tid'],list(hb_)))[0]:
    n_=hb_[int(SG['tid'][j])]
    if n_ in('CITIC','ICBC','Standard Chartered','YF LIFE'): SG['flags'][j]|=128     # by day the letters of the photograph, at night these in light
    SG['lf'][j]=min(float(SG['lf'][j]),13.)     # letters keep their colour and do not drown in their own glare
    if n_=='HSBC': SG['x'][j]+=SG['nx'][j]*3.+SG['ny'][j]*1.4; SG['y'][j]+=SG['ny'][j]*3.-SG['nx'][j]*1.4     # in front of the hangers of the facade, or they cut the last letter
    if n_ in HP_:
        o_,up_,w_,h_s,zh_,e_n,bg_,fg_,lb_,lf_=HP_[n_]; SG['x'][j]+=-SG['ny'][j]*o_; SG['y'][j]+=SG['nx'][j]*o_; SG['z'][j]+=up_; SG['w'][j]=w_; SG['h'][j]=h_s; SG['bg'][j]=bg_; SG['lb'][j]=lb_; SG['flags'][j]&=247; txt['zh'][int(SG['tid'][j])]=zh_; txt['en'][int(SG['tid'][j])]=e_n
        if fg_: SG['fg'][j]=fg_; SG['lf'][j]=lf_
SG=SG[~dr_]

en_=pq.read_table(D+'entrances.parquet').to_pydict(); ENT=[]; ex=[]
for i,(x_,y_) in enumerate(zip(en_['x'],en_['y'])):
    x_-=O[0]; y_-=O[1]
    if np.hypot(x_-C[0],y_-C[1])>1500 or not infr(np.float64(x_),np.float64(y_),20.): continue
    dr=en_['dir_in'][i]; st_=en_['station_near'][i] or ''; se=en_['station_near_en'][i] or ''; zh_=st_[:-len(se)].strip() if se and st_.endswith(se) else st_.split(' ')[0]; ENT.append([x_,y_,dr if dr is not None and np.isfinite(dr) else np.nan,zh_,se,en_['ref'][i] or ''])
def entsigns():
    """plain name boards over the exits; dark board, white letters"""
    for x_,y_,dr,zh_,se,rf in ENT:
        if not zh_: continue
        d_=np.array([np.cos(np.radians(dr)),np.sin(np.radians(dr))]); q=np.zeros(1,SG.dtype); q['x'],q['y'],q['z']=x_+O[0]-d_[0]*3.52,y_+O[1]-d_[1]*3.52,zat(x_,y_)[0]+3.35; q['nx'],q['ny']=-d_; q['w'],q['h']=3.2,.62; q['bg']=(34,38,44); q['fg']=(250,250,246); q['lb'],q['lf']=.05,2.2; q['tid']=len(txt['zh']); q['bld']=-1; txt['zh'].append((zh_+' '+rf).strip()); txt['en'].append((se+(' Exit '+rf if rf else '')).strip()); txt['region'].append(region); ex.append(q)

# roads near the camera as geometry: orientation of exits, kerbs, railings, people
RN=[];RP=[]
for i in qbox([lib[0]-O[0],lib[1]-O[1],lib[2]-O[0],lib[3]-O[1]],C[0]-1500,C[1]-1500,C[0]+1500,C[1]+1500):
    if lif[i]&3 or lic[i] not in(1,2,3,4,5,6,7,8,10,14,15,16,17): continue
    p=np.asarray(LV[LI['v0'][i]:LI['v0'][i]+LI['nv'][i],:2]).astype('f8')-O
    if len(p)>1 and infr(p[:,0],p[:,1],30.,mx=1500.).any(): RN.append(shapely.LineString(p)); RP.append(int(i))
car=[g for g,i in zip(RN,RP) if lic[i] not in(8,10)]; RT=shapely.STRtree(car) if car else None
for e_ in ENT:
    if not np.isfinite(e_[2]):
        if RT is None: e_[2]=0.; continue
        p=shapely.Point(e_[0],e_[1]); g=car[RT.nearest(p)]; s_=g.project(p); a_,b_=np.array(g.interpolate(max(s_-2,0)).coords[0]),np.array(g.interpolate(s_+2).coords[0]); e_[2]=float(np.degrees(np.arctan2(*(b_-a_)[::-1])))+(180 if int(abs(e_[0]))%2 else 0)
if HKS: # street-name plates at their surveyed place: white plate, black letters, two legs
    nm_=pq.read_table(D+'hks_pt_names.parquet').to_pydict(); h_=np.array(nm_['i']); X_,Y_=HPI['x'][h_]-O[0],HPI['y'][h_]-O[1]
    rl_=HKS.lines(O,C,123,460.,2.); rk_=cKDTree(rl_[:,:2]) if len(rl_) else None
    for j_ in np.nonzero((HPI['cls'][h_]==51)&(np.hypot(X_-C[0],Y_-C[1])<450)&infr(X_,Y_,10.)&np.isfinite(HPA['dir'][h_]))[0]:
        if not nm_['name'][j_]: continue
        a_=np.radians(float(HPA['dir'][h_[j_]]))
        if rk_ is not None and np.hypot(X_[j_]-C[0],Y_[j_]-C[1])<200: # railings neither run through the plate nor between it and the camera: the shortest move that does it
            P_=np.array([X_[j_],Y_[j_]]); k_=[i_ for i_ in rk_.query_ball_point(P_,6.)]
            if k_:
                r_=rl_[k_]; RL_=shapely.union_all([shapely.LineString([a_2-t_2*l_2,a_2+t_2*l_2]) for a_2,t_2,l_2 in zip(r_[:,:2],r_[:,2:4],r_[:,4]+.02)]); w_=min(1.0+.055*len(nm_['name_en'][j_] or ''),2.2)/2; e_=np.array([np.cos(a_),np.sin(a_)]); n_=np.array([-e_[1],e_[0]])
                def bad_(p_): sg_=shapely.LineString([p_-e_*w_,p_+e_*w_]); v_=(C-p_)/max(np.hypot(*(C-p_)),1e-6); return sg_.distance(RL_)<.16 or any(shapely.LineString([p_+e_*w_*k,p_+e_*w_*k+v_*3.]).intersects(RL_) for k in(-1,-.5,0,.5,1))
                if bad_(P_):
                    c_=[(np.hypot(u_,1.4*v_2),u_,v_2) for u_ in np.arange(-3,3.01,.25) for v_2 in np.arange(-2.5,2.51,.25)]; c_=[P_+e_*u_+n_*v_2 for _,u_,v_2 in sorted(c_)]; c_=[p_ for p_ in c_ if not bad_(p_) and (gcls(np.array([p_[0]+e_[0]*k*w_ for k in(-1,0,1)]),np.array([p_[1]+e_[1]*k*w_ for k in(-1,0,1)]))==5).all()]
                    if c_: X_[j_],Y_[j_]=c_[0]; nmv_pl=1+globals().get('nmv_pl',0)
        q=np.zeros(1,SG.dtype); q['x'],q['y'],q['z']=X_[j_]+O[0],Y_[j_]+O[1],zat(X_[j_],Y_[j_])[0]+.92; q['nx'],q['ny']=-np.sin(a_),np.cos(a_); q['w'],q['h']=min(1.0+.055*len(nm_['name_en'][j_] or ''),2.2),.36; q['bg']=(238,238,234); q['fg']=(20,20,22); q['flags']=1; q['tid']=len(txt['zh']); q['bld']=-1; txt['zh'].append(nm_['name'][j_]); txt['en'].append(nm_['name_en'][j_] or ''); txt['region'].append(1); ex.append(q); PL.append((float(X_[j_]),float(Y_[j_]),a_,float(q['w'][0])))
    log('street-name plates',len(PL),'moved clear of railings',globals().get('nmv_pl',0))
entsigns(); SG=np.concatenate([SG,*ex]) if ex else SG
bg=None
def bldmask(x,y,res=2.):
    global bg
    if bg is None:
        n=6000; x0,y1=C[0]+hv[0]*4500-n*res/2,C[1]+hv[1]*4500+n*res/2; k=np.nonzero(bd<9500)[0]; sh=[]
        for i in k: s=st[rq0[i]]; e_=st[rq0[i]+1]; sh.append(shapely.Polygon(PV[s:e_]))
        bg=(x0,y1,res,rasterize(sh,(n,n),transform=from_origin(x0,y1,res,res),dtype='u1',all_touched=True) if sh else np.zeros((n,n),'u1'))
    x0,y1,res,a=bg; i=((x-x0)/res).astype(int); j=((y1-y)/res).astype(int); o=np.zeros(len(x),bool); k=(i>=0)&(j>=0)&(i<a.shape[1])&(j<a.shape[0]); o[k]=a[j[k],i[k]]>0; return o
# boards by rule: none on official photographs of a wall above 6 m (the real lettering is in the photograph), none larger than 8 x 5 m except for stores and hotels
hs_=np.hypot(SG['x']-O[0]-C[0],SG['y']-O[1]-C[1]); rl_=np.nonzero((SG['q']>=2)&(SG['tid']>=0)&(SG['flags']&8==0)&(hs_<700))[0]
if len(rl_):
    big=[j for j in rl_ if (SG['w'][j]>8 or SG['h'][j]>5) and SG['kind'][j]!=1 and not any(w in (txt['zh'][SG['tid'][j]] or '')+(txt['en'][SG['tid'][j]] or '').lower() for w in('百貨','酒店','商場','department','hotel','mall','sogo'))]
    for j in big: k_=min(8/SG['w'][j],5/SG['h'][j],1.); SG['w'][j]*=k_; SG['h'][j]*=k_
    xt=np.concatenate(XT) if XT else np.zeros((0,3,3)); up6=[j for j in rl_ if SG['kind'][j] in(0,2,3) and not SG['flags'][j]&1 and SG['z'][j]-zat(SG['x'][j:j+1]-O[0],SG['y'][j:j+1]-O[1])[0]>6]; off=[]
    if len(xt) and up6:
        a_,e1,e2=xt[:,0],xt[:,1]-xt[:,0],xt[:,2]-xt[:,0]; nn_=np.cross(e1,e2); ln=np.linalg.norm(nn_,axis=1); ok_=(ln>1e-6); a_,e1,e2,nn_,ln=a_[ok_],e1[ok_],e2[ok_],nn_[ok_],ln[ok_]; nn_=nn_/ln[:,None]; d11,d12,d22=(e1*e1).sum(1),(e1*e2).sum(1),(e2*e2).sum(1); dt=d11*d22-d12*d12
        for j in up6:
            p_=np.array([SG['x'][j]-O[0],SG['y'][j]-O[1],SG['z'][j]]); w_=p_-a_; c_=np.nonzero(np.abs((w_*nn_).sum(1))<1.2)[0]; w1,w2=(w_[c_]*e1[c_]).sum(1),(w_[c_]*e2[c_]).sum(1); u_=(d22[c_]*w1-d12[c_]*w2)/dt[c_]; v_=(d11[c_]*w2-d12[c_]*w1)/dt[c_]
            if ((u_>-.02)&(v_>-.02)&(u_+v_<1.02)).any(): off.append(j)
    log('rule boards: made smaller',len(big),'taken off photographed walls',len(off)); SG=np.delete(SG,off) if off else SG
if V.get('farboards'): # far waterfronts: names of single shops and offices keep the size of a shop sign, panels without a known text stay away
    d_=np.hypot(SG['x']-O[0]-C[0],SG['y']-O[1]-C[1]); k_=(d_>=V['farboards'])&(SG['flags']&8==0)&~np.isin(SG['tid'],list(hb_)); f_=np.minimum(1.,np.where(np.isin(SG['kind'],(0,2)),1.8,2.6)/np.maximum(SG['h'],1e-3))
    f_=np.where(SG['h']>SG['w'],np.minimum(1.,7./np.maximum(SG['h'],1e-3)),f_); c_=k_&(f_<1)&(SG['kind']!=4)&(SG['tid']>=0); SG['w'][c_]*=f_[c_]; SG['h'][c_]*=f_[c_]; o_=k_&(SG['kind']==3)&(SG['tid']<0)&(SG['w']*SG['h']>12); SG=SG[~o_]; log('far boards made smaller',int(c_.sum()),'without text left out',int(o_.sum()))
# projecting signs that reach into a building move out along their own plane until they stand free; what then still cuts a wall goes
xa=np.concatenate(XA) if XA else np.zeros((0,3,3)); lo_,hi_=xa.min(1),xa.max(1); nmv=nct=0; gone=[]
for j in np.nonzero((SG['flags']&1>0)&(SG['w']>.8)&(np.hypot(SG['x']-O[0]-C[0],SG['y']-O[1]-C[1])<300))[0] if len(xa) else ():
    for it_ in range(3):
      p_=np.array([SG['x'][j]-O[0],SG['y'][j]-O[1],SG['z'][j]]); w_=float(SG['w'][j]); u_=np.array([-SG['ny'][j],SG['nx'][j],0.]); h_=float(SG['h'][j]); k_=np.nonzero(((lo_<p_+[w_,w_,h_/2])&(hi_>p_-[w_,w_,h_/2])).all(1))[0]
      if not len(k_): break
      q_=xa[k_]; e1,e2=q_[:,1]-q_[:,0],q_[:,2]-q_[:,0]; cut=[]   # crossings of the plane of the board, along its width
      for dz in(-.42,-.15,.15,.42):
          o_=p_+[0,0,dz*h_]; pv=np.cross(u_,e2); dt=(e1*pv).sum(1); g_=np.abs(dt)>1e-9; iv=1/np.where(g_,dt,1); tv=o_-q_[:,0]; a_=(tv*pv).sum(1)*iv; qv=np.cross(tv,e1); b_=(u_*qv).sum(1)*iv; tt_=(e2*qv).sum(1)*iv; cut+=list(tt_[g_&(a_>=0)&(b_>=0)&(a_+b_<=1)&(np.abs(tt_)<w_/2)])
      cz_=[]; pz_=q_[:,0]; e2z=np.stack([-e2[:,1],e2[:,0],np.zeros(len(e2))],1); dtz=(e1*e2z).sum(1); gz=np.abs(dtz)>1e-9; ivz=1/np.where(gz,dtz,1)   # crossings along its height: jutting floors
      for du in(-.4,-.1,.2,.42):
          tv=p_+u_*(du*w_)-pz_; a_=(tv*e2z).sum(1)*ivz; qv=np.cross(tv,e1); b_=qv[:,2]*ivz; tt_=(e2*qv).sum(1)*ivz; cz_+=list(tt_[gz&(a_>=0)&(b_>=0)&(a_+b_<=1)&(np.abs(tt_)<h_/2)])
      if cz_ and h_>1.6 and it_<2:
          lo2,hi2=min(cz_)+h_/2,h_/2-max(cz_); fr2=max(lo2,hi2)-.08   # free height below or above
          if fr2<max(.28*h_,.8): gone.append(j); break
          SG['z'][j]+=(-(h_-fr2)/2 if lo2>=hi2 else (h_-fr2)/2); SG['h'][j]=fr2; nct+=1; h_=fr2; p_[2]=SG['z'][j]; continue   # look again along its width
      if not cut: break
      a0,a1=min(cut),max(cut); left_,right_=a0+w_/2,w_/2-a1   # free width on either side
      if max(left_,right_)<.35*w_: gone.append(j); break
      mv_=-(w_-left_)-.08 if left_>right_ else (w_-right_)+.08; SG['x'][j]+=u_[0]*mv_; SG['y'][j]+=u_[1]*mv_; nmv+=1; break
if gone: SG=np.delete(SG,gone)
XN_=brackets.Near(xa); SG,a_,b_=brackets.settle(SG,XN_,C,O,250.,bldmask); log('projecting signs set to their wall',a_,'without a wall, left out',b_)
for a_ in V.get('signsout',()): q_=np.array(ll2xy(*a_[:2]),float).ravel(); k_=np.hypot(SG['x']-q_[0],SG['y']-q_[1])>a_[2]; log('sign inside a canopy left out',int((~k_).sum())); SG=SG[k_]   # single signs that would stand inside a surveyed canopy: [lon,lat,radius]
log('signs pulled out of model walls',nmv,'cut to the free height',nct,'dropped',len(gone)); del XA,xa,lo_,hi_
# large official panels: the size is surveyed, the name next to it is only the nearest shop, so they stay without lettering unless it is a store or hotel
bg_=np.nonzero((SG['q']==1)&(SG['tid']>=0)&((SG['w']>8)|(SG['h']>5.5))&(SG['kind']!=1)&(SG['flags']&8==0))[0]
for j in bg_:
    if not any(w in (txt['zh'][SG['tid'][j]] or '')+(txt['en'][SG['tid'][j]] or '').lower() for w in('百貨','酒店','商場','department','hotel','mall','sogo')): SG['tid'][j]=-1; SG['lb'][j]=min(SG['lb'][j],1.2)
txt['en']=[re.sub(r'\s*[<>〈〉|_*#~]+\s*',' ',q).strip() if q and re.search(r'[<>〈〉|_*#~]',q) else q for q in txt['en']]
log('large official panels without lettering',int((SG['tid'][bg_]<0).sum()))
ip_=np.nonzero((SG['flags']&1>0)&(SG['w']>.8)&(np.hypot(SG['x']-O[0]-C[0],SG['y']-O[1]-C[1])<600))[0]
if len(ip_):
    k_=np.nonzero(bd<620)[0]; fm_=rasterize([shapely.Polygon(PV[st[rq0[i]]:st[rq0[i]+1]]) for i in k_],(3000,3000),transform=from_origin(C[0]-600,C[1]+600,.4,.4),dtype='u1') if len(k_) else np.zeros((3000,3000),'u1')
    def fmask(x,y): i=((x-C[0]+600)/.4).astype(int); j=((C[1]+600-y)/.4).astype(int); k=(i>=0)&(j>=0)&(i<3000)&(j<3000); o=np.zeros(len(x),bool); o[k]=fm_[j[k],i[k]]>0; return o
    u_=np.linspace(-.46,.46,13); ux,uy=-SG['ny'][ip_],SG['nx'][ip_]; w_=SG['w'][ip_]; X_,Y_=SG['x'][ip_]-O[0],SG['y'][ip_]-O[1]; ins=lambda X,Y: fmask((X[:,None]+ux[:,None]*w_[:,None]*u_).ravel(),(Y[:,None]+uy[:,None]*w_[:,None]*u_).ravel()).reshape(-1,13)
    m0=ins(X_,Y_); f0=m0.mean(1); si=np.sign(((~m0)*u_).sum(1)*(1) - (m0*u_).sum(1)); mv=np.where(f0>.10,f0*w_+.3,0)*np.where(si==0,1,si); X2,Y2=X_+ux*mv,Y_+uy*mv; f2=ins(X2,Y2).mean(1); use=f2<f0; SG['x'][ip_]=np.where(use,X2,X_)+O[0]; SG['y'][ip_]=np.where(use,Y2,Y_)+O[1]; bad=np.minimum(f0,f2)>.35
    SG=np.delete(SG,ip_[bad&(SG['w'][ip_]*SG['h'][ip_]>6)]); log('signs moved out of walls',int((mv!=0).sum()),'dropped',int((bad&(w_*1>0)).sum()))
# two boards in the same plane never cover each other: the surveyed one stays, among equals the larger one
from scipy.spatial import cKDTree
i_=np.nonzero((np.hypot(SG['x']-O[0]-C[0],SG['y']-O[1]-C[1])<700)&(SG['kind']!=4))[0]; i_=i_[np.lexsort((-SG['w'][i_]*SG['h'][i_],SG['q'][i_]))]; go_=np.zeros(len(SG),bool)
if len(i_)>1:
    pr_=cKDTree(np.c_[SG['x'][i_],SG['y'][i_],SG['z'][i_]]).query_pairs(12.,output_type='ndarray'); pr_.sort(1); a_,b_=i_[pr_[:,0]],i_[pr_[:,1]]; dx_,dy_,dz_=(SG[k_][b_]-SG[k_][a_] for k_ in 'xyz'); nx_,ny_=SG['nx'][a_],SG['ny'][a_]
    su_=np.abs(-dx_*ny_+dy_*nx_); ov_=np.minimum((SG['w'][a_]+SG['w'][b_])/2-su_,np.minimum(SG['w'][a_],SG['w'][b_])); oh_=np.minimum((SG['h'][a_]+SG['h'][b_])/2-np.abs(dz_),np.minimum(SG['h'][a_],SG['h'][b_]))
    k_=(np.abs(nx_*SG['nx'][b_]+ny_*SG['ny'][b_])>.94)&(np.abs(dx_*nx_+dy_*ny_)<.7)&(ov_>0)&(oh_>0); k_&=ov_*oh_>.12*np.minimum(SG['w'][a_]*SG['h'][a_],SG['w'][b_]*SG['h'][b_])
    # boards at an angle that run through each other (a root that only touches the other one is no crossing)
    ax_,ay_,bx_,by_=-ny_,nx_,-SG['ny'][b_],SG['nx'][b_]; de_=ax_*by_-ay_*bx_; de_=np.where(np.abs(de_)<.3,np.nan,de_); sa_=np.abs((dx_*by_-dy_*bx_)/de_); sb_=np.abs((dx_*ay_-dy_*ax_)/de_); x_=(sa_<SG['w'][a_]/2-.3)&(sb_<SG['w'][b_]/2-.3)&(oh_>.25); k_|=x_
    # hanging boards one close behind the other: only one stays, rather the one with a name
    nm_=np.array([bool(q_>=0 and (txt['zh'][q_] or txt['en'][q_])) for q_ in SG['tid']]); c_=(SG['flags'][a_]&SG['flags'][b_]&1>0)&(np.abs(nx_*SG['nx'][b_]+ny_*SG['ny'][b_])>.94)&(np.abs(dx_*nx_+dy_*ny_)<1.7)&(ov_*oh_>.35*np.minimum(SG['w'][a_]*SG['h'][a_],SG['w'][b_]*SG['h'][b_]))&(ov_>0)&(oh_>0)
    for u_,v_ in sorted(zip(pr_[c_,0],pr_[c_,1])):
        if not (go_[i_[u_]] or go_[i_[v_]]): go_[i_[u_ if nm_[i_[v_]] and not nm_[i_[u_]] else v_]]=True
    for u_,v_ in sorted(zip(pr_[k_,0],pr_[k_,1])):
        if not go_[i_[u_]]: go_[i_[v_]]=True
log('boards covered or crossed by another one, dropped',int(go_.sum()),'of',len(i_),'surveyed',int((go_&(SG['q']==1)).sum())); SG=SG[~go_]
SG=SG[np.argsort(np.hypot(SG['x']-O[0]-C[0],SG['y']-O[1]-C[1]))]; sd_=np.hypot(SG['x']-O[0]-C[0],SG['y']-O[1]-C[1]); NF='/usr/share/fonts/opentype/noto/'; FI={'hk':3,'sc':2} ; fc={}
def font(face,sz,reg_):
    k=(face,sz,reg_)
    if k not in fc: fc[k]=ImageFont.truetype(NF+face,sz,index=3 if reg_ in(1,2) else 2)
    return fc[k]
AW=4096; at=np.zeros((V.get('atlas',8192),AW),'u1'); shx=shy=shh=0; sg=np.zeros(len(SG),dtype=[('c','f4',3),('u','f4',3),('v','f4',3),('n','f4',3),('r','f4',4),('be','f4',3),('fe','f4',3),('bc','f4',3),('fc','f4',3),('fl','u4'),('k','u4')]); full=False; nd=0
# light fronts from own observation: they take their place in the atlas first
import fronts; FR_,FL_=fronts.load(sys.argv[2],C,O); FS=np.zeros(len(FR_),sg.dtype)
for j,(d_,r_) in enumerate(FR_):
    im,g_=fronts.image(r_,min(1.4/(d_*pix),60.,2000/max(r_['w'],r_['h']))); hh,ww=im.shape
    if r_.get('flat'): X_,Y_=np.meshgrid(((np.arange(ww)+.5)/ww-.5)*r_['w'],(.5-(np.arange(hh)+.5)/hh)*r_['h']); q_=np.array([r_['n'][1],-r_['n'][0]]); x_,y_=r_['c'][0]-O[0]+q_[0]*X_+r_['n'][0]*Y_,r_['c'][1]-O[1]+q_[1]*X_+r_['n'][1]*Y_; im=np.where(np.any([bldmask((x_+a_).ravel(),(y_+b_).ravel(),1.) for a_,b_ in((0,0),(1.2,0),(-1.2,0),(0,1.2),(0,-1.2))],0).reshape(im.shape),0,im).astype('u1')   # lights on the ground end at the buildings
    if shx+ww>AW: shx=0; shy+=shh+1; shh=0
    if shy+hh>at.shape[0]//2: break
    at[shy:shy+hh,shx:shx+ww]=im; FS['r'][j]=(shx,shy,ww,hh); shx+=ww+1; shh=max(shh,hh); FS['c'][j]=[r_['c'][0]-O[0],r_['c'][1]-O[1],r_['c'][2]]; nx_,ny_=r_['n']
    if r_.get('flat'): FS['n'][j]=[0,0,1]; FS['u'][j]=[ny_*r_['w']/2,-nx_*r_['w']/2,0]; FS['v'][j]=[nx_*r_['h']/2,ny_*r_['h']/2,0]
    else: FS['n'][j]=[nx_,ny_,0]; FS['u'][j]=[-ny_*r_['w']/2,nx_*r_['w']/2,0]; FS['v'][j]=[0,0,r_['h']/2]
    fe_,be_=np.array(r_['fe'],float),np.array(r_.get('be',[0,0,0]),float); FS['fe'][j]=fe_*g_; FS['be'][j]=be_; FS['fc'][j]=np.clip(fe_/max(fe_.max(),1e-6)*.4,.02,1); FS['bc'][j]=np.clip(be_/max(be_.max(),1e-6)*.3,.02,1) if be_.max()>0 else .03; FS['fl'][j]=(24 if r_.get('free') else 16)|(64 if r_.get('free') and r_['id']!='kowloon gold tower' and not r_.get('flat') and r_.get('pat') and r_['pat'][0][0] in('bars','hbars','dots','bands','slits','slants','organ') else 0)|(128 if r_.get('free') and max(be_)<=0 and r_.get('pat') and not any(q_[0] in('text','seg') for q_ in r_['pat']) else 0); FS['k'][j]=r_.get('k',4)
    if r_.get('box'): # dark steel case around a lit panel; panels above a roof stand on posts
        b_=max(.35,1.5*d_*pix); cs_,sn_=-ny_,nx_; q_=FS['c'][j].astype(float); m_=pm((.045,.045,.05)); obox(np.array([[q_[0]-nx_*.45,q_[1]-ny_*.45,q_[2]]]),[[r_['w']/2+b_,.32,r_['h']/2+b_]],cs_,sn_,m_)
        if r_['box']==2: n_=max(2,int(r_['w']/5)); s_=(np.arange(n_)+.5)/n_*r_['w']-r_['w']/2; obox(np.stack([q_[0]-nx_*.45+cs_*s_,q_[1]-ny_*.45+sn_*s_,np.full(n_,q_[2]-r_['h']/2-b_-3.)],1),np.tile([[.16,.16,3.]],(n_,1)),cs_,sn_,m_)
FS=FS[(FS['r'][:,2]>0)]; log('light fronts',len(FS))
def lines(z):
    """characters of a name in lines of two to four, the longer ones last: never a single character alone"""
    n=len(z); k=max(2,-(-n//4)); a,r=divmod(n,k); o=[]; i=0
    for j in range(k): m=a+(j>=k-r); o.append(z[i:i+m]); i+=m
    return o
def sign_im(z,e,w,h,pxm,vert,reg_,seed,free):
    W,Hh=max(4,int(w*pxm)),max(4,int(h*pxm)); im=Image.new('L',(W,Hh),0); d=ImageDraw.Draw(im); face=['NotoSansCJK-Bold.ttc','NotoSansCJK-Black.ttc','NotoSansCJK-Medium.ttc','NotoSerifCJK-Black.ttc','NotoSerifCJK-Bold.ttc'][seed%5]; mg=.94 if free else .84
    def fit(t,bw,bh,cx_,cy_):
        s=int(min(bh*.86,200)); 
        if s<4: return
        f=font(face,s,reg_); b=d.textbbox((0,0),t,font=f); tw,th=b[2]-b[0],b[3]-b[1]
        if tw>bw or th>bh: s=max(4,int(s*min(bw/max(tw,1),bh/max(th,1)))); f=font(face,s,reg_); b=d.textbbox((0,0),t,font=f); tw,th=b[2]-b[0],b[3]-b[1]
        d.text((cx_-tw/2-b[0],cy_-th/2-b[1]),t,fill=255,font=f)
    if vert and z:
        eh=0 if not e or free else .10; ch=Hh*(1-eh)*.94/len(z)
        for i,c in enumerate(z): fit(c,W*.84,ch*.95,W/2,Hh*.03+ch*(i+.5))
        if eh: fit(e,W*.9,Hh*eh*.7,W/2,Hh*(1-eh/2-.01))
    elif not free and h>w*.9 and max(len(z or ''),len(e or ''))>3 and Hh>24: # upright boards: one word or a few characters per line
        L=(z and lines(z)) or [q for q in e.split(' ') if q]; L=[' '.join(L[i::1]) if i==4 else q for i,q in enumerate(L[:5])]; lh=min(Hh*.80/len(L),W*.36); t0_=Hh/2-lh*len(L)/2
        for i,q in enumerate(L): fit(q,W*mg,lh*.92,W/2,t0_+lh*(i+.5))
    elif z and e and Hh>18 and (not free or w/h<6.5): fit(z,W*mg,Hh*.56,W/2,Hh*.37); fit(e,W*mg,Hh*.24,W/2,Hh*.80)
    elif not free and not z and Hh>24 and w<2.6*h and len(e.split())>1 and len(e)>8: # a compact board with an English name: two lines that fill it
        q=e.split(); i=min(range(1,len(q)),key=lambda i: max(len(' '.join(q[:i])),len(' '.join(q[i:])))); fit(' '.join(q[:i]),W*mg,Hh*.36,W/2,Hh*.30); fit(' '.join(q[i:]),W*mg,Hh*.36,W/2,Hh*.70)
    else: fit(z or e,W*mg,Hh*(.98 if free else .74),W/2,Hh/2)
    return np.asarray(im)
lin=lambda c: np.where(c/255.<=.04045,c/255./12.92,((c/255.+.055)/1.055)**2.4)
zg_=zat(SG['x']-O[0],SG['y']-O[1]); SG['z']=np.where(np.isin(SG['kind'],(0,1,2))&(SG['z']-zg_>24),zg_+8+(SG['tid']%13)*1.2,SG['z']); sg['c']=np.c_[SG['x']-O[0],SG['y']-O[1],SG['z']]; n=np.c_[SG['nx'],SG['ny'],np.zeros(len(SG))]; sg['n']=n; sg['u']=np.c_[-n[:,1],n[:,0],np.zeros(len(SG))]*(SG['w']/2)[:,None]; sg['v'][:,2]=SG['h']/2; assert len(sg)==0 or (np.cross(sg['u'],sg['v'])*sg['n']).sum(1).min()>=0,'mirrored lettering'; bgc,fgc=lin(SG['bg'].astype(float)),lin(SG['fg'].astype(float)); sg['be']=bgc*SG['lb'][:,None]; sg['fe']=fgc*SG['lf'][:,None]; sg['bc']=bgc; sg['fc']=fgc; gb_=np.where((sd_>1200)&((SG['w']*SG['h']>30)|((SG['kind']==4)&(SG['w']*SG['h']>12)))&(SG['lb']+SG['lf']<9),float(V.get('signgain',1.)),1.)[:,None]; sg['be']*=gb_; sg['fe']*=gb_; sg['fl']=SG['flags']; sg['k']=SG['kind']
IMS=[]; npx_=0; TXO=[]
for j in range(len(SG)):
    t=int(SG['tid'][j]); 
    if t<0: continue
    w_,h__=float(SG['w'][j]),float(SG['h'][j]); pxm=min(1.4/(sd_[j]*pix),75. if w_*h__>4 else 220.,640/max(w_,h__))
    if h__*pxm<4 and not SG['flags'][j]&8: continue
    im=sign_im(txt['zh'][t],txt['en'][t],w_,h__,max(pxm,(13 if SG['kind'][j]==4 else 9)/h__),bool(SG['flags'][j]&2),txt['region'][t],int(SG['bld'][j])*31+t,bool(SG['flags'][j]&8)); hh,ww=im.shape
    neon_=bool(V.get('neon') and SG['kind'][j] in(1,2) and SG['bg'][j].max()<90 and min(hh,ww)>12)
    if neon_: # tube along the edge: the text is set inside it; boards under 0.7 m get no tube
        e_=max(1,int(round(.05*pxm))); g_=2*e_; p_=g_+e_+max(2,int(.05*pxm)); neon_=min(hh,ww)-2*p_>.55*min(hh,ww) and min(w_,h__)>=.7
        if neon_: q_=sign_im(txt['zh'][t],txt['en'][t],(ww-2*p_)/max(pxm,9/h__),(hh-2*p_)/max(pxm,9/h__),max(pxm,9/h__),bool(SG['flags'][j]&2),txt['region'][t],int(SG['bld'][j])*31+t,bool(SG['flags'][j]&8)); im=np.zeros_like(im); q_=q_[:hh-2*p_,:ww-2*p_]; y_,x_=(hh-q_.shape[0])//2,(ww-q_.shape[1])//2; im[y_:y_+q_.shape[0],x_:x_+q_.shape[1]]=q_
    if im.size and (im[0].max()>127 or im[-1].max()>127 or im[:,0].max()>127 or im[:,-1].max()>127): # letters of least size do not fit: set four times as large, then reduced
        im=np.asarray(Image.fromarray(sign_im(txt['zh'][t],txt['en'][t],w_,h__,max(pxm,(13 if SG['kind'][j]==4 else 9)/h__)*(6 if hh<24 else 3),bool(SG['flags'][j]&2),txt['region'][t],int(SG['bld'][j])*31+t,bool(SG['flags'][j]&8))).resize((ww,hh),Image.BOX)).copy(); im[[0,-1]]=np.minimum(im[[0,-1]],120); im[:,[0,-1]]=np.minimum(im[:,[0,-1]],120)
    TXO.append((j,int(im[0].max()>127 or im[-1].max()>127 or im[:,0].max()>127 or im[:,-1].max()>127)))
    if SG['flags'][j]&32: im=np.zeros_like(im); q_=sign_im(txt['zh'][t],txt['en'][t],w_*.8,h__*.17,max(pxm,9/h__),False,txt['region'][t],int(SG['bld'][j]),False); a_,b_=min(q_.shape[0],hh),min(q_.shape[1],ww); y_,x_=max(0,int(hh*.79)),(ww-b_)//2; a_=min(a_,hh-y_); im[y_:y_+a_,x_:x_+b_]=q_[:a_,:b_]
    if neon_: im=im.copy(); im[g_:g_+e_,g_:-g_]=im[-g_-e_:-g_,g_:-g_]=255; im[g_:-g_,g_:g_+e_]=im[g_:-g_,-g_-e_:-g_]=255   # tube along the edge
    if ww<=AW: IMS.append((j,im)); npx_+=(hh+1)*(ww+1)
    if npx_>AW*at.shape[0]*.93: full=True; break
for j,im in sorted(IMS,key=lambda q_:-q_[1].shape[0]): # packed by height: hardly any loss
    hh,ww=im.shape
    if shx+ww>AW: shx=0; shy+=shh+1; shh=0
    if shy+hh>at.shape[0]: full=True; continue
    at[shy:shy+hh,shx:shx+ww]=im; sg['r'][j]=(shx,shy,ww,hh); shx+=ww+1; shh=max(shh,hh); nd+=1
del IMS; log('names that touch the rim of their field',sum(q for j,q in TXO))
if V.get('wholenames'): # a name that the left or right edge of the picture would cut goes
    q_=[sg['c'].astype(float)+k*sg['u'] for k in(-1,1)]; a_=np.stack([np.abs((q[:,0]-C[0])*rv[0]+(q[:,1]-C[1])*rv[1])<T*np.maximum((q[:,0]-C[0])*hv[0]+(q[:,1]-C[1])*hv[1],0) for q in q_]); k_=(a_[0]!=a_[1])&(sd_<V['wholenames'])&(sg['r'][:,2]>0); sg['be'][k_]=0; sg['fe'][k_]=0; sg['c'][k_,2]=-400; log('names cut by the picture edge left out',int(k_.sum()))
    # the same for names cut above or below, and for names half hidden by a house right beside the camera
    fw_=np.array(CAMJ['f']); uw_=np.array(CAMJ['u']); th_=T*H_/W_; C3_=np.array([C[0],C[1],cz]); vis_=[]
    for k in(-1,1): e_=sg['c'].astype(float)+k*sg['v']-C3_; z_=np.maximum(e_@fw_,1e-3); y_=e_@uw_/z_/th_; vis_.append((y_<2*cyy)&(y_>-2*(1-cyy)))
    k_=(vis_[0]!=vis_[1])&(sd_<V['wholenames'])&(sg['r'][:,2]>0)
    FT.flush(); FI_.flush(); q3_=np.fromfile(OUT+'/tri.bin','f4').reshape(-1,3,3); i3_=np.fromfile(OUT+'/tinfo.bin','u4')>>28; w3_=(np.hypot(*(q3_.mean(1)[:,:2]-C).T)<min(V['wholenames'],220))&~np.isin(i3_[:len(q3_)],(3,5,7)); q3_=q3_[w3_].astype('f8'); nh_=0
    hx3_,hz3_=(q3_[:,:,0]-C[0])*rv[0]+(q3_[:,:,1]-C[1])*rv[1],(q3_[:,:,0]-C[0])*hv[0]+(q3_[:,:,1]-C[1])*hv[1]; ok3_=hz3_.min(1)>.5; t3_=hx3_/np.maximum(hz3_,.5); lo3_,hi3_=np.where(ok3_,t3_.min(1),-9),np.where(ok3_,t3_.max(1),9); zn3_=np.where(ok3_,hz3_.min(1),0)
    for j_ in np.nonzero((sd_<V['wholenames'])&(sg['r'][:,2]>0)&(sg['c'][:,2]>-300)&~k_)[0]:
        g_=np.array([sg['c'][j_,:2]+a_*sg['u'][j_,:2]-C for a_ in(-1,1)],float); zz_=g_@hv
        if zz_.min()<1: continue
        xt_=g_@rv/zz_
        if max(sg['h_'][j_] if 'h_' in sg.dtype.names else 2*sg['v'][j_,2],2*np.hypot(*sg['u'][j_,:2]))/sd_[j_]<(.022 if sd_[j_]>75 else 0): continue
        w_=np.nonzero((lo3_<xt_.max())&(hi3_>xt_.min())&(zn3_<zz_.max()))[0]; q_=q3_[w_]
        if not len(q_): continue
        e1_,e2_=q_[:,1]-q_[:,0],q_[:,2]-q_[:,0]; s_=C3_-q_[:,0]; qv_=np.cross(s_,e1_); b_=[]
        for f_ in((-.92,0),(-.5,0),(0,0),(.5,0),(.92,0),(0,-.9),(0,.9),(-.8,.45),(.8,.45),(-.8,-.45),(.8,-.45)):
            e_=sg['c'][j_]+f_[0]*sg['u'][j_]+f_[1]*sg['v'][j_]-C3_; l_=np.linalg.norm(e_); e_=e_/l_; h_=np.cross(e_,e2_); d_=(e1_*h_).sum(1); ok_=np.abs(d_)>1e-9; d_=np.where(ok_,d_,1.); u_=(s_*h_).sum(1)/d_; v_=(qv_@e_)/d_; r_=(e2_*qv_).sum(1)/d_; b_.append(bool((ok_&(u_>=0)&(v_>=0)&(u_+v_<=1)&(r_>.5)&(r_<l_-.25)).any()))
        if any(b_) and not all(b_): k_[j_]=True; nh_+=1
    sg['be'][k_]=0; sg['fe'][k_]=0; sg['c'][k_,2]=-400; log('names cut above, below or by a near house left out',int(k_.sum()),nh_); del q3_
    # big boards that cover each other in part: the one that looks larger stays
    e_=sg['c'].astype(float)-C3_; l_=np.linalg.norm(e_,axis=1); rw_=np.array([rv[0],rv[1],0.]); q_=np.nonzero((sd_<V['wholenames'])&(sg['r'][:,2]>0)&(sg['c'][:,2]>-300)&(e_@fw_>1))[0]; bx_={}
    for j_ in q_:
        g_=np.array([e_[j_]+a_*sg['u'][j_]+b__*sg['v'][j_] for a_ in(-1,1) for b__ in(-1,1)]); z_=np.maximum(g_@fw_,1e-3); a_,b__=g_@rw_/z_/T,g_@uw_/z_/T; b4_=(a_.min(),a_.max(),b__.min(),b__.max())
        if (b4_[1]-b4_[0])*(b4_[3]-b4_[2])>2.5e-3: bx_[int(j_)]=b4_
    k_=np.zeros(len(sg),bool); ar__=lambda b_: (b_[1]-b_[0])*(b_[3]-b_[2]); done_=[]
    for j_ in sorted(bx_,key=lambda j_:-ar__(bx_[j_])):
        b_=bx_[j_]; hit_=any(max(0,min(b_[1],c_[1])-max(b_[0],c_[0]))*max(0,min(b_[3],c_[3])-max(b_[2],c_[2]))>.2*ar__(b_) or (ar__(c_)>2e-2 or ar__(b_)>2.5e-3) and min(b_[1],c_[1])-max(b_[0],c_[0])>.06*min(b_[1]-b_[0],c_[1]-c_[0]) and min(b_[3],c_[3])-max(b_[2],c_[2])>.04*min(b_[3]-b_[2],c_[3]-c_[2]) for c_ in done_)
        if hit_: k_[j_]=True
        else: done_.append(b_)
    sg['be'][k_]=0; sg['fe'][k_]=0; sg['c'][k_,2]=-400; log('large boards',len(bx_),'left out behind or before larger ones',int(k_.sum()))
q_=np.nonzero((SG['tid']<0)&(sg['fl']&(8|16|32|64|128)==0)&(sg['be'].astype(float)@np.array([.2126,.7152,.0722])>.45))[0]   # official panels whose text is unknown: calm lit boxes, each with its own tone, no white sheets
if len(q_): h_=(SG['bld'][q_].astype(np.int64)*7919+np.round(SG['z'][q_]*7).astype(np.int64)*104729)%1000003; sg['be'][q_]*=(np.array([[1.,.90,.74],[.88,.95,1.],[1.,.82,.58],[.80,1.,.90],[1.,.72,.62],[1.,.95,.86]])[h_%6]*(.16+.30*((h_//6)%101)/100.)[:,None]).astype('f4')
if V.get('neon'): # neon boards: tubes paler than their glow, the ground behind lit evenly and clearly weaker
    q_=np.nonzero(np.isin(SG['kind'],(1,2))&(SG['bg'].max(1)<90)&(SG['tid']>=0)&(sg['fl']&(8|16|32)==0)&(sg['fe'].max(1)>0))[0]
    if len(q_): f_=sg['fe'][q_].astype(float); l_=f_@np.array([.2126,.7152,.0722]); sa_=1-f_.min(1)/np.maximum(f_.max(1),1e-6); sg['fe'][q_]=(f_*(1-.38*sa_)[:,None]+(.38*sa_*f_.max(1))[:,None]).astype('f4'); sg['be'][q_]=np.maximum(sg['be'][q_].astype(float),f_*.035).astype('f4')
drop=(sg['fl']&8>0)&(sg['r'][:,2]==0)&(sd_<1e9); m=drop; sg['be'][m]=sg['fe'][m]*.35; sg['fl'][m]&=~np.uint32(8)   # letters too small to draw: dim bar of the same mean light
sg['fl'][(SG['tid']<0)&(sg['fl']&8>0)]&=~np.uint32(8); np.concatenate([sg,FS]).tofile(OUT+'/signs.bin'); at=at[:max(shy+shh+1,1)]; at.tofile(OUT+'/atlas.bin'); c,u_,v_=sg['c'].astype('f8'),sg['u'].astype('f8'),sg['v'].astype('f8'); q0,q1,q2,q3=c-u_-v_,c+u_-v_,c+u_+v_,c-u_+v_; add(np.stack([q0,q1,q2],1),5,np.arange(len(c))); add(np.stack([q0,q2,q3],1),5,np.arange(len(c)))
if len(FS): f_=[FS[k].astype('f8') for k in 'cuv']; f0,f1,f2,f3=f_[0]-f_[1]-f_[2],f_[0]+f_[1]-f_[2],f_[0]+f_[1]+f_[2],f_[0]-f_[1]+f_[2]; add(np.stack([f0,f1,f2],1),5,len(sg)+np.arange(len(FS))); add(np.stack([f0,f2,f3],1),5,len(sg)+np.arange(len(FS)))
for r_ in FL_: q=np.zeros(len(r_['lamps']),LG[0].dtype); a_=np.array(r_['lamps'],float); q['p']=a_[:,:3]-[O[0],O[1],0]; q['e']=np.array(r_['fe'],float); q['n'][:,2]=-1; q['r']=r_.get('r',.15); q['k']=r_.get('k',2); LG.append(q)
m=(sd_<700)&(sg['fl']&8==0); ud=u_/np.maximum(np.linalg.norm(u_,axis=1),1e-6)[:,None]; ff=pm(hx(0x6b6e70)); fd=pm(hx(0x3c3e40)); two=(sg['fl']&1)>0
mm=m&~two; obox((c-n*.13)[mm],np.c_[SG['w']/2+.04,np.full(len(c),.10),SG['h']/2+.04][mm],ud[mm][:,0],ud[mm][:,1],ff)
fr_=np.minimum(.05,SG['h']*.022); dp_=np.where(SG['h']<.6,.02,.06)   # rim just outside the lettered face
for s in(-1,1): mm=m&two; obox((c+u_*s+ud*(s*fr_[:,None]))[mm],np.c_[fr_,dp_,SG['h']/2+2*fr_][mm],ud[mm][:,0],ud[mm][:,1],fd); obox((c+v_*s+np.c_[0*fr_,0*fr_,s*fr_])[mm],np.c_[SG['w']/2+2*fr_,dp_,fr_][mm],ud[mm][:,0],ud[mm][:,1],fd)
SGB=(m&two&(sd_<320),c,u_,v_,ud,fd); log('signs',len(SG),'lettered',nd,'atlas',at.shape)
# ---------------------------------------------------------------- instances: trees, traffic, vessels
MM,names=meshes.make(pm,vleft,rgv==2); pm.l=[(*k_[:3],*(v_*V.get('headgain',.4) for v_ in k_[3:6]),*k_[6:]) if tuple(k_[3:6])==(60,56,48) else k_ for k_ in pm.l]; mt=[];mi=[];mj=[];n=0
for a,b in MM: mt.append(a);mi.append(b);mj.append([n,len(a)]);n+=len(a)
np.concatenate(mt).astype('f4').tofile(OUT+'/mtri.bin'); np.concatenate(mi).astype('u4').tofile(OUT+'/minfo.bin'); IN=[]
def inst(p,rot,s,sz,mesh,seed_): q=np.zeros(len(p),dtype=[('p','f4',3),('r','f4'),('s','f4'),('z','f4'),('m','u4'),('d','u4')]); q['p']=p;q['r']=rot;q['s']=s;q['z']=sz;q['m']=mesh;q['d']=seed_; IN.append(q)
NT=[]
for i in qbox(aib,O[0]+C[0]-R,O[1]+C[1]-R,O[0]+C[0]+R,O[1]+C[1]+R):
    if aic[i] in(5,6) and AI['layer'][i]>=0 and 60<AI['area'][i]<12000: NT.append(shapely.affinity.translate(aring(i).buffer(.5),-O[0],-O[1])); continue   # sports courts and pitches
    if aic[i] in(11,14,15,20) and AI['area'][i]>400: NT.append(shapely.affinity.translate(aring(i).buffer(10 if aic[i]==20 else 0),-O[0],-O[1]))
NTT=shapely.STRtree(NT) if NT else None   # container yards, piers, aprons: heights in the canopy raster are not trees there
def intr(x,y):
    o=np.zeros(len(x),bool)
    if NTT is not None and len(x): o[np.unique(NTT.query(shapely.points(x,y),predicate='intersects')[0])]=True
    return o
from scipy.spatial import cKDTree
q_=np.isin(PTI['cls'],(3,22))&(np.hypot(PTI['x']-O[0]-C[0],PTI['y']-O[1]-C[1])<2000); MT=cKDTree(np.c_[PTI['x'][q_]-O[0],PTI['y'][q_]-O[1]]) if q_.any() else None   # raster trees give way to mapped ones
for r0,r1,sp in V.get('trees',[[0,1500,5.5],[1500,min(4000,V.get('treefar',4000)),7.]]+([[4000,9000,10.]] if 'treefar' not in V else [])):
    if r0>R: break
    n=int(2*r1/sp); gx,gy=np.meshgrid(np.arange(-n//2,n//2),np.arange(-n//2,n//2)); gx=(gx.ravel()+rn.random(gx.size)*.9)*sp+C[0]; gy=(gy.ravel()+rn.random(gy.size)*.9)*sp+C[1]; d=np.hypot(gx-C[0],gy-C[1]); k=(d>=max(r0,6))&(d<r1)&infr(gx,gy,40.); gx,gy=gx[k],gy[k]
    ch=np.zeros(len(gx),'f4'); 
    with rasterio.open(D+'canopy_4.tif') as d_:
        xa,ya=gx.min()+O[0]-8,gy.max()+O[1]+8; nx_,ny_=int((gx.max()-gx.min())/4)+6,int((gy.max()-gy.min())/4)+6; a=d_.read(1,window=Window(int((xa-X0)//4),int((Y1-ya)//4),nx_,ny_),boundless=True,fill_value=0); ch=a[((ya-gy-O[1])/4).astype(int).clip(0,ny_-1),((gx+O[0]-xa)/4).astype(int).clip(0,nx_-1)].astype('f4')
    g=gcls(gx,gy); gx0_,gy0_=gx,gy; lw_=(g==6)&(ch<5.5) if sp>6 else np.zeros(len(gx),bool); ch[lw_]=rn.uniform(5.2,8.5,int(lw_.sum()))     # far wood whose measured canopy is low: closed low forest as in the satellite image, not single bushes on soil
    k=(ch>=(3.5 if sp<8 else 5))&(g!=1)&~((g==2)&(ch<7)); bu_=(g==6)&~k&(ch<5); bu_[bu_]&=~bldmask(gx[bu_],gy[bu_])&~intr(gx[bu_],gy[bu_])&(np.hypot(gx[bu_]-C[0],gy[bu_]-C[1])>9); fi_=(g==6)&~bu_&(sp>6); fi_[fi_]&=~bldmask(gx[fi_]+sp*.5,gy[fi_]+sp*.4)&~intr(gx[fi_]+sp*.5,gy[fi_]+sp*.4); BU=np.r_[np.c_[gx[bu_],gy[bu_]],np.c_[gx[fi_]+sp*.5,gy[fi_]+sp*.4]]     # undergrowth between far crowns: seen from below, a steep slope shows the gaps
    k&=~bldmask(gx,gy); k&=~intr(gx,gy); k&=(MT.query(np.c_[gx,gy],distance_upper_bound=4.5)[0]>4.5) if MT is not None and len(gx) else True; gx,gy,ch=gx[k],gy[k],ch[k]*rn.uniform(.8,1.2,k.sum()); ch=np.clip(ch,3.5,28); wd=np.maximum(sp*1.35,ch*.95)/.62*.62; r=rn.random(len(gx)); hill=zat(gx,gy)>60; me=np.where(r<.62,rn.integers(0,3,len(gx)),np.where(r<.86,3+rn.integers(0,2,len(gx)),np.where(r<.955,5,np.where(hill,6,7)))); wd=np.where(me==7,ch*1.0,np.where(me==5,ch*1.1,np.maximum(ch*1.05,sp*(1.5 if sp<6 else 1.3))))
    if len(BU): # wood in the land cover without a measured crown: scrub in clumps of all sizes, crowns that stand half in the ground
        q_=np.hypot(BU[:,0]-C[0],BU[:,1]-C[1]); m_=np.where(q_<900,7,np.where(q_<2200,3,1)); BU=np.repeat(BU,m_,0); nr_=np.repeat(m_,m_); BU=BU+np.where(nr_>1,1,0)[:,None]*rn.normal(0,sp*.55,BU.shape)
        cl_=np.sin((BU[:,0]+O[0])/17.+2*np.sin((BU[:,1]+O[1])/29.))*np.sin((BU[:,1]+O[1])/13.+2*np.sin((BU[:,0]+O[0])/37.)); k=(rn.random(len(BU))<np.where(nr_>1,np.clip(.70+.60*cl_,.35,1),.94));   # the satellite image shows closed cover on these slopes
        k[k]&=(gcls(BU[k][:,0],BU[k][:,1])==6)&~bldmask(BU[k][:,0],BU[k][:,1])&~intr(BU[k][:,0],BU[k][:,1])&(np.hypot(BU[k][:,0]-C[0],BU[k][:,1]-C[1])>9); BU,nr_,cl_=BU[k],nr_[k],cl_[k]
        bw_=np.where(nr_>1,(.9+3.6*rn.random(len(BU))**2.2)*(1+.35*np.clip(cl_,0,1)),rn.uniform(1.1,1.7,len(BU))*sp); me_=rn.integers(0,3,len(BU)); me_=np.where(np.hypot(BU[:,0]-C[0],BU[:,1]-C[1])<V.get('neartrees',420.),16+me_%2,me_)
        lo_=np.where(nr_>1,1.,.55); inst(np.c_[BU,zat(BU[:,0],BU[:,1])-bw_*.62*lo_],rn.random(len(BU))*6.28,bw_*rn.uniform(1.0,1.3,len(BU)),bw_*rn.uniform(.85,1.1,len(BU))*lo_,me_,rn.integers(0,2**31,len(BU))); log('bushes',len(BU))
    # scrub on rough grass, a little on cut slopes, denser towards the wood
    gw_=np.zeros(len(g),bool)
    for a_,b_ in((9,0),(-9,0),(0,9),(0,-9)): gw_|=gcls(gx0_+a_,gy0_+b_)==6
    qs_=.5+.5*np.sin((gx0_+O[0])/11.+2*np.sin((gy0_+O[1])/23.))*np.sin((gy0_+O[1])/9.+2*np.sin((gx0_+O[0])/31.)); sk_=(rn.random(len(g))<np.where(g==12,.16+.5*qs_**2+.35*gw_,np.where(g==13,.05+.22*gw_,0.)))&(np.hypot(gx0_-C[0],gy0_-C[1])>30); sx_,sy_=gx0_[sk_],gy0_[sk_]; q_=~bldmask(sx_,sy_)&~intr(sx_,sy_); sx_,sy_=sx_[q_],sy_[q_]
    if len(sx_): w_=1.6+4.2*rn.random(len(sx_))**1.8; inst(np.c_[sx_,sy_,zat(sx_,sy_)-w_*.38],rn.random(len(sx_))*6.28,w_*rn.uniform(1.,1.4,len(sx_)),w_*rn.uniform(.7,1.05,len(sx_)),rn.integers(0,3,len(sx_)),rn.integers(0,2**31,len(sx_))); log('scrub on grass',len(sx_))
    if r0<200: # no crown around the camera and none that fills the first metres of the view
        q=np.stack([gx-C[0],gy-C[1]],1); al,ac=q@hv,np.abs(q@rv); zt=zat(gx,gy)+ch*1.05; k=(np.hypot(*q.T)>wd*.5+4)&~((al>0)&(al<V.get('clear',70.))&(ac<al*T*1.15+wd*.5)&(zt>cz-al*.25)); gx,gy,ch,wd,me=gx[k],gy[k],ch[k],wd[k],me[k]
    if r0<200: q=np.hypot(gx-C[0],gy-C[1])<V.get('neartrees',420.); me=np.where(q&(me<3),16+(me%2),np.where(q&(me<5),18,np.where(q&(me==5),names.index('near_tall'),np.where(q&(me==6),names.index('near_cone'),me))))
    hh_=np.maximum(ch,10.5) if sp>6 else ch      # far low wood: the crown reaches the ground (top stays at the measured height), else a steep slope shows soil under every crown
    inst(np.c_[gx,gy,zat(gx,gy)-.15-(hh_-ch)*1.12-(ch*.18 if sp>8 else 0)],rn.random(len(gx))*6.28,wd,hh_*1.12,me,rn.integers(0,2**31,len(gx))); log('trees',r0,r1,len(gx))
if V.get('trees_at'): # trees right beside the camera, set by hand: place of the top in the picture (shares of width and height), depth, height, crown width, kind
    for n_,a in enumerate(V['trees_at']): f_,r_,u_=(np.array(CAMJ[k_]) for k_ in 'fru'); q=f_+r_*((a[0]-.5)*2*T)+u_*((cyy-a[1])*2*T*H_/W_); q=q*(a[2]/(q@f_)); k_=a[5] if len(a)>5 else 'broad0'; top_=float(np.percentile(np.asarray(MM[names.index(k_)][0]).reshape(-1,3,3)[...,2],99.7))*1.05; inst(np.array([[C[0]+q[0],C[1]+q[1],cz+q[2]-a[3]*top_]]),n_*1.7,a[4]/.74,a[3]*1.05,names.index(k_),n_+71)
TR=V.get('traffic',float(np.clip(1./pix,2200.,5500.)) if cz>90 else 2200.);      # from high up: as far as a car is still some four pixels long
dens={1:26,2:22,3:19,4:14,5:9,6:4,14:14,15:14,16:12,17:4,7:2}; tr=[]
for i in qbox([lib[0]-O[0],lib[1]-O[1],lib[2]-O[0],lib[3]-O[1]],C[0]-TR,C[1]-TR,C[0]+TR,C[1]+TR):
    c=int(lic[i])
    if c not in dens or lif[i]&2: continue
    p=np.asarray(LV[LI['v0'][i]:LI['v0'][i]+LI['nv'][i]]).astype('f8'); p[:,:2]-=O; l=np.hypot(*np.diff(p[:,:2],axis=0).T); s=np.r_[0,np.cumsum(l)]; 
    if s[-1]<8 or not infr(p[:,0],p[:,1],20.,mx=TR).any(): continue
    w_=float(liw[i]); one=bool(lif[i]&4); nl=max(1,int(round(w_/3.4))); vb_=float(vat(p[:1,0],p[:1,1])[0]); den=dens[c]/1000*np.clip(vb_/45,.25,1.3)
    lfr_=int(rgat(p[len(p)//2,0],p[len(p)//2,1])) in(1,2)
    for ln in range(nl):
        o_=(ln+.5-nl/2)*w_/nl; fwd=one or ((o_<0)!=lfr_); k=rn.poisson(den*s[-1]); 
        if k==0: continue
        u_=np.sort(rn.random(k)*s[-1]); u_=u_[np.r_[True,np.diff(u_)>9]]; X,Y=np.interp(u_,s,p[:,0]),np.interp(u_,s,p[:,1]); j=np.clip(np.searchsorted(s,u_)-1,0,len(l)-1); t=(p[j+1,:2]-p[j,:2])/np.maximum(l[j],.01)[:,None]; X-=t[:,1]*o_; Y+=t[:,0]*o_; zz=np.interp(u_,s,p[:,2]) if np.isfinite(p[:,2]).all() and not lif[i]&128 else zat(X,Y); tr.append(np.c_[X,Y,zz,np.arctan2(t[:,1],t[:,0])+(0 if fwd else np.pi),np.full(len(X),c)])
fr=[i for i in qbox([lib[0]-O[0],lib[1]-O[1],lib[2]-O[0],lib[3]-O[1]],C[0]-8000,C[1]-8000,C[0]+8000,C[1]+8000) if lic[i]==34]; bo=[]
import pyarrow.parquet as pq; t_=pq.read_table(D+'ln_names.parquet',columns=['i','osm_way_id'],filters=[('osm_way_id','in',[224759247,4187007])]).to_pydict(); STAR=set(t_['i'])     # the two Star Ferry lines (Central to Tsim Sha Tsui, Wan Chai to Tsim Sha Tsui): only there the green and white double-ended boats, elsewhere a plain catamaran
for i in fr:
    p=np.asarray(LV[LI['v0'][i]:LI['v0'][i]+LI['nv'][i],:2]).astype('f8')-O; l=np.hypot(*np.diff(p,axis=0).T); s=np.r_[0,np.cumsum(l)]
    for u_ in np.arange(rn.uniform(150,900),s[-1]-120,rn.uniform(900,2600)*(1 if V.get('boats',24) else 99)): j=min(np.searchsorted(s,u_)-1,len(l)-1); X=np.array([np.interp(u_,s,p[:,0]),np.interp(u_,s,p[:,1])]); t=p[j+1]-p[j]; bo.append((*X,SEA,np.arctan2(t[1],t[0]),(14 if i in STAR else names.index('catferry')) if rn.random()<.8 else 15))
if bo or V.get('boats_at'):
    bo=bo or [(1e7,1e7,SEA,0,14)]
    b=np.array(bo); k=infr(b[:,0],b[:,1],10.)&(zat(b[:,0],b[:,1])<3)&(np.hypot(b[:,0]-C[0],b[:,1]-C[1])>120); b=b[k]; keep=[]
    for i in range(len(b)):
        if all(np.hypot(*(b[i,:2]-b[j,:2]))>130 for j in keep): keep.append(i)
    b=b[keep][:V.get('boats',24)]
    for lo_,la_,br_,mn_ in V.get('boats_at',[]): q=ll2xy(lo_,la_); b=np.vstack([b,[float(q[0])-O[0],float(q[1])-O[1],SEA,np.radians(90-br_),names.index(mn_)]])
    if len(b): # no vessel whose hull is outside the picture: its lamps would still light water inside it
        f_,r_,u_=(np.array(CAMJ[k_]) for k_ in 'fru'); in_=np.zeros(len(b),bool)
        for t_ in np.linspace(-18,18,7): q=np.c_[b[:,0]+np.cos(b[:,3])*t_-C[0],b[:,1]+np.sin(b[:,3])*t_-C[1],b[:,2]+1-cz]; z_=q@f_; zs_=np.maximum(z_,1.); px_,py_=.5+q@r_/zs_/(2*T),cyy-q@u_/zs_/(2*T)*W_/H_; in_|=(z_>1)&(px_>0)&(px_<1)&(py_>0)&(py_<1)
        log('vessels outside the picture left out',int((~in_).sum()),b[~in_][:,:2].round().tolist()); b=b[in_]
    if len(b): inst(b[:,:3],b[:,3],1,1,b[:,4],np.arange(len(b))); import vessels; vl_=[]; log('vessels',len(b))
    for k_ in('ferry','barge') if len(b) else ():       # deck lamps of every vessel, turned with it
        L_=vessels.lamps(k_); w_=b[b[:,4]==names.index(k_)]; n_,m_=len(w_),len(L_)
        if not n_: continue
        r_=np.repeat(w_,m_,0); t_=np.tile(L_,(n_,1)); cs_,sn_=np.cos(r_[:,3]),np.sin(r_[:,3]); q=np.zeros(n_*m_,LG[0].dtype); q['p']=np.c_[r_[:,0]+t_[:,0]*cs_-t_[:,1]*sn_,r_[:,1]+t_[:,0]*sn_+t_[:,1]*cs_,r_[:,2]+t_[:,2]]; q['e']=t_[:,3:6]; q['n']=np.c_[t_[:,6]*cs_-t_[:,7]*sn_,t_[:,6]*sn_+t_[:,7]*cs_,t_[:,8]]; q['k']=t_[:,9]; q['r']=t_[:,10]; vl_.append(q)
    LG+=vl_ if "vl_" in globals() else []
for i_,k_ in V.get('bld_photo',{}).items(): # single towers drawn after own observation, on the footprint of the data
    import photo_towers; b_=BI0[int(i_)]; r_=BR[b_['ring0']]; v_=np.asarray(BV[r_[0]:r_[0]+r_[1]]).astype('f8')-O[:2]; z_=float(zat(v_[:,0],v_[:,1]).min()); mrs_=photo_towers.KIND[k_](v_,z_,float(V.get('bld_top',{}).get(i_,b_['h'])),add,obox,pm)
    for mr_ in(mrs_ if isinstance(mrs_,list) else [mrs_] if mrs_ else []): log('lamps in the mirror',photo_towers.lamps(mr_,np.array([C[0],C[1],cz]),np.concatenate([k_['p'] for k_ in LG]),np.concatenate([k_['e'] for k_ in LG]),BI0,O,zat,add,pm,float(V.get('lampgain',1))))
    log('tower after observation',i_,k_)
for i_,(c_,l_,h_,s_,*nr_) in V.get('roof_edge',{}).items(): # lit edge of a roof towards the camera after own observation: colour, light of the strip, its height, light that falls on roof and wall
    b_=BI0[int(i_)]; r_=BR[b_['ring0']]; v_=np.asarray(BV[r_[0]:r_[0]+r_[1]]).astype('f8')-O[:2]; z_=float(zat(v_[:,0],v_[:,1]).min())+float(b_['h']); import photo_towers; o_=photo_towers.outs(v_); w_=np.roll(v_,-1,0)-v_; l2_=np.hypot(*w_.T); f_=(o_*(np.array(C[:2])-(v_+w_/2))).sum(1)>0; col_=np.array(hx(int(c_,16)),float); col_=col_/col_.max()
    if nr_: f_&=np.hypot(*(v_+w_/2+O[:2]-np.array(ll2xy(*nr_[:2]))).T)<nr_[2]
    for j_ in np.nonzero(f_&(l2_>.3))[0]:
        u_=w_[j_]/l2_[j_]; n_=o_[j_]/np.hypot(*o_[j_]); m_=v_[j_]+w_[j_]/2+n_*.35; obox(np.array([[*m_,z_-h_/2]]),[[l2_[j_]/2+.1,.2,h_/2]],u_[0],u_[1],pm(col_*.4,tuple(float(q_) for q_ in col_*l_)))
        k_=max(1,int(l2_[j_]/8)); q=np.zeros(2*k_,LG[0].dtype); t_=((np.arange(k_)+.5)/k_)[:,None]; q['p'][:k_]=np.c_[v_[j_]+w_[j_]*t_-n_*2.5,np.full(k_,z_+2.2)]; q['p'][k_:]=np.c_[v_[j_]+w_[j_]*t_+n_*2.,np.full(k_,z_-h_-.4)]; q['e']=col_*s_*min(1.,l2_[j_]/8); q['k']=0; q['r']=.04; q['n'][:,2]=-1; LG.append(q)
    log('lit roof edge',i_,int(f_.sum()))
for a in V.get('bld_add',[]): # towers missing in the building data, measured: lon, lat, width, depth, bearing of the front, height, colour of the piers, distance between piers
    q=np.array(ll2xy(a[0],a[1]),float)-O[:2]; z_=float(zat(q[0],q[1])[0]); b_=np.radians(a[4]); fr_=np.array([np.sin(b_),np.cos(b_)]); rt_=np.array([fr_[1],-fr_[0]]); K_=[q+rt_*sx*a[2]/2+fr_*sy*a[3]/2 for sx,sy in((-1,1),(-1,-1),(1,-1),(1,1))]; T_=[]
    for i in range(4): p0_,p1_=np.r_[K_[i],z_],np.r_[K_[(i+1)%4],z_]; up_=np.array([0,0,a[5]]); T_+=[[p0_,p1_,p1_+up_],[p0_,p1_+up_,p0_+up_]]
    add(np.array(T_),6,pm(hx(0x30343a),m=7)); t_=[np.r_[k_,z_+a[5]] for k_ in K_]; add(np.array([[t_[0],t_[1],t_[2]],[t_[0],t_[2],t_[3]]]),0,pm(hx(0x55555a)))
    for i in range(4):
        n_=max(int(np.hypot(*(K_[(i+1)%4]-K_[i]))/a[7]),1); e_=K_[i]+(K_[(i+1)%4]-K_[i])*((np.arange(n_+1))/n_)[:,None]; obox(np.c_[e_,np.full(n_+1,z_+a[5]/2+1)],np.tile([.35,.35,a[5]/2+1],(n_+1,1)),rt_[0],rt_[1],pm(hx(int(a[6],16))))
WK=[]
for a in V.get('masts_at',[]): # lattice masts drawn as slim tapering posts: lon, lat, height, width at the foot
    q=np.array(ll2xy(a[0],a[1]),float)-O[:2]; z_=float(zat(q[0],q[1])[0]); n_=6; h_o=a[2]/n_; obox(np.c_[np.tile(q,(n_,1)),z_+h_o*(np.arange(n_)+.5)],np.c_[a[3]/2*np.linspace(1,.25,n_),a[3]/2*np.linspace(1,.25,n_),np.full(n_,h_o/2)],1.,0.,pm(hx(0x8a8d8f)))
if V.get('ports',1): V['moorings']=[q_ for q_ in V.get('moorings',[]) if q_.get('moving')]   # traffic under way stays, craft at their moorings come from port_items.npy
if V.get('moorings'):
    import boats; q=boats.moorings(V,ll2xy,O,vecwet,names,SEA)
    if len(q): q=q[infr(q[:,0],q[:,1],15.,mx=9000.)]; inst(q[:,:3],q[:,3],1,1,q[:,4].astype('u4'),np.arange(len(q))); log('moored boats',len(q))
    if len(q):
        b=q[q[:,5]>0]; WK+=[[float(v) for v in(a[0]-np.cos(a[3])*a[5]*.4,a[1]-np.sin(a[3])*a[5]*.4,np.cos(a[3]),np.sin(a[3]),a[5]*np.clip(6+18*((i*37%19)/19.),6,24),a[5]*.27)] for i,a in enumerate(b)]
        b=q[q[:,6]>0]; rn_=np.random.default_rng(9); al_=np.tile([-.22,.04,.20],len(b))*np.repeat(np.clip(b[:,5],6,30) if b[:,5].max()>0 else np.full(len(b),12.),3)*rn_.uniform(.7,1.1,3*len(b)); hd_=np.repeat(b[:,3],3); l=np.zeros(3*len(b),LG[0].dtype); l['p']=np.repeat(b[:,:3],3,0)+np.c_[al_*np.cos(hd_),al_*np.sin(hd_),np.tile([2.6,4.2,3.2],len(b))]; l['e']=np.array([[1.,.93,.75],[1.,.8,.5],[1.,.98,.95],[1.,.9,.6],[1.,.12,.06],[.1,1.,.35]])[rn_.integers(0,6,3*len(b)) if 'boatfill' not in V else np.array([2,0,2,5,4,3])[rn_.integers(0,6,3*len(b))]]*(rn_.uniform(4,26,3*len(b)) if 'boatfill' not in V else rn_.lognormal(1.9,.9,3*len(b)).clip(1,40)*np.repeat(rn_.lognormal(0,.7,len(b)),3))[:,None]; l['k']=0; l['r']=.15; l['n'][:,2]=-1; LG.append(l)
if V.get('ports',1):
    import portitems; log('ports',portitems.draw(dict(O=O,C=C,infr=infr,zat=zat,pm=pm,obox=obox,add=add,sea=SEA,LG=LG,ldtype=LG[0].dtype,pix=pix),min(R,float(V.get('portrange',9000)))))
import seamarks; log('buoys and harbour lights',seamarks.draw(dict(sea=SEA,O=O,C=C,zat=zat,pm=pm,add=add,LG=LG,ldtype=LG[0].dtype),min(R,2500.)))
if float(V.get('works',1000)):
    import works; log('building sites',works.draw(dict(O=O,C=C,zat=zat,pm=pm,obox=obox,add=add,LG=LG,ldtype=LG[0].dtype,bldmask=bldmask),min(R,float(V.get('works',1000)))))
if V.get('shore',1):
    QR=float(min(V.get('shorerange',12000.),3.5/pix,R*1.2)); qs=[]     # as long as a wall of 3.5 m is one pixel high, and no farther than the tracer opens the land over water (ground levels up to 3 m)
    def cut_(a,b): # long straight shores in pieces of 60 m, else a piece whose middle lies outside the picture would be lost as a whole
        n=np.ceil(np.hypot(*(b-a).T)/60.).astype(int).clip(1,2000); i=np.repeat(np.arange(len(a)),n); k=np.arange(len(i))-np.repeat(np.cumsum(n)-n,n); d=((b-a)/n[:,None])[i]; return a[i]+d*k[:,None],a[i]+d*(k+1)[:,None],np.ones(len(i),bool)
    wq_=water(O[0]+C[0]-QR,O[1]+C[1]-QR,O[0]+C[0]+QR,O[1]+C[1]+QR); wet_=[g_ for g_,k_ in wq_ if k_!=0]
    for g_,k_ in wq_:
        if k_ not in(1,2): continue
        for rg in(g_.exterior,*g_.interiors):
            v=np.asarray(rg.coords)-O; a_,b_=v[:-1],v[1:]; e_=np.abs(v-C).max(1)>QR-1; m_=~(e_[:-1]&e_[1:])&(np.hypot(*(b_-a_).T)>.05); a_,b_,m_=cut_(a_[m_],b_[m_]); mid_=(a_+b_)/2; m_&=infr(mid_[:,0],mid_[:,1],40.,mx=QR)
            if m_.any(): qs.append(np.c_[a_[m_],b_[m_]])
    if qs: # no wall where two water polygons meet in the middle of the water
        q=np.concatenate(qs); mid_=(q[:,:2]+q[:,2:])/2; t_=q[:,2:]-q[:,:2]; t_/=np.hypot(*t_.T)[:,None]; tw_=shapely.STRtree(wet_); in_=[]
        for sd_ in(-1.2,1.2): p_=shapely.points(mid_[:,0]-t_[:,1]*sd_+O[0],mid_[:,1]+t_[:,0]*sd_+O[1]); w_=np.zeros(len(q),bool); w_[tw_.query(p_,predicate='within')[0]]=True; in_.append(w_)
        w_=in_[0]&in_[1]; log('water seams without a wall',int(w_.sum())); qs=[q[~w_]] if (~w_).any() else []
    if qs: # short pieces, so that the top follows the land
        q=np.concatenate(qs); l_=np.hypot(*(q[:,2:]-q[:,:2]).T); dq_=np.hypot(*((q[:,:2]+q[:,2:])/2-C).T); n_=np.ceil(l_/np.clip(dq_*pix*20,6.,40.)).astype(int).clip(1,400); i_=np.repeat(np.arange(len(q)),n_); k_=np.arange(len(i_))-np.repeat(np.cumsum(n_)-n_,n_); d_=(q[:,2:]-q[:,:2])[i_]/n_[i_][:,None]; q=np.c_[q[i_][:,:2]+d_*k_[:,None],q[i_][:,:2]+d_*(k_+1)[:,None]]; mid_=(q[:,:2]+q[:,2:])/2; t_=q[:,2:]-q[:,:2]; t_/=np.hypot(*t_.T)[:,None]; tp=np.max([zat(mid_[:,0]-t_[:,1]*o_,mid_[:,1]+t_[:,0]*o_) for o_ in(-6,0,6)],0); tA,tB=(np.max([zmesh(q[:,c_]-t_[:,1]*o_,q[:,c_+1]+t_[:,0]*o_) for o_ in(-.8,0,.8)],0) for c_ in(0,2)); wet_=(tA<.3)&(tB<.3)&(tA>-50)&(tB>-50); tA,tB=np.where(tA>.6,tA,tp),np.where(tB>.6,tB,tp); k=(np.maximum(tA,tB)<45.)&~wet_; q,tp,tA,tB=q[k],tp[k],tA[k],tB[k]; lo_=np.full(len(q),-1.5); P=lambda xy,z_: np.c_[xy,z_]; A0,B0,B1_,A1_=P(q[:,:2],lo_),P(q[:,2:],lo_),P(q[:,2:],tB),P(q[:,:2],tA); nat_=np.max([np.isin(gcls(mid_[k][:,0]-t_[k][:,1]*o_,mid_[k][:,1]+t_[k][:,0]*o_),(3,6))&(zat(mid_[k][:,0]-t_[k][:,1]*o_*4,mid_[k][:,1]+t_[k][:,0]*o_*4)>tp+4.) for o_ in(-9,9)],0)>0; nat_|=np.maximum(tA,tB)>=14.; T_=np.stack([np.stack([A0,B0,B1_],1),np.stack([A0,B1_,A1_],1)],1)
        for w_,mt_ in((~nat_,pm(hx(0xa39d90),m=11)),(nat_,pm(hx(0x857d6e)))): add(T_[w_].reshape(-1,3,3),0,mt_) if w_.any() else None     # built shore: block wall with a wet foot (surface by rule); wooded or green shore: plain rock tone
        log('quay walls',len(q),'of green shore',int(nat_.sum()))
        if region==0 and len(q): # lit promenade of the mainland river fronts (rule): posts behind the quay, 24 m apart with some play, only where the district is bright and the ground is paved
            rq_=np.random.default_rng(8); l_=np.hypot(*(q[:,2:]-q[:,:2]).T); cu=np.cumsum(l_); at_=np.arange(0,cu[-1],24.); at_=at_+rq_.uniform(-6,6,len(at_)); j_=np.searchsorted(cu,at_).clip(0,len(q)-1); fr_=((at_-(cu[j_]-l_[j_]))/l_[j_]).clip(0,1)[:,None]; pa=q[j_,:2]*(1-fr_)+q[j_,2:]*fr_; td=(q[j_,2:]-q[j_,:2])/l_[j_][:,None]; nn__=np.c_[-td[:,1],td[:,0]]; s_=np.where(np.isin(gcls(*(pa+nn__*5).T),(1,)),-1.,1.); pb_=pa+nn__*s_[:,None]*4.; k=(vat(pb_[:,0],pb_[:,1])>35)&~np.isin(gcls(pb_[:,0],pb_[:,1]),(1,2,7)); pb_=pb_[k]; zg__=zat(pb_[:,0],pb_[:,1]); n_=len(pb_)
            if n_: lq=np.zeros(n_,LG[0].dtype); lq['p']=np.c_[pb_,zg__+4.3]; lq['e']=np.array([1.25,.95,.62])*rq_.uniform(16,34,n_)[:,None]; lq['n'][:,2]=-1; lq['r']=.2; LG.append(lq); obox(np.c_[pb_,zg__+2.1],np.c_[np.full(n_,.06),np.full(n_,.06),np.full(n_,2.1)],1.,0.,pm(hx(0x5c6266))); log('promenade lamps',n_)
# projecting signs hang on two trusses: arms to the wall and stays above
mm,c_,uu,vv,ud_,fd_=SGB; ii=np.nonzero(mm)[0]
if len(ii):
    hw_=np.linalg.norm(uu[ii],axis=1); d2=ud_[ii][:,:2]; cc_=c_[ii]; pa=cc_[:,:2]+d2*(hw_+1.6)[:,None]; pb=cc_[:,:2]-d2*(hw_+1.6)[:,None]; A_=bldmask(pa[:,0],pa[:,1]); B_=bldmask(pb[:,0],pb[:,1]); sd2=np.where(A_&~B_,1,np.where(B_&~A_,-1,0))
    for i_ in np.nonzero(np.hypot(*(cc_[:,:2]-C[:2]).T)<260)[0] if len(XN_.X) else ():
        g_,t_=XN_.side(cc_[i_].astype(float),ud_[ii[i_]].astype(float),float(hw_[i_]),float(vv[ii[i_]][2])*2); sd2[i_]=g_ if np.isfinite(t_) else sd2[i_]
    del XN_; k=sd2!=0; q=cc_[k]; dd_=d2[k]*sd2[k][:,None]; h2_=vv[ii][k][:,2]; w2=hw_[k]; nn_=len(q); st_=pm(hx(0x55585a),m=2)
    if nn_:
        nx_=np.stack([-dd_[:,1],dd_[:,0]],1)
        for t in(-.62,.62):
            for o in(-.17,.17): obox(np.c_[q[:,:2]+nx_*o*.6+dd_*(w2+.55)[:,None],q[:,2]+h2_*t],np.c_[np.full(nn_,.60),np.full(nn_,.022),np.full(nn_,.03)],dd_[:,0],dd_[:,1],st_)
        pt=[];p0=np.c_[q[:,:2]-dd_*(w2*.7)[:,None],q[:,2]+h2_+.02]; p1=np.c_[q[:,:2]+dd_*(w2+1.1)[:,None],q[:,2]+h2_+np.minimum(w2*1.1+.5,2.2)]
        for o in(-.15,.15):
            n3=np.c_[-dd_[:,1],dd_[:,0],np.zeros(nn_)]*o; up=np.array([0,0,.014]); a_,b_=p0+n3,p1+n3; pt+= [np.stack([a_-up,b_-up,b_+up],1),np.stack([a_-up,b_+up,a_+up],1)]
        add(np.concatenate(pt),0,st_)
if PL:
    a_=np.array(PL); z_=zat(a_[:,0],a_[:,1]); g_=pm(hx(0x83888a),m=2)
    for s_ in(-.36,.36): obox(np.c_[a_[:,0]+np.cos(a_[:,2])*a_[:,3]*s_,a_[:,1]+np.sin(a_[:,2])*a_[:,3]*s_,z_+.38],np.c_[np.full(len(a_),.028),np.full(len(a_),.028),np.full(len(a_),.40)],np.cos(a_[:,2]),np.sin(a_[:,2]),g_)
import json as js_; J_=js_.load(open(D+'rail.json')); RV_=np.load(D+'rail_phys.npy',mmap_mode='r'); tp_=[]
for p_ in J_['phys']: # lanes with tram rails: no lorries or buses, a car now and then
    if p_['rail']!='tram' or p_['status']!='O' or p_['nv']<2: continue
    v_=np.asarray(RV_[p_['v0']:p_['v0']+p_['nv'],:2]).astype('f8')-O
    if np.hypot(*(v_-C).T).min()>TR+500: continue
    l_=np.hypot(*np.diff(v_,axis=0).T); s_=np.r_[0,np.cumsum(l_)]; u_=np.arange(0,s_[-1],2.); tp_.append(np.c_[np.interp(u_,s_,v_[:,0]),np.interp(u_,s_,v_[:,1])])
TRK=cKDTree(np.concatenate(tp_)) if tp_ else None
import street; log('street',street.street(dict(XING=XING,TRK=TRK,C=C,O=O,HKS=HKS,LH=LH,T=T,cz=cz,hv=hv,rv=rv,R=R,V=V,infr=infr,zat=zat,pm=pm,obox=obox,inst=inst,names=names,LG=LG,left=left,region=region,gcls=gcls,bldmask=bldmask,vat=vat,RN=RN,RP=RP,lic=lic,liw=liw,lif=lif,PTI=PTI,PTA=PTA,ENT=ENT,intr=intr,add=add,rn=rn,hx=hx,roofs=dict(cen=cen,zb=zb,H=H,bd=bd,area=np.abs(ar)/2,flat=B['roof']==0,ax=ax if len(i_roof) else np.zeros((len(B),2)),cls=cc,PV=PV,st=st,rq0=rq0))))
nlg_=len(LG); RM=A+'/src/views/rail_mesh.py'
if os.path.exists(RM) and V.get('rail',1):
    import importlib.util; sp_=importlib.util.spec_from_file_location('rail_mesh',RM); rm_=importlib.util.module_from_spec(sp_); sp_.loader.exec_module(rm_); ra=rm_.rail_scene(dict(C=C,O=O,R=R,infr=infr,zat=zat,pm=pm,add=add,obox=obox,inst=inst,lights=LG,ldtype=LG[0].dtype,view=V,left=left,region=region)); log('railways',ra)
RTR=[g for g in LG[nlg_:] if (g['k']==1).all()]
if tr:
    t=np.concatenate(tr)
    if DKT: # traffic on bridges with a model: into the carriageway of the model
        DK=deckfit.Deck(DKT); nf_=0
        for i in np.nonzero(bridge_spans.inspan(t[:,0]+O[0],t[:,1]+O[1],t[:,2],'deck'))[0]:
            q_=DK.fit(t[i,0],t[i,1],t[i,2],np.cos(t[i,3]),np.sin(t[i,3]),1.75,6.)
            if q_: t[i,:3]=q_; nf_+=1
            elif TDK.u and np.isfinite(TDK.top(*t[i:i+1,:3].T)[0]): t[i,2]=np.nan     # no carriageway of the model at this place: no vehicle in the parapet
        t=t[np.isfinite(t[:,2])]; log('vehicles fitted to a bridge deck',nf_)
    if RTR: # nothing drives where a tram stands
        g_=np.concatenate(RTR); tq=np.concatenate([g_['p']-g_['n']*u_ for u_ in((0,8) if region else(0,8,16,24,32))]); dd,_=cKDTree(tq*[1,1,2.]).query(t[:,:3]*[1,1,2.]); t=t[dd>9]
    k=infr(t[:,0],t[:,1],10.,mx=TR)&(np.hypot(t[:,0]-C[0],t[:,1]-C[1])>max(7.,float(V.get('carsfrom',0)))); t=t[k]; r=rn.random(len(t)); me=np.where(r<.62,8,np.where(r<.76,9 if vleft else 8,np.where(r<.86,10,np.where(r<.915,(12 if vleft else 11),np.where(r<.95,8,13))))); q_=np.isin(rgat(t[:,0],t[:,1]),(1,2))!=vleft; me=np.where(q_&(me==9),8,np.where(q_&np.isin(me,(11,12)),10,me)); log('kinds of vehicles for',['mainland','Hong Kong','Macau'][rgv],np.bincount(me-8,minlength=6).tolist(),'in the other traffic area',int(q_.sum())); me=np.where(np.isin(t[:,4],(6,7))&(me>=11),8,me)
    if TRK is not None: on_=TRK.query(t[:,:2])[0]<2.4; dc_=np.hypot(t[:,0]-C[0],t[:,1]-C[1]); k=~on_|((me<=9)&(rn.random(len(t))<.25)&(dc_>60)); t,me=t[k],me[k]
    if float(V.get('h',99))<12: me=np.where((me==13)&(np.hypot(t[:,0]-C[0],t[:,1]-C[1])<120),8,me)   # no lorry in front of a camera at street level
    if len(XING): u_=np.c_[np.cos(t[:,3]),np.sin(t[:,3])]; hl_=np.array([4.5,4.5,7.,12.,12.,8.4])[me-8]/2; on_=np.zeros(len(t),bool); [on_.__ior__(shapely.contains_xy(XING[1],*(t[:,:2]+u_*(hl_*a_)[:,None]).T)) for a_ in(-1.15,-.5,0,.5,1.15)]; log('vehicles off the crossings',int(on_.sum())); t,me=t[~on_],me[~on_]
    keep_=carpack.keep(t[:,:4],np.array([4.6,4.6,7.,12.,12.,8.5])[me-8],np.array([1.9,1.9,2.1,2.55,2.55,2.5])[me-8]) if len(t) else np.ones(0,bool); log('vehicles too close to another one',int((~keep_).sum()))
    t,me=t[keep_],me[keep_]; d=np.hypot(t[:,0]-C[0],t[:,1]-C[1]); cn_=names.index('car_n'); me=np.where(d<450,np.where(me==8,cn_+rn.integers(0,2,len(me)),me-7+cn_),me)
    for a_ in V.get('carsout',()): q_=np.array(ll2xy(*a_[:2]),float).ravel()-O; k=np.hypot(t[:,0]-q_[0],t[:,1]-q_[1])>a_[2]; log('vehicle left out',int((~k).sum())); t,me=t[k],me[k]   # single vehicles left out: [lon,lat,radius]
    inst(t[:,:3],t[:,3],1,1,me,rn.integers(0,2**31,len(t))); hx_=np.cos(t[:,3]),np.sin(t[:,3]); d=np.hypot(t[:,0]-C[0],t[:,1]-C[1]); near_=d<1200
    hx_=np.cos(t[:,3]),np.sin(t[:,3]); near_=d<1200; ln_=np.where(me>=cn_,np.array([4.5,4.5,4.5,7.,12.,12.,8.4])[(me-cn_).clip(0,6)],np.array([4.5,4.5,5.,12.,12.,8.5])[(me-8).clip(0,5)])
    for sd_,m_ in((0.,near_&(d>=160)),(.62,d<160),(-.62,d<160)): # far away one light per vehicle, close by one per lamp
        q=np.zeros(m_.sum(),LG[0].dtype); f_=ln_/2+.12; q['p']=np.c_[t[:,0]+hx_[0]*f_-hx_[1]*sd_,t[:,1]+hx_[1]*f_+hx_[0]*sd_,t[:,2]+.68][m_]; q['n']=np.c_[hx_[0],hx_[1],np.full(len(t),-.12)][m_]; q['e']=np.array([1.05,1,.9])*(10. if sd_==0 else 5.); q['k']=1; q['r']=.12 if sd_==0 else .07; LG.append(q)
    log('vehicles',len(t))
if IN:
    IN=np.concatenate(IN)
    for a_ in V.get('treesout',()): q_=np.array(ll2xy(*a_[:2]),float).ravel()-O; IN=IN[np.hypot(IN['p'][:,0]-q_[0],IN['p'][:,1]-q_[1])>a_[2]]   # single trees left out: [lon,lat,radius]
    d_=np.linalg.norm(IN['p']-[C[0],C[1],cz],axis=1); fn_=names.index('fine0'); mp_=np.arange(len(names)); a_=V.get('fineleaves',260.)   # small leaves close by, feathered palms
    for i_,j_ in {0:0,1:1,2:0,3:2,4:2,5:3,6:4,names.index('near_broad'):0,names.index('near_broad')+1:1,names.index('near_round'):2,names.index('near_tall'):3,names.index('near_cone'):4}.items(): mp_[i_]=fn_+j_
    pq_=IN['m']==7; log('palms',int(pq_.sum()),'with a crown wider than 7 m',int((pq_&(IN['s']>9.3)).sum())); IN['s'][pq_]=np.minimum(IN['s'][pq_],9.3); IN['z'][pq_]=np.minimum(IN['z'][pq_],18.)   # size came from the surveyed crown of a broadleaf tree; a palm crown is .75 s wide: 7 m at most, height 18 m at most
    q_=(d_<a_)&(IN['s']>4.5); IN['m'][q_]=mp_[IN['m'][q_]]; q_=(d_<700)&(IN['m']==7); IN['m'][q_]=names.index('near_palm'); IN.tofile(OUT+'/inst.bin'); log('trees with small leaves',int(((IN['m']>=fn_)&(IN['m']<fn_+5)).sum()))
np.concatenate(LG).tofile(OUT+'/lights.bin')
for a_ in LMW: log('display windows of',a_[0],landmark_walls.shops(*a_,pm,add))
import relief; FT.flush(); FI_.flush(); pml_=np.array(pm.l,float); log('storeys set on the foot of flat walls',relief.anchor(np.memmap(OUT+'/tri.bin','f4','r').reshape(-1,3,3),np.fromfile(OUT+'/tinfo.bin','u4'),pml_,BAYS))
for a_ in LMW: log('near walls of',a_[0],landmark_walls.draw(*a_,obox,pm))
for i_ in V.get('podium_bld',()): q_=np.load(D+'bld_items.npy',mmap_mode='r')[i_]; PODB.append((str(i_),q_['x0']-O[0],q_['y0']-O[1],q_['x1']-O[0],q_['y1']-O[1],float(np.ravel(zat(np.array([(q_['x0']+q_['x1'])/2-O[0]]),np.array([(q_['y0']+q_['y1'])/2-O[1]])))[0])))   # large flat roofs of mapped buildings that shall carry plant by rule
log('plant on podium roofs',factory_walls.podiums(np.memmap(OUT+'/tri.bin','f4','r').reshape(-1,3,3),PODB,C,pm,obox)) if PODB else None
log('plant on factory roofs',factory_walls.roofs(np.memmap(OUT+'/tri.bin','f4','r').reshape(-1,3,3),C,O,pm,obox,V.get('factory',260.)))
if V.get('relief'):  log('relief of near model walls',relief.draw(dict(T=np.memmap(OUT+'/tri.bin','f4','r').reshape(-1,3,3),I=np.fromfile(OUT+'/tinfo.bin','u4'),pmt=pml_,bays=BAYS,C=np.array([C[0],C[1],float(cz)]),pm=pm,obox=obox,sg=np.fromfile(OUT+'/signs.bin',sg.dtype)),float(V['relief'])))
if BX: np.concatenate(BX).tofile(OUT+'/boxes.bin')
if TT: np.concatenate(TT).tofile(OUT+'/tt.bin')
CW_={(.17,.155,.125):6,(.045,.04,.03):7,(.4,.34,.26):6,(.24,.2,.145):6,(.06,.05,.036):7}; pm.l=[(*k_[:7],CW_[tuple(float(v_) for v_ in k_[3:6])]) if tuple(float(v_) for v_ in k_[3:6]) in CW_ and k_[7]==0 else k_ for k_ in pm.l]   # windows of buses, trams and trains get an inside
pm.save(OUT+'/pm.bin'); 
FT.close(); FI_.close()
if 'capz' in V: # a mapped footbridge that would come up through the canopy above it ends just below the canopy: [lon, lat, radius, z]
    t_=np.memmap(OUT+'/tri.bin','f4','r+').reshape(-1,3,3); q_=np.fromfile(OUT+'/tinfo.bin','u4')[:len(t_)]>>28
    for a_ in V['capz']:
        c_=np.ravel(ll2xy(*a_[:2]))-O[:2]; d_=np.hypot(t_[:,:,0]-c_[0],t_[:,:,1]-c_[1]).max(1); i_=np.nonzero((q_==0)&(d_<a_[2])&(t_[:,:,2].max(1)>a_[3])&(t_[:,:,2].max(1)<a_[3]+3))[0]; e_=np.asarray(t_[i_]); e_[:,:,2]=np.minimum(e_[:,:,2],a_[3]); t_[i_]=e_; log('footbridge faces kept below a canopy',len(i_))
    t_.flush(); del t_
for a_ in V.get('pane',()): # one plain face in the middle of a glass front takes the surface of the pane beside it: [lon, lat, z]
    t_=np.memmap(OUT+'/tri.bin','f4','r').reshape(-1,3,3); q_=np.memmap(OUT+'/tinfo.bin','u4','r+'); c_=np.r_[np.ravel(ll2xy(*a_[:2]))-O[:2],a_[2]]; d_=np.linalg.norm(t_.mean(1)-c_,axis=1); i_=np.nonzero((d_<.3)&(q_[:len(t_)]>>28==0))[0]; j_=np.nonzero((d_<3)&(q_[:len(t_)]>>28==6))[0]
    if len(i_) and len(j_): q_[i_]=q_[j_[np.argmin(d_[j_])]]
    log('faces set to the pane beside them',len(i_) if len(j_) else 0); q_.flush(); del q_,t_
if 'joint' in V: # slivers and bands between the wall strips of near houses, see joints.py
    import joints; t_=np.memmap(OUT+'/tri.bin','f4','r+').reshape(-1,3,3); q_=np.memmap(OUT+'/tinfo.bin','u4','r+'); w_=np.array([int(k_[6])>>20 in(0,400) for k_ in pm.l])
    for a_ in V['joint']: log('joints of near walls: slivers closed, corners moved, faces of bands set',*joints.close(t_,q_,np.ravel(ll2xy(*a_[:2]))-O[:2],a_[2],lambda i_: w_[i_]))
    t_.flush(); q_.flush(); del t_,q_
sa,se=np.radians(V.get('sun',[232,42])); day=dict(sun=[float(np.sin(sa)*np.cos(se)),float(np.cos(sa)*np.cos(se)),float(np.sin(se))])
json.dump(dict(bays=BAYS,**({'lwall':LWALL} if LWALL else {}),**({'woodpoly':[[float(v_) for v_ in np.array(ll2xy(*q_),float)-O[:2]] for q_ in V['woodpoly']]} if 'woodpoly' in V else {}),stamp=STAMP,format=2,cam=dict(p=[float(C[0]),float(C[1]),float(cz)],**CAMJ,w=W_,h=H_,cx=.5,cy=cyy),day=False,**day,wet=V.get('wet',0.),body=V.get('body',[.020,.034,.034] if region else [.050,.055,.042]),wind=V.get('wind',1.3 if region or O[1]<-20000 else .22),vis=V.get('vis',26000.),**{k_:V[k_] for k_ in('vis_day','clouds','clouds_night','dusk','wind_night') if k_ in V},wakes=WK,ambient=V.get('ambient',1.),glow=V.get('glow',1.),meshes=mj,atlas=dict(file='atlas.bin',w=AW,h=at.shape[0],c=1),tex=tex,ground=lev,dem=demj),open(OUT+'/scene.json','w'))
log('walls of ventilation, power and pumping buildings',NUT[0],len(UTIL.g)); log('walls of theatres',NVE[0]); log('glass slivers made plain',NSL[0],'halves of rectangles set to one surface',NQU[0]); log('triangles',NTRI,'materials',len(pm.l),'boxes',sum(map(len,BX)))
import resource; log('peak MB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024)
