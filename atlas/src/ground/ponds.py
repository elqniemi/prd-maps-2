"""ponds.py [hk] [write] | swap: fish farms and other land that OSM tags like water.
Class 22 came from landuse=aquaculture, which stands both for single ponds and for the ground of whole farms. Whole farms become class 60 (dike ground, dry); 22 is left for pond surfaces.
Farms without mapped ponds get ponds traced from the Sentinel-2 mosaic (albedo_10.tif, 10 m, 2023-2025): dikes are brighter than the ponds, a watershed on the brightness follows them. A traced pond is kept only
where the satellite land cover (WorldCover 2021) says water; larger parts that it sees as cropland become class 31 (the old row; the dike ground is then a new row). Dry patches lie above all water: 61 yard (buildings + 4 m), 62 verge of roads, tracks and railways.
Boatyards and pumping stations tagged as water become 61. Rows keep number and outline, some change their class; new rows follow at the end. Without `write`: data/tmp_ground/ponds.npz only; `write` puts the tables into data/tmp_ground/new, `swap` moves them in place. Everything new is q 2."""
import sys,os,json,glob,time,shutil,numpy as np,shapely,shapely.geometry,rasterio,pyarrow.parquet as pq
from rasterio.windows import Window; from rasterio.features import rasterize,shapes; from rasterio.transform import Affine; from scipy import ndimage as nd; from skimage.segmentation import watershed; from skimage.morphology import h_minima; from shapely import STRtree
A='/home/user/prd-atlas/'; sys.path[:0]=[A+'src/common',A+'src/ground']; N=A+'data/staging_edge/'; D=A+'data/derived/'; T=A+'data/raw/terrain/'; BK=A+'data/tmp_ground/ar_before/'; t0=time.time(); say=lambda *a: print(*a,round(time.time()-t0),flush=True)
F=('ar_items','ar_rings','ar_verts','ar_attr'); done=lambda s: bool((np.load(dict(edge=N,main=D)[s]+'ar_items.npy',mmap_mode='r')['cls']==60).any())      # class 60 exists only after this script has run: then start from the tables kept from before it
DONE={s:done(s) or 'keep' in sys.argv for s in('main','edge')}; src=lambda s,n: np.load((BK+s+'_'+n+'.npy') if DONE[s] else dict(edge=N,main=D)[s]+n+'.npy',mmap_mode='r')
I,R,V=(src('edge',n) for n in F[:3]); n0=len(I); CL=np.asarray(I['cls']).copy(); YARD,VERGE,DIKE=61,62,60; PR={60:33,61:38,62:37,22:34}
def rings(I,R,V,i): r=R[int(I['ring0'][i]):int(I['ring0'][i])+int(I['nring'][i])].astype(int); return [np.asarray(V[s:s+c],float) for s,c in r]
def poly(I,R,V,i): q=rings(I,R,V,i); g=shapely.Polygon(q[0],q[1:]); return g if g.is_valid else shapely.make_valid(g)
def parts(g,m=3.): return [p for p in shapely.get_parts(g).tolist() if p.geom_type=='Polygon' and p.area>m] if g is not None and not g.is_empty else []
def tags(rows):
    want=np.unique(np.asarray(I['seed'])[rows]); o={}
    for f in [A+'data/raw/ground/areas.parquet']+sorted(glob.glob(A+'data/raw/ground/edge_*/areas.parquet')):
        for b in pq.ParquetFile(f).iter_batches(100000,columns=['id','tags']):
            s=(b['id'].to_numpy()*2654435761)&0xffffffff
            for j in np.nonzero(np.isin(s,want))[0]: o.setdefault(int(s[j]),json.loads(b['tags'][int(j)].as_py()))
    return o
class Near:   # items by their box, for quick reading around a place: sorted by the left edge, the few wide ones apart
    def __init__(s,I,k):
        b=np.stack([np.asarray(I[n],float)[k] for n in('x0','y0','x1','y1')],1); w=b[:,2]-b[:,0]; s.k=k; s.b=b; o=np.argsort(b[:,0],kind='stable'); s.n=o[w[o]<=400]; s.f=o[w[o]>400]; s.x=b[s.n,0]
    def __call__(s,q,m=0):
        a,c=np.searchsorted(s.x,(q[0]-m-400,q[2]+m)); c=np.r_[s.n[a:c],s.f]; b=s.b[c]; return s.k[np.sort(c[(b[:,2]>q[0]-m)&(b[:,0]<q[2]+m)&(b[:,3]>q[1]-m)&(b[:,1]<q[3]+m)])]
al=rasterio.open(N+'albedo_10.tif'); wc=rasterio.open(T+'wc2021_10.tif'); lcv=rasterio.open(N+'landcover_10.tif')
def rd(d,b): a,t=d.bounds.left,d.bounds.top; c0,r0,c1,r1=int((b[0]-a)//10),int((t-b[3])//10),int((b[2]-a)//10)+1,int((t-b[1])//10)+1; w=Window(c0,r0,c1-c0,r1-r0); return d.read(window=w,boundless=True,fill_value=0),(a+c0*10,t-r0*10)
DISK=np.hypot(*np.ogrid[-9:10,-9:10])<=9.2                                      # 23 m around: wider than a dike, narrower than a pond
def trace(g,free,U=4,h=8.):
    """ponds inside `free` (part of farm g). Returns outlines"""
    b=np.array(g.bounds)+[-60,-60,60,60]; a,(x,y)=rd(al,b); w,_=rd(wc,b); a=a.astype('f4'); s=a[0]*.6+a[1]*.4; s=nd.zoom(s,U,order=3,grid_mode=True,mode='nearest'); q=10./U; tr=Affine(q,0,x,0,-q,y); s=nd.gaussian_filter(s,1.6); s=s-nd.gaussian_filter(nd.grey_opening(s,footprint=DISK),4)      # narrow bright lines (dikes) above their surroundings, also between bright ponds
    bare=nd.zoom(nd.gaussian_filter((a[0]>a[1]).astype('f4'),.6),U,order=1,grid_mode=True,mode='nearest')>.5             # reddish: soil, concrete, dry ponds
    wat=(w[0]==80).astype('f4'); wat=nd.zoom(nd.gaussian_filter(wat,.7),U,order=1,grid_mode=True,mode='nearest'); fp=parts(free)
    if not fp: return []
    fr=rasterize([(p,1) for p in fp],s.shape,transform=tr,fill=0).astype(bool); L=watershed(s,nd.label(h_minima(s,h))[0],watershed_line=True); d=nd.distance_transform_edt(L>0); m=(d>1.25)&fr&(wat>=.45)&~bare; L=np.where(m,L,0).astype('i4'); o=[]
    for p,v in shapes(L,mask=m,transform=tr,connectivity=4):
        p=shapely.geometry.shape(p); p=p.buffer(-3).buffer(3) if p.area>260 else None      # no necks and spikes
        for z in parts(p,250.):
            z=shapely.Polygon(z.exterior,[k for k in z.interiors if shapely.Polygon(k).area>150]).simplify(3.2)
            if z.is_valid and z.area>250 and z.area/z.length>3.2: o.append(z)
    return o
def fields(g,ponds,rest):
    """part of a farm that the satellite sees as cropland, well away from the ponds"""
    if g.area<3e4 or g.bounds[0]<-149000 or g.bounds[1]<-119000: return None
    w,(x,y)=rd(wc,g.bounds); m=nd.gaussian_filter((w[0]==40).astype('f4'),1.5)>.55; f=shapely.union_all([shapely.geometry.shape(p) for p,v in shapes(m.astype('u1'),mask=m,transform=Affine(10,0,x,0,-10,y))]).intersection(g) if m.any() else shapely.Polygon()
    if ponds: f=f.difference(shapely.union_all(ponds).buffer(14))
    if rest is not None: f=f.difference(rest.buffer(4))
    f=f.buffer(-18).buffer(18).simplify(4); return f if f.area>8e3 else None
DOCKS=[]; NEW=[]                                                                     # (polygon, class)
def add(g,c,m=3.):
    for p in parts(g,m):
        p=shapely.orient_polygons(shapely.Polygon(p.exterior,[h for h in p.interiors if shapely.Polygon(h).area>4]),exterior_cw=False); NEW.append((p,c))
LI=np.load(N+'ln_items.npy',mmap_mode='r'); LV=np.load(N+'ln_verts.npy',mmap_mode='r'); BI,BR,BV=(np.load(N+f'bld_{n}.npy',mmap_mode='r') for n in('items','rings','verts')); BN=Near(BI,np.nonzero(np.asarray(BI['h'])>0)[0])
line=lambda k: shapely.LineString(np.asarray(LV[LI['v0'][k]:LI['v0'][k]+LI['nv'][k],:2],float))
def bld(b,m=6): return [(int(k),poly(BI,BR,BV,k)) for k in BN(b,m)]
def hk(W,TG):
    """yards and pumping stations tagged as water. No slipways: no source at hand shows any at Cheung Sha Wan (OSM has none, the official 5 m terrain model no ramps)"""
    n=[0,0]
    for i in W:
        t=TG.get(int(I['seed'][i]),{}); a=t.get('waterway')=='boatyard'; b=t.get('man_made')=='pumping_station' and t.get('natural')!='water'
        if a or b: CL[i]=YARD; n[b]+=1; print('  yard' if a else '  pumping station',i,t.get('name:en') or t.get('name'),round(float(I['area'][i])))
    say('boatyards, pumping stations',n)
import re,shapely.affinity; from collections import Counter
WAT=re.compile('亭|阁|閣|榭|舫|轮|輪|船|碉楼|钓|釣|桥|橋|台|塔|廊|Pavilion|皇宮|水上|太空館|公園|公园')
def smp(d,g,q): b=g.bounds; X,Y=np.meshgrid(np.arange(b[0]+q/2,b[2],q),np.arange(b[1]+q/2,b[3],q)); k=shapely.contains_xy(g,X,Y); return np.array([v[0] for v in d.sample(list(zip(X[k],Y[k])))]) if k.any() else np.zeros(0)
def small(W,TG):
    """ordinary buildings inside mapped ponds, basins and sewage ponds get dry ground. Water stays below: lakes, reservoirs, canals; where the satellite sees water at the building; pavilions, boats, towers by name; small buildings in parks; single huts far from the bank"""
    W=np.array([i for i in W if CL[i] in(24,25,46) and (lambda t:t.get('water') not in('lake','reservoir','canal','drain','sea','river','stream','lock','reflecting_pool','fountain') and t.get('waterway')!='dock' and t.get('landuse')!='reservoir')(TG.get(int(I['seed'][i]),{}))]); G=[poly(I,R,V,i) for i in W]; b=BN.b; j,k=STRtree(G).query(shapely.points((b[:,0]+b[:,2])/2,(b[:,1]+b[:,3])/2),predicate='within'); B=BN.k[j]; P=[poly(BI,BR,BV,int(a)) for a in B]; cov=np.zeros(len(W)); np.add.at(cov,k,[p.intersection(G[a]).area for p,a in zip(P,k)]); cov/=[g.area for g in G]; cnt=np.bincount(k,minlength=len(W))
    lc=np.asarray(LI['cls']); BR_=Near(LI,np.nonzero((((np.asarray(LI['flags'])&1)>0)&(lc>=8)&(lc<=13))|(lc==37))[0]); PA=Near(I,np.nonzero(np.isin(CL,(11,44)))[0])
    wp=pq.read_table(D+'water_poly.parquet'); WS=[shapely.from_wkb(x) for x,z in zip(wp['geometry'].to_pylist(),wp['kind'].to_pylist()) if z==1]; TS=STRtree(WS); SB={int(a) for a in np.unique(k) if sum(WS[z].intersection(G[a]).area for z in TS.query(G[a],predicate='intersects'))>.5*G[a].area}      # bays mapped as natural=water
    DR={}
    def pier(p,g):                                                         # a pier or footbridge leads to it over the water: it stands on a platform
        q=p.buffer(4); s=p.area<450 and p.intersection(g).area>.3*p.area; return any(l.intersects(q) and (s or l.intersection(g).length>5) for l in(line(z) for z in BR_(p.bounds,4))) or any(z.intersects(q) and z.intersection(g).area>10 for z in(poly(I,R,V,z) for z in PA(p.bounds,4)))
    nm=pq.read_table(N+'bld_ids.parquet',columns=['name','name_en']).take(B).to_pylist(); PN=Near(I,np.nonzero(np.isin(CL,(1,57,53,52,2,48)))[0]); why=Counter(); L=[]
    for a,p,q,t in zip(k,P,B,nm):
        g=G[a]; c=smp(wc,p.buffer(8),3.); m=p.centroid; n=(t['name'] or '')+(t['name_en'] or ''); park=p.area<900 and any(poly(I,R,V,z).contains(m) for z in PN((m.x,m.y,m.x,m.y)))
        w='satellite sees water' if (c>0).any() and (c==80).mean()>=.4 else 'name' if WAT.search(n) else 'on a pier or footbridge' if pier(p,g) else 'in the sea' if a in SB else 'gallery at the water' if p.length>150 and p.buffer(-3.2).area<.08*p.area else 'beside the water' if p.intersection(g).area<.2*p.area else '' if cov[a]>.25 else 'small, in a park' if park else 'small, far from the bank' if p.area<150 and cnt[a]<=3 and g.boundary.distance(p)>10 else ''
        why[w or 'dry']+=1; L.append((int(q),int(W[a]),w)); 
        if not w: DR.setdefault(int(a),[]).append(p.buffer(4,join_style='mitre'))
    for a,u in sorted(DR.items()):
        u=shapely.union_all(u); 
        if CL[W[a]]!=46: add(u.intersection(G[a].buffer(1.5)),YARD)
        elif cov[a]<=.5: CL[W[a]]=YARD; add(G[a].difference(u),46)             # tank surfaces are painted above class 61: yard below, the rest of the tank on top
    for a in np.nonzero(cov>.5)[0]: CL[W[a]]=YARD                              # overbuilt: the basin is gone
    say('buildings in ponds and basins',dict(why),'overbuilt',int((cov>.5).sum())); return L
def farms(W,TG):
    W22=np.nonzero(CL==22)[0]; WN=Near(I,np.nonzero(np.isin(CL,(22,23,24,25)))[0]); lm=rasterio.open(N+'land_mask_10.tif'); lc=np.asarray(LI['cls']); f=np.asarray(LI['flags']); RN=Near(LI,np.nonzero((((lc>=1)&(lc<=17))|((lc>=22)&(lc<=26)))&(f&3==0)&~np.isin(lc,(10,11,12)))[0]); st=Counter(); wp=pq.read_table(D+'water_poly.parquet'); WK=[shapely.from_wkb(x) for x,z in zip(wp['geometry'].to_pylist(),wp['kind'].to_pylist()) if z in(1,2)] if 'geometry' in wp.column_names else []; WT=STRtree(WK); FM=[]
    for i in W22:
        g=poly(I,R,V,i); A_=g.area; b=g.bounds; q=[z for z in WN(b) if z!=i and I['area'][z]<A_*.98]; inn=[poly(I,R,V,z) for z in q]; inn=[p.intersection(g) for p in inn if p.representative_point().within(g)]; U=shapely.union_all(inn) if inn else shapely.Polygon(); s=U.area/A_; B=[p for _,p in bld(b) if p.representative_point().within(g)]; RD=[(line(k),float(LI['width'][k])) for k in RN(b)]; RD=[(l,w) for l,w in RD if l.intersection(g).length>25 and l.intersection(g.buffer(-4)).length>15]
        mapped=len(inn)>=2 or s>.03; big=A_>=1e4 or (A_>3000 and (len(B)>0 or len(RD)>0))
        if not(mapped or big or B): st['single pond, unchanged']+=1; continue
        sea=1-np.mean(smp(lm,g,max(10,A_**.5/60)))
        if sea>.8: st['in the sea, unchanged']+=1; continue
        yd=[p.buffer(4,join_style='mitre') for p in B]; vg=[l.buffer(w/2+1.6,cap_style='flat') for l,w in RD]; YU=shapely.union_all(yd) if yd else shapely.Polygon(); VU=shapely.union_all(vg).difference(YU) if vg else shapely.Polygon(); new=[]
        few=mapped and s<.35 and A_>5e4                                       # only a corner of the farm has mapped ponds: the rest is traced like the others
        if (not mapped and big) or few:
            free=g.buffer(-2).difference(shapely.union_all([YU,VU,U.buffer(4)])); new=trace(g,free); s2=sum(p.area for p in new)/A_; w=smp(wc if b[0]>-149000 and b[1]>-119000 else lcv,g,max(10,A_**.5/60)); ws=np.isin(w,(80,)).mean() if b[0]>-149000 and b[1]>-119000 else 1.
            if len(new)<=1 and A_<3e4 and ws>.5: new=[]; mode='one pond'
            else: mode='mapped in part, rest traced' if few else 'traced'
        else: mode='mapped' if mapped else 'one pond'
        if mode=='one pond':                                                  # stays water, only house and road dry
            add(YU.intersection(g),YARD); add(VU.intersection(g),VERGE,6); st['one pond, dry patches']+=1; FM.append((int(i),mode,A_,1.)); continue
        fl=fields(g,new+inn,YU); CL[i]=31 if fl is not None else DIKE; sg=WT.query(g,predicate='intersects'); 
        if fl is not None: add(g.difference(fl),DIKE); st['with fields']+=1; st['ha fields']+=round(fl.area/1e4)
        for p in new: add(p,22)
        if 'mapped' in mode: add(VU.intersection(U),VERGE,6)
        add(YU.intersection(g),YARD)
        r=shapely.union_all([WK[z] for z in sg]).intersection(g) if len(sg) else shapely.Polygon()          # river or sea inside the outline stays open water
        if r.area>200: st['with river or sea inside']+=1; st['ha river or sea inside']+=round(r.area/1e4)
        st[mode]+=1; st['ponds traced']+=len(new); st['ha '+mode]+=round(A_/1e4); FM.append((int(i),mode,A_,(s if mode=='mapped' else s2+s)))
    say('aquaculture',len(W22),dict(st)); return FM
def docks(W,TG):
    """mapped dry docks: dry floor (61); the renderer sinks them (docks.json: axis a-b, half width, height of floor and rim; depth is a rule by width, 6, 10 or 12.5 m). Left as water: one basin that the satellite sees full (Niutou island)"""
    o=[]; dm=rasterio.open(N+'dem_10.tif'); lm=rasterio.open(N+'land_mask_10.tif')
    for i in W:
        t=TG.get(int(I['seed'][i]),{})
        if t.get('dock')!='drydock': continue
        g=poly(I,R,V,i)
        if np.mean(smp(wc,g,8)==80)>.8: continue
        c=np.asarray(g.minimum_rotated_rectangle.exterior.coords)[:4]; e=[np.hypot(*(c[1]-c[0])),np.hypot(*(c[2]-c[1]))]; a,b=((c[0]+c[1])/2,(c[2]+c[3])/2) if e[1]>e[0] else ((c[1]+c[2])/2,(c[3]+c[0])/2); w,l=min(e),max(e); u=(b-a)/l; z=smp(dm,g.buffer(25).difference(g.buffer(6)),5); z=z[z>1]; rim=float(np.median(z)) if len(z) else 3.5
        ea,eb=(1-np.mean(smp(lm,shapely.Point(p).buffer(45).difference(g.buffer(3)),6)) for p in(a-u*40,b+u*40)); a=a+u*(16 if ea>.25 else 2); b=b-u*(16 if eb>.25 else 2)     # the gate towards the water stays as a strip of ground
        d=6. if w<30 else 10. if w<50 else 12.5; CL[i]=YARD; o.append(dict(row=int(i),name=t.get('name:en') or t.get('name') or '',a=[round(float(z),1) for z in a],b=[round(float(z),1) for z in b],hw=round(float(w)/2-.5,1),floor=round(rim-d,2),rim=round(rim,2),sea=[round(float(ea),2),round(float(eb),2)],bld=[k for k,p in bld(g.bounds,0) if p.representative_point().within(g)],q=2))
    say('dry docks',len(o),'buildings in them',sum(len(z['bld']) for z in o)); return o
def write():
    P=[p for p,_ in NEW]; C=np.array([c for _,c in NEW],'u1'); from classes import AR
    NW_={N:A+'data/tmp_ground/new/edge/',D:A+'data/tmp_ground/new/main/'}; [os.makedirs(v,exist_ok=True) for v in NW_.values()]      # first into data/tmp_ground/new, `swap` moves them in place
    for d in NW_.values():
        if DOCKS:
            with open(d+'docks.json.tmp','w') as f: json.dump(DOCKS,f,ensure_ascii=False,indent=0)
            os.replace(d+'docks.json.tmp',d+'docks.json')
    import importlib; ed=importlib.import_module('edge'); os.makedirs(BK,exist_ok=True)
    for s,d in(('main',D),('edge',N)):
        T_=[np.array(src(s,n)) for n in F]; i,r,v,q=T_; m=len(i)
        for n in F:
            if not DONE[s]: shutil.copy2(d+n+'.npy',BK+f'{s}_{n}.npy.new'); os.replace(BK+f'{s}_{n}.npy.new',BK+f'{s}_{n}.npy')
        bb=shapely.bounds(np.array(P)) if P else np.zeros((0,4)); k=np.nonzero((bb[:,2]>-150000)&(bb[:,3]>-120000))[0] if s=='main' else np.arange(len(P)); c=CL[:m]; ch=c!=i['cls']; i['cls'][ch]=c[ch]; i['pr'][ch]=[AR[int(z)][2] for z in c[ch]]
        if not len(k): G=np.zeros(0,object); co=np.zeros((0,2)); o1=o2=np.zeros(1,int); bb=np.zeros((0,4)); k=np.zeros(0,int)
        else: G=np.array(P)[k]; _,co,(o1,o2)=shapely.to_ragged_array(G)
        rc=np.diff(o1)-1; kp=np.ones(len(co),bool); kp[o1[1:]-1]=False; J=np.zeros(len(G),i.dtype); J['x0'],J['y0'],J['x1'],J['y1']=bb[k].T; J['ring0']=o2[:-1]+len(r); J['nring']=np.diff(o2); J['cls']=C[k]; J['pr']=[AR[int(z)][2] for z in C[k]]; J['area']=shapely.area(G); J['seed']=(np.round(bb[k,0]*7+bb[k,1]*13).astype('i8')*2654435761)&0xffffffff; J['q']=2
        r2=np.column_stack([len(v)+np.r_[0,np.cumsum(rc)][:len(rc)],rc]).astype(r.dtype); out=(np.concatenate([i,J]),np.concatenate([r,r2]),np.concatenate([v,co[kp].astype(v.dtype)]),np.concatenate([q,np.zeros(len(J),q.dtype)]))
        for n,x in zip(F,out): np.save(NW_[d]+n+'.npy',x)
        if s=='edge': ed.E=NW_[d]; ed.tiles(out[0],'ar')
        else:
            sv=sys.argv; sys.argv=['build.py']; import build; sys.argv=sv; build.D=NW_[d]; build.tileindex(out[0],'ar')
        say(s,'rows',m,'class changed',int(ch.sum()),'new',len(J),{int(z):int((C[k]==z).sum()) for z in np.unique(C[k])})
def swap():
    for s,d in(('main',D),('edge',N)):
        q=A+f'data/tmp_ground/new/{s}/'; [os.replace(q+f,d+f) for f in sorted(os.listdir(q)) if f.startswith('ar_') or f=='docks.json']
        say(s,'in place',time.strftime('%d %H:%M',time.gmtime()))
if __name__=='__main__' and 'swap' in sys.argv: swap()
elif __name__=='__main__':
    W=np.nonzero(np.isin(CL,(22,23,24,25,46)))[0]; TG=tags(W); say('water-like areas',len(W)); hk(W,TG)
    if 'hk' not in sys.argv:
        import pickle; OUT=dict(farms=farms(W,TG),docks=docks(W,TG),small=small(W,TG)); DOCKS+=OUT['docks']; pickle.dump(OUT,open(A+'data/tmp_ground/ponds.pkl','wb'))
    np.savez(A+'data/tmp_ground/ponds.npz',cls=CL,wkb=np.array([shapely.to_wkb(p) for p,_ in NEW],object),c=[c for _,c in NEW])
    if 'write' in sys.argv: write()
