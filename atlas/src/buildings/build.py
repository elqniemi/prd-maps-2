"""Assemble bld_*.npy. stage 1: per 20 km block -> tmp npz; stage 2: merge sorted by 2 km tile, atomic mv."""
import sys,glob,os,re,json,shapely,numpy as np,pyarrow as pa,pyarrow.parquet as pq,time,rasterio,colorsys
from concurrent.futures import ProcessPoolExecutor
A='/home/user/prd-atlas'; R=A+'/data/raw/buildings/'; D=A+'/data/derived/'; TMP=R+'tmp/'; sys.path[:0]=[A+'/src/common',A+'/src/buildings']
from model import predict,tagh,RES,OFF,IND
IT=np.dtype([('x0','f4'),('y0','f4'),('x1','f4'),('y1','f4'),('ring0','u4'),('nring','u2'),('h','f4'),('h0','f4'),('roof','u1'),('roofh','f4'),('cls','u1'),('fr','u1'),('fg','u1'),('fb','u1'),('rr','u1'),('rg','u1'),('rb','u1'),('seed','u4'),('lm','u2'),('q','u1')])
X0,Y0=-150000.,-120000.; NTX,NTY=143,120
CSS=dict(white=(245,245,242),black=(40,40,42),grey=(140,140,140),gray=(140,140,140),lightgrey=(205,205,205),lightgray=(205,205,205),darkgrey=(95,95,95),darkgray=(95,95,95),silver=(192,196,200),red=(178,58,48),brown=(130,88,62),yellow=(226,200,110),orange=(214,140,70),beige=(226,214,188),blue=(86,122,168),lightblue=(160,196,220),green=(96,140,104),lightgreen=(160,200,150),darkgreen=(48,92,60),pink=(226,176,176),purple=(130,96,150),cream=(240,230,205),tan=(205,178,140),gold=(204,168,84),maroon=(112,40,40),teal=(48,128,128),navy=(40,56,100),ivory=(244,240,224),wheat=(232,214,170),khaki=(200,186,140),salmon=(226,150,128),darkred=(128,30,28),steelblue=(80,130,176),skyblue=(140,196,226),darkblue=(40,60,120))
def col(s):
    if not s: return (0,0,0)
    s=s.strip().lower().replace(' ','').replace('_','')
    m=re.fullmatch(r'#?([0-9a-f]{6})',s) or (re.fullmatch(r'#([0-9a-f]{3})',s))
    if m: x=m.group(1); x=x if len(x)==6 else ''.join(c*2 for c in x); c=tuple(int(x[i:i+2],16) for i in(0,2,4)); return c if any(c) else (1,1,1)
    return CSS.get(s,(0,0,0))
RS=dict(flat=0,gabled=1,saltbox=1,sawtooth=1,round=1,gambrel=1,skillion=0,hipped=2,half_hipped=2,mansard=2,pyramidal=3,dome=4,onion=4,spherical=4)
CL=dict(house=3,detached=3,farm=3,hut=3,cabin=3,bungalow=3,semidetached_house=3,terrace=3,villa=3,office=4,commercial=5,retail=5,hotel=5,supermarket=5,kiosk=5,parking=5,industrial=6,warehouse=6,shed=6,hangar=9,factory=6,storage_tank=6,manufacture=6,service=6,transformer_tower=6,greenhouse=6,school=7,university=7,college=7,kindergarten=7,hospital=7,civic=7,public=7,government=7,library=7,fire_station=7,train_station=8,transportation=8,stadium=10,sports_hall=10,sports_centre=10,grandstand=10,temple=11,shrine=11,church=7,chapel=7,cathedral=7,mosque=7,religious=11,monastery=11)
TEMPLE=re.compile('祠|庙|廟|寺$|寺院|观音|觀音|天后|宫$|宮$|关帝|關帝|temple|ancestral hall|tin hau',re.I); TNOT=re.compile('路|街|酒店|小学|大厦|站|广场|social|school|house|court|street|road',re.I)
def classify(c,name,lu,ar,h,L,W,n60,n200,comp,est,rect):
    n=len(ar); o=np.zeros(n,'u1'); t=np.array([CL.get(x,0) for x in c],'u1'); res=np.array([x in('apartments','residential','dormitory') for x in c])
    vill=(lu==14)|((ar<260)&(n60>=9)); farm=np.isin(lu,[0,5,8]); indl=lu==2; el=L/np.maximum(W,1)
    o[:]=0
    small=(ar<330)&(h<30); o[small&(vill|farm|(lu==1))]=3
    big=(ar>=330)&(h<36); o[big&(lu==1)]=2; o[big&(lu==14)]=np.where(ar[big&(lu==14)]>900,6,2)
    o[big&np.isin(lu,[0,5,6,8])]=np.where((ar[big&np.isin(lu,[0,5,6,8])]>700)&(h[big&np.isin(lu,[0,5,6,8])]<28),6,2)
    o[(h<45)&indl]=6; o[(h>=45)&indl]=np.where((ar>1300)[(h>=45)&indl],4,1)
    o[(h>=36)&~np.isin(lu,[2,3])&(o==0)]=1; o[(h>=30)&(o==0)&(ar<330)]=1; m=lu==3; o[m]=np.where((h[m]>45)&(ar[m]>900),4,5); m=m&(h>70)&(ar<800); o[m]=1
    o[(lu==4)|(lu==11)]=7; o[(lu==9)&(ar>400)]=8; o[(lu==12)&(ar>2500)]=10; o[lu==13]=6
    o[res]=np.where(h[res]>=36,1,np.where(ar[res]<220,3,2)); o[t>0]=t[t>0]; o[(o==3)&(h>=34)]=1
    for i in np.nonzero([bool(x) for x in name])[0]:
        x=name[i]
        if TEMPLE.search(x) and not TNOT.search(x) and h[i]<30 and ar[i]<4000: o[i]=11
        elif o[i] in(0,1,2,3,5):
            if re.search('学校|小学|中学|幼儿园|學校|小學|中學|幼稚園|大学|医院|醫院|school|hospital|college|图书馆',x,re.I) and h[i]<90: o[i]=7
            elif re.search('厂|仓|物流|車間|车间|工業|工业|industrial|factory|warehouse',x,re.I): o[i]=6
            elif re.search('大厦|中心|广场|廣場|大廈|写字楼|office|tower$',x,re.I) and h[i]>45 and ar[i]>900 and lu[i]!=1 and not res[i]: o[i]=4
            elif re.search('航站楼|客运大楼|terminal',x,re.I): o[i]=9
    return o
def roofs(cls,h,ar,L,W,rect,n60,seed,tag,tagrh,core):
    r=np.zeros(len(h),'u1'); rh=np.zeros(len(h),'f4'); u=((seed*2654435761)&0xffffffff)/4294967296.
    r[cls==11]=np.where((ar>90)&(rect>0.8),2,1)[cls==11]; r[(cls==11)&(rect<0.62)]=0; rh[cls==11]=np.clip(W*0.32,1.5,7)[cls==11]
    m=(cls==6)&(h<14)&(h>4)&(ar>500)&(rect>0.88)&(W<48)&(u<0.7); r[m]=1; rh[m]=np.clip(W[m]*0.07,0.8,3)
    m=np.isin(cls,(3,0))&(h<6.2)&(ar>25)&(ar<260)&(rect>0.85)&(L/np.maximum(W,1)>1.15)&(u<np.where(core,0.25,0.65)); r[m]=1; rh[m]=np.clip(W[m]*0.27,1.0,2.8)
    for i in np.nonzero([x is not None for x in tag])[0]:
        r[i]=RS.get(tag[i],0); rh[i]=0 if r[i]==0 else np.clip(W[i]*{1:.3,2:.3,3:.5,4:.5}[r[i]],1,min(18,h[i]*.6))
    k=np.isfinite(tagrh)&(tagrh>0)&(r>0)&(tagrh<h); rh[k]=tagrh[k]; return r,np.where(r>0,np.minimum(rh,h*0.55),0).astype('f4')
def poly(P):
    """Polygon array -> rings, verts (outer CCW, holes CW, open)"""
    P=shapely.orient_polygons(P,exterior_cw=False); co=shapely.to_ragged_array(P); v,(o1,o2)=co[1],co[2]
    rc=np.diff(o1)-1; keep=np.ones(len(v),bool); keep[o1[1:]-1]=False; return np.diff(o2).astype('u2'),rc.astype('u4'),v[keep].astype('f4')
ATT=np.dtype([('floors','u1'),('floors_src','u1'),('fmat','u1'),('rmat','u1'),('rdir','i2'),('status','u1'),('fix','u1')])   # fmat/rmat MAT, rdir roof ridge or slope direction (deg from N, -1 none), status 0 built 1 under construction 2 ruin
MAT=dict(glass=1,mirror=2,concrete=3,cement_block=3,brick=4,metal=5,metal_sheet=5,steel=5,stone=6,sandstone=6,marble=6,granite=6,plaster=7,stucco=7,tile=8,tiles=8,roof_tiles=8,wood=9,plastic=10,eternit=11,tar_paper=11,grass=12,copper=13,slate=14)
_bt=None
def zatt(n): a=np.zeros(n,ATT); a["rdir"]=-1; return a
def btags():
    global _bt
    if _bt is None: T=pq.read_table(R+'osm_btags.parquet'); K=re.compile('material|construction|roof:dir|roof:orient|ruins|levels'); _bt={i:json.loads(t) for i,t in zip(T['id'].to_pylist(),T['t'].to_pylist()) if K.search(t)}
    return _bt
CARD=dict(N=0,NNE=22,NE=45,ENE=67,E=90,ESE=112,SE=135,SSE=157,S=180,SSW=202,SW=225,WSW=247,W=270,WNW=292,NW=315,NNW=337)
def attr(t,a,z):
    f=t.get('building:levels'); 
    try: a['floors'][z]=a['floors'][z] or min(255,max(0,int(float(f)))) if f else a['floors'][z]
    except ValueError: pass
    a['fmat'][z]=MAT.get(t.get('building:material') or t.get('building:facade:material'),0); a['rmat'][z]=MAT.get(t.get('roof:material'),0); d=t.get('roof:direction'); a['rdir'][z]=-1
    if d: a['rdir'][z]=CARD.get(d.upper(),int(float(d))%360 if re.fullmatch(r'[0-9.]+',d) else -1)
    a['status'][z]=1 if t.get('building')=='construction' else 2 if t.get('ruins')=='yes' or t.get('building')=='ruins' else 0
q_of=lambda s:[0,1,1,2,3,1,2,2][int(s)]
_g={}
def ground_ctx(x,y):
    """open ground: True where the point lies in a mapped park / square / garden / pitch / traffic island or on a carriageway; near a mapped tower, mast, chimney"""
    from scipy.spatial import cKDTree
    if not _g:
        P=np.load(D+'pt_items.npy'); P=P[np.isin(P['cls'],(4,5,6,7,14,19))]; _g['t']=cKDTree(np.column_stack([P['x'],P['y']]).astype(float))
        for k in('ar','ln'): _g[k]=[np.load(D+k+f'_{v}.npy',mmap_mode='r') for v in(('items','rings','verts') if k=='ar' else ('items','verts'))]
    o=np.zeros(len(x),bool); rd=np.zeros(len(x),bool)
    if not len(x): return o,rd,o.copy()
    b=(x.min(),y.min(),x.max(),y.max()); I,Rg,V=_g['ar']; k=np.nonzero(np.isin(I['cls'],(1,5,6,7,10,49,52,56,57,58,48))&(I['x1']>b[0])&(I['x0']<b[2])&(I['y1']>b[1])&(I['y0']<b[3]))[0]
    if len(k):
        g=np.array([shapely.Polygon(V[Rg[a][0]:Rg[a][0]+Rg[a][1]],[V[Rg[c][0]:Rg[c][0]+Rg[c][1]] for c in range(a+1,a+n)]) for a,n in zip(I['ring0'][k].astype(int),I['nring'][k].astype(int))],object); bad=~shapely.is_valid(g); g[bad]=shapely.make_valid(g[bad]); a,_=shapely.STRtree(g).query(shapely.points(x,y),predicate='intersects'); o[a]=True
    I,V=_g['ln']; c=I['cls']; k=np.nonzero(((c<=6)|((c>=14)&(c<=16)))&((I['flags']&3)==0)&(I['x1']>b[0])&(I['x0']<b[2])&(I['y1']>b[1])&(I['y0']<b[3]))[0]
    if len(k):
        g=np.array([shapely.LineString(V[a:a+n,:2]) for a,n in zip(I['v0'][k].astype(int),I['nv'][k].astype(int))],object); q=shapely.points(x,y); a,j=shapely.STRtree(g).query(q,predicate='dwithin',distance=9.); w=shapely.distance(q[a],g[j])<I['width'][k][j]/2; rd[a[w]]=True
    d,_=_g['t'].query(np.column_stack([x,y])); return o,rd,d<20
TOWERN=re.compile('塔|碉|炮楼|炮樓|更楼|更樓|烟囱|煙囪|tower|chimney|pagoda',re.I)
def slim(x,y,ar,W,h,n60,free,name):
    """small footprints whose raster height comes from neighbours or trees: 2 = set low, 3 = capped at 3 x short side. free = no mapped/official height"""
    c=np.zeros(len(x),'u1'); k=np.nonzero(free&(ar<400)&(h>6))[0]
    if not len(k): return h,c
    op,rd,tw=ground_ctx(x[k],y[k]); nm=np.array([bool(TOWERN.search(name[i])) if name[i] else False for i in k]); ok=~tw&~nm; A_,W_,H_=ar[k],np.maximum(W[k],2.),h[k]; low=3.2+np.minimum(0.22*W_,2.8)
    sm=A_<150; lone=n60[k]<4; strict=ok&((sm&(op|rd)&((H_>1.4*W_)|(H_>9)))|(~sm&op&(H_>14)&(W_<16))); l=strict|(ok&sm&lone&(H_>3*W_)); cp=ok&sm&~l&(H_>3*W_)
    h=h.copy(); h[k[l]]=np.where(sm[l],low[l],np.minimum(7.,H_[l])); c[k[l]]=2; h[k[cp]]=np.maximum(3*W_[cp],np.minimum(H_[cp],4.)); c[k[cp]]=3; return h,c
_c={}
def rast(n,x,y):
    if n not in _c: _c[n]=rasterio.open(D+n+'.tif')
    d=_c[n]; T=d.transform; c=((x-T.c)/T.a).astype(int); r=((y-T.f)/T.e).astype(int); c=np.clip(c,0,d.width-1); r=np.clip(r,0,d.height-1); r0,c0=r.min(),c.min()
    a=d.read(1,window=((r0,r.max()+1),(c0,c.max()+1))); return a[r-r0,c-c0]
def wkb(c): return shapely.from_wkb(np.array(c.to_pylist(),object))
def block(p):
    by,bx=map(int,p[:-8].split('_')[-2:]); B=pq.read_table(p); F=pq.read_table(p.replace('blk/ov_','feat/f_')); g=wkb(B['geom']); n=len(g)
    x,y=F['x'].to_numpy().astype(float),F['y'].to_numpy().astype(float); f=lambda c:F[c].to_numpy(zero_copy_only=False); b=lambda c:np.array(B[c].to_pylist(),object); fl=lambda c:B[c].to_numpy(zero_copy_only=False).astype(float)
    cl,nm,en,oid=b('class'),b('name'),b('name_en'),b('oid'); osm=fl('osm')==1; ar=f('area'); lu=f('lu')
    pred=predict(F,B,shapely.contains_xy(HKB,x,y))
    gx=np.nan_to_num(f('gh_x')); cap=np.where(gx>95,185,np.where(gx>50,165,140)); cap=np.where(ar<120,np.minimum(cap,60),cap); cap=np.where(ar<45,14,cap); pred=np.where(pred>cap*0.8,cap*0.8+(1-np.exp(-(pred-cap*0.8)/(cap*0.2)))*cap*0.2,pred)   # soft ceiling for untagged buildings
    sq=np.sqrt(ar); pred=np.minimum(pred,np.where(ar<150,3.4,5.0)*sq+3)   # slenderness limit of untagged footprints
    t,s=tagh(B); h=np.where(np.isfinite(t),t,pred); hs=np.where(s==1,1,np.where(s==2,2,np.where(np.isfinite(f('gh_x')),3,4))); 
    kn=KN.get((by,bx),[])
    for (kx,ky,kh,kname) in kn:
        d=np.hypot(x-kx,y-ky); c=np.nonzero((d<70)&(ar>500))[0]
        if len(c): i=c[np.argmin(d[c])]; h[i]=kh; hs[i]=5
    bt=btags(); rec=[(m.group(1) if (m:=re.match(r'([wr]\d+)',v or '')) else None) for v in B['rec'].to_pylist()]; bt=[bt.get(v) for v in rec]; att=zatt(n); att['floors']=np.clip(np.nan_to_num(fl('num_floors')),0,255)
    for z in range(n):
        if bt[z] is not None: attr(bt[z],att,z)
    att['floors_src'][att['floors']>0]=1
    seed=np.array([int(o[-8:],16) if re.fullmatch('[0-9a-f]{8}',o[-8:]) else abs(hash(o))&0xffffffff for o in oid],dtype='i8')
    inhk0=shapely.contains_xy(HKB,x,y); inhk=np.zeros(n,bool); ls=fl('level'); ug=np.array([bool(z) for z in B['is_underground'].to_pylist()]); ug|=(ls<0)|np.isin(oid.astype(str),UGS); drop=ug.copy(); roofc=np.isin(cl,['roof','carport']); noh=~np.isfinite(t)
    h[roofc&noh]=np.where(ls[roofc&noh]>0,5.5*ls[roofc&noh]+3,5); h0=np.nan_to_num(fl('min_height')); mf=fl('min_floor'); k=(h0==0)&(mf>0)&(mf<40); h0[k]=mf[k]*3.5; h0[roofc]=np.maximum(h0,h-0.7)[roofc]
    drop|=np.isin(cl,['bridge','houseboat'])
    # overlaps: CLSM (machine) footprints yield to OSM ones; duplicates removed
    i,j=shapely.STRtree(g).query(g,predicate='intersects'); tch=np.bincount(i[i!=j],minlength=n)>0; sl=(hs==2)&(h/np.sqrt(ar)>9)&~tch; h[sl]=pred[sl]; hs[sl]=np.where(np.isfinite(f('gh_x')),3,4)[sl]   # floor counts that give a freestanding needle are tagging slips
    k=(i!=j)&~drop[i]&~drop[j]&~roofc[i]&~roofc[j]; i,j=i[k],j[k]; ia=shapely.area(shapely.intersection(g[i],g[j])); k=(ia>1)|(ia>0.02*ar[i]); i,j,ia=i[k],j[k],ia[k]
    k=~osm[i]&osm[j]; cov=np.bincount(i[k],ia[k],n)/ar; drop|=(~osm)&(cov>0.45)
    cut=np.unique(i[k&(cov[i]<=0.45)]) if len(i) else []
    for z in cut:
        q=j[(i==z)&k]; w=shapely.difference(g[z],shapely.union_all(g[q])); w=shapely.buffer(shapely.buffer(w,-0.8,join_style='mitre'),0.8,join_style='mitre'); w=shapely.simplify(shapely.get_parts(w),0.4); w=w[shapely.get_type_id(w)==3] if len(w) else w
        if len(w)==0 or shapely.area(w).max()<25: drop[z]=True
        else: g[z]=w[np.argmax(shapely.area(w))]
    # podium footprints: an untagged outline that contains tagged towers must not stand at tower height
    kc=(ia>0.85*ar[j])&(ar[i]>1.8*ar[j])&~np.isfinite(t[i])&np.isfinite(t[j])&(h[j]>32)
    if kc.any(): zz=np.unique(i[kc]); h[zz]=np.minimum(h[zz],22.); hs[zz]=6
    same=(osm[i]==osm[j])&(ia>0.85*ar[i]); info=np.isfinite(t)*4+np.array([bool(z) for z in nm])*2+np.array([z is not None for z in cl]); 
    lose=same&(ar[i]<=ar[j]*1.001)&((info[i]<info[j])|((info[i]==info[j])&(i>j)))&(ia>0.85*ar[j]); drop[i[lose]]=True
    z=same&~osm[i]&(ar[i]<ar[j]); drop[i[z]]=True
    h,sc=slim(x,y,ar,f('W'),h,f('n60'),~np.isfinite(t)&(hs!=5)&~roofc&~drop,nm); att['fix'][sc>0]=sc[sc>0]; hs[sc==2]=6
    # tower / podium split: GBA maps the tower separately inside a large footprint
    SP=[]; gp=f'{R}blk/gba_{by}_{bx}.parquet'; big=np.nonzero(~drop&~roofc&(ar>1200)&(h>40)&~np.array([bool(z) for z in B['has_parts'].to_pylist()]))[0]
    if len(big) and os.path.exists(gp):
        GT=pq.read_table(gp,columns=['height','area','geom']); gg=wkb(GT['geom']); gh=GT['height'].to_numpy().astype(float); a1,b1=shapely.STRtree(gg).query(g[big],predicate='intersects'); ga=shapely.area(gg); ia1=shapely.area(shapely.intersection(g[big[a1]],gg[b1])); k1=(ia1>0.8*ga[b1])&(ga[b1]>150); a1,b1=a1[k1],b1[k1]
        for u in np.unique(a1):
            z=big[u]; q=b1[a1==u]; mx=gh[q].max(); 
            if mx<32 or inhk0[z] or len(np.intersect1d(j[i==z],np.nonzero(np.isfinite(t)&(h>32))[0])): continue
            tw=q[gh[q]>0.62*mx]; lo_=q[gh[q]<=0.62*mx]; w=shapely.intersection(shapely.simplify(shapely.union_all(gg[tw]),0.8),g[z]); w=[v for v in shapely.get_parts(w) if v.geom_type=='Polygon' and v.area>150]
            if not w or sum(v.area for v in w)>0.55*ar[z] or sum(v.area for v in w)<0.06*ar[z]: continue
            pod=float(np.average(gh[lo_],weights=ga[lo_])) if len(lo_) and ga[lo_].sum()>0.25*ar[z] else 18.
            for v in w: SP.append((v,h[z],0.,int(z),None,np.nan,None,None,nm[z],oid[z],int(q_of(hs[z])),int(hs[z])))
            h[z]=float(np.clip(pod,8,30)); hs[z]=6
    # parts
    hp=np.array([bool(z) for z in B['has_parts'].to_pylist()]); EX=[]
    pp=[q for q in glob.glob(R+'blk/part_*.parquet') if abs(int(q[:-8].split('_')[-2])-by)<=1 and abs(int(q[:-8].split('_')[-1])-bx)<=1]
    EX+=SP
    if hp.any() and pp:
        PT=pa.concat_tables([pq.read_table(q) for q in pp]); pb=PT['building_id'].to_pylist(); ro={o:z for z,o in enumerate(oid) if hp[z]}; ii=np.array([z for z,o in enumerate(pb) if o in ro])
        if len(ii):
            PT=PT.take(pa.array(ii)); pg=wkb(PT['geom']); own=np.array([ro[pb[z]] for z in ii]); ph,ps=tagh(PT); pu=np.array([bool(z) for z in PT['is_underground'].to_pylist()]); pmin=np.nan_to_num(PT['min_height'].to_numpy(zero_copy_only=False).astype(float)); pmf=PT['min_floor'].to_numpy(zero_copy_only=False).astype(float)
            pmin=np.where((pmin==0)&(pmf>0),pmf*3.6,pmin); pc_=PT['roof_shape'].to_pylist(); prh=PT['roof_height'].to_numpy(zero_copy_only=False).astype(float); pfc=PT['facade_color'].to_pylist(); prc=PT['roof_color'].to_pylist(); pnm=PT['name'].to_pylist(); pat=zatt(len(PT)); pat['floors']=np.clip(np.nan_to_num(PT['num_floors'].to_numpy(zero_copy_only=False).astype(float)),0,255); pat['floors_src']=pat['floors']>0; pr_=[(m_.group(1) if (m_:=re.match(r'([wr]\d+)',v or '')) else None) for v in PT['rec'].to_pylist()]
            for a in range(len(PT)):
                if btags().get(pr_[a]): attr(btags()[pr_[a]],pat,a)
            poid=PT['oid'].to_pylist()
            for z in np.unique(own):
                q=np.nonzero((own==z)&~pu&~ug[own])[0]
                if not len(q): continue
                U=shapely.area(shapely.union_all(pg[q])); hh=np.where(np.isfinite(ph[q]),ph[q],h[z]); hh=np.maximum(hh,pmin[q]+0.5)
                low=pmin[q]<1; cv=shapely.area(shapely.union_all(pg[q][low]))/ar[z] if low.any() else 0
                if cv>0.6: drop[z]=True
                elif np.isfinite(t[z])==False or h[z]>=hh.max(): h[z]=max(4.,min(h[z],hh.min() if low.any() else (pmin[q].min() or 6)))
                for a,e in zip(q,hh): EX.append((pg[a],e,pmin[a],int(z),pc_[a],prh[a],pfc[a],prc[a],pnm[a],poid[a],1 if ps[a] else 2,1 if ps[a]==1 else 2,pat[a]))
    rtag=b('roof_shape'); rrh=fl('roof_height'); fc=b('facade_color'); rc=b('roof_color')
    core=(x>-70000)&(x<62000)&(y>-85000)&(y<45000)
    cls=classify(cl,nm,lu,ar,h,f('L'),f('W'),f('n60'),f('n200'),f('comp'),f('est'),f('rect')); q=np.array([9,1,1,2,3,1,2,2])[hs]
    hk=None
    HO=[]
    if shapely.box(X0+bx*2e4,Y0+by*2e4,X0+bx*2e4+2e4,Y0+by*2e4+2e4).intersects(HKB):
        inhk=shapely.contains_xy(HKB,x,y); H=pq.read_table(R+'hk.parquet'); hb=shapely.bounds(wkb(H['geom'])); hcx,hcy=(hb[:,0]+hb[:,2])/2,(hb[:,1]+hb[:,3])/2; k=np.nonzero(((hcx-X0)//2e4==bx)&((hcy-Y0)//2e4==by))[0]; H=H.take(pa.array(k)); hg=wkb(H['geom']); m=len(hg)
        if m:
            ha=H['area'].to_numpy(); a_,b_=shapely.STRtree(g).query(hg,predicate='intersects'); w=shapely.area(shapely.intersection(hg[a_],g[b_])); best=np.full(m,-1); o=np.argsort(w,kind='stable'); best[a_[o]]=b_[o]; bw=np.zeros(m); bw[a_[o]]=w[o]; best[bw<0.3*ha]=-1
            covd=np.bincount(b_,w,n)/ar; sel=inhk&(covd<0.1)&osm&(ar>30)&~drop&~roofc&(np.isfinite(t)|np.array([z is not None for z in cl])); drop|=inhk&~sel
            hh,hh0,gnd=[H[c].to_numpy(zero_copy_only=False).astype(float).copy() for c in('h','h0','gnd')]; hq=H['q'].to_numpy(zero_copy_only=False).copy(); ty=np.array(H['ty'].to_pylist()); hx,hy=hcx[k],hcy[k]
            z0=rast('dem_30',hx,hy); zz=np.array([rast('dem_30',np.clip(hx+dx,X0,None),hy+dy) for dx,dy in((40,0),(-40,0),(0,40),(0,-40))]); flat=np.ptp(zz,0)<5; lift=gnd-1.23-z0; k2=np.isfinite(lift)&flat&(lift>9)&(lift<45)&(hh>20)&(hh0==0); hh[k2]+=lift[k2]
            bb=best>=0; g_=lambda a,d:np.array([a[z] if z>=0 else d for z in best],object)
            ub=bb&(hq==2)&(ty=='Tower'); th=np.where(ub,t[np.maximum(best,0)],np.nan); u2=np.isfinite(th); hh[u2]=th[u2]; hq[u2]=1
            nmh=np.array([e or z for e,z in zip(H['zh'].to_pylist(),H['en'].to_pylist())],object); enh=np.array(H['en'].to_pylist(),object); mr=shapely.minimum_rotated_rectangle(hg); hl=shapely.length(mr)/2; hw=np.zeros(m); ma=shapely.area(mr); disc=np.sqrt(np.maximum(hl*hl/4-ma,0)); hL=hl/2+disc; hW=hl/2-disc
            f2=lambda c:np.where(bb,f(c)[np.maximum(best,0)],0); hlu=f2('lu').astype(int); hn=f2('n60'); ccl=np.where(np.isin(ty,['Open-sided Structure','Temporary Structure']),None,g_(cl,None)); lab=np.array([z or '' for z in nmh],object); 
            hc=classify(ccl,lab,np.where(hlu==14,14,hlu),ha,hh-hh0,hL,hW,hn,hn,hW,hn,hW); ten=np.isin(ty,['Open-sided Structure']); hc[ten]=0; hc[(ty=='Temporary Structure')]=6; hc[(ty=='Podium')&np.isin(hc,(0,1,2,3))]=5
            nameH=[bool(z) for z in nmh]; 
            for z in np.nonzero(nameH)[0]:
                if hc[z]==0 and hh[z]>30: hc[z]=1
            hseed=np.array([int(re.sub(r'\D','',c)[:9] or 0) for c in H['csuid'].to_pylist()],'i8'); hr,hrh=roofs(hc,hh-hh0,ha,hL,hW,ha/np.maximum(ma,1),hn,hseed,g_(rtag,None),np.full(m,np.nan),np.ones(m,bool)); hr[hh0>0]*=(hc[hh0>0]==11)
            HO=dict(g=hg,h=hh,h0=hh0,r=hr,rh=np.where(hr>0,hrh,0),c=hc,q=hq,s=hseed,fc=g_(fc,None),rc=g_(rc,None),nm=np.array([a or b2 for a,b2 in zip(nmh,g_(nm,None))],object),en=enh,oid=g_(oid,None),cs=np.array(H['csuid'].to_pylist(),object),hs=np.where(hq==0,0,np.where(u2,1,6)),at=np.where(bb,att[np.maximum(best,0)],zatt(1)))
        else: drop|=inhk&~osm
    r,rh=roofs(cls,h-h0,ar,f('L'),f('W'),f('rect'),f('n60'),seed,rtag,rrh,core)
    h=np.maximum(h,h0+0.5); h=np.maximum(h,2.2); k=~drop
    O=[dict(g=g[k],h=h[k],h0=h0[k],r=r[k],rh=rh[k],c=cls[k],q=q[k],s=seed[k],fc=fc[k],rc=rc[k],nm=nm[k],en=en[k],oid=oid[k],cs=np.full(k.sum(),None),hs=hs[k],at=att[k])]
    if HO: O.append(HO)
    if EX:
        E=[e for e in EX if not (inhk[e[3]])]
        if E:
            eg=np.array([e[0] for e in E],object); own=np.array([e[3] for e in E]); eh=np.array([e[1] for e in E]); e0=np.array([e[2] for e in E]); mr=shapely.minimum_rotated_rectangle(eg); ww=np.sqrt(np.maximum(shapely.area(mr),1)); er,erh=roofs(np.zeros(len(E)),np.maximum(eh-e0,1),np.full(len(E),1e6),ww,ww,ww*0,ww*0,seed[own],[e[4] for e in E],np.array([np.nan if e[5] is None else e[5] for e in E],float),np.zeros(len(E),bool))
            O.append(dict(g=eg,h=eh,h0=e0,r=er,rh=erh,c=cls[own],q=np.array([e[10] for e in E]),s=seed[own],fc=np.array([e[6] or fc[e[3]] for e in E],object),rc=np.array([e[7] or rc[e[3]] for e in E],object),nm=np.array([e[8] or nm[e[3]] for e in E],object),en=en[own],oid=np.array([oid[e[3]] for e in E],object),cs=np.full(len(E),None),hs=np.array([e[11] for e in E]),at=np.array([e[12] if len(e)>12 else att[e[3]] for e in E],ATT)))
    ap=f'{R}feat/add_{by}_{bx}.parquet'
    if os.path.exists(ap):
        Q=pq.read_table(ap); ag=wkb(Q['geom'])
        if len(ag):
            c=shapely.get_coordinates(shapely.centroid(ag)); aa=Q['area'].to_numpy(); ah=Q['h'].to_numpy().astype(float); lc=np.array([rast('landcover_10',c[:,0],c[:,1])])[0]; k=(aa>70)&(aa<20000)&(lc==6)&~shapely.contains_xy(HKB,c[:,0],c[:,1]); ag,aa,ah,c=ag[k],aa[k],ah[k],c[k]
            if len(ag):
                w=shapely.simplify(ag,1.2); ok=shapely.is_valid(w)&(shapely.get_type_id(w)==3)&~shapely.is_empty(w); ag[ok]=w[ok]; ah=np.clip(ah,3,60); mr=shapely.minimum_rotated_rectangle(ag); hl=shapely.length(mr)/2; wd=hl/2-np.sqrt(np.maximum(hl*hl/4-shapely.area(mr),0)); nn=shapely.STRtree(g).query(shapely.points(c),predicate='dwithin',distance=60.)[0]; ah,sc=slim(c[:,0],c[:,1],aa,wd,ah,np.bincount(nn,minlength=len(ag)),np.ones(len(ag),bool),[None]*len(ag)); aat=zatt(len(ag)); aat['fix']=sc
                sd=(np.abs(c[:,0]*7919+c[:,1]*104729)).astype('i8')&0xffffffff; ca=np.where(aa>700,6,np.where(aa<300,3,2)); z=np.zeros(len(ag)); no=np.full(len(ag),None)
                O.append(dict(g=ag,h=ah,h0=z,r=z,rh=z,c=ca,q=z+2,s=sd,fc=no,rc=no,nm=no,en=no,oid=no,cs=no,hs=z+7,at=aat))
    if len(O)>1 and sum(len(o['g']) for o in O[1:]):   # GBA-only footprints that overlap another building
        if O[-1]['hs'].size and O[-1]['hs'][0]==7:
            Ad=O[-1]; oth=np.concatenate([o['g'] for o in O[:-1]]); a1,b1=shapely.STRtree(oth).query(Ad['g'],predicate='intersects'); w=np.bincount(a1,shapely.area(shapely.intersection(Ad['g'][a1],oth[b1])),len(Ad['g'])); cov2=np.bincount(a1,shapely.area(shapely.intersection(Ad['g'][a1],oth[b1]))>0.5*shapely.area(oth[b1]),len(Ad['g']))>0; k=(w<0.08*shapely.area(Ad['g']))&~cov2; O[-1]={c:v[k] for c,v in Ad.items()}
    C=lambda c:np.concatenate([o[c] for o in O]); G=C('g'); N=len(G)
    if N==0: return 0
    H_,H0,RH,AT,LK=C('h').astype(float),C('h0').astype(float),C('rh'),C('at'),np.ones(N,bool); GA=shapely.area(G); a1,b1=shapely.STRtree(G).query(G,predicate='intersects'); m1=a1!=b1; a1,b1=a1[m1],b1[m1]; w=shapely.area(shapely.intersection(G[a1],G[b1]))
    ok=(w>0.5)&(H_[b1]>=H0[a1]-2.5)&(H0[b1]<H0[a1]-0.5); sup=np.bincount(a1[ok],w[ok],N); nxt=np.bincount(a1,(H_[b1]>H0[a1]+3)&(H0[b1]<H0[a1]-3),N)>0; fl_=(H0>1)&(H_-H0>=3)&(sup<0.15*GA)&~nxt; H0[fl_]=0; AT['fix'][fl_]=1   # floating volumes are extended to the ground
    hid=(w>0.985*GA[a1])&(H_[a1]<=H_[b1]-(C('r')[b1]>0)*3)&(H0[a1]>=H0[b1])&(GA[a1]<GA[b1]); LK[a1[hid]]=False; same=(w>0.97*GA[a1])&(w>0.97*GA[b1])&(H_[a1]==H_[b1])&(H0[a1]==H0[b1])&(a1>b1); LK[a1[same]]=False   # invisible or doubled volumes
    CS=C('cs'); LK|=np.array([v is not None for v in CS])&False
    for o in O: o['h']=o['h'].astype(float)
    o=0
    for d_ in O: m_=len(d_['g']); d_['h0']=H0[o:o+m_]; d_['at']=AT[o:o+m_]; kk=LK[o:o+m_]; o+=m_; [d_.__setitem__(c,v[kk]) for c,v in list(d_.items())]
    G=C('g'); N=len(G)
    bb=shapely.bounds(G); I=np.zeros(N,IT); I['x0'],I['y0'],I['x1'],I['y1']=bb.T; I['h'],I['h0'],I['roof'],I['roofh'],I['cls'],I['q'],I['seed']=C('h'),C('h0'),C('r'),C('rh'),C('c'),C('q'),C('s')&0xffffffff
    for a,(p1,p2,p3) in((C('fc'),('fr','fg','fb')),(C('rc'),('rr','rg','rb'))):
        for z in np.nonzero([v is not None for v in a])[0]: I[p1][z],I[p2][z],I[p3][z]=col(a[z])
    nr,rcnt,V=poly(G); I['nring']=nr; tx=np.clip(((bb[:,0]+bb[:,2])/2-X0)//2000,0,NTX-1); ty_=np.clip(((bb[:,1]+bb[:,3])/2-Y0)//2000,0,NTY-1)
    np.savez(f'{TMP}{by}_{bx}.npz',I=I,rc=rcnt,V=V,t=(ty_*NTX+tx).astype('i4')); pq.write_table(pa.table(dict(oid=pa.array(C('oid').tolist(),pa.string()),name=pa.array(C('nm').tolist(),pa.string()),name_en=pa.array(C('en').tolist(),pa.string()),csuid=pa.array(C('cs').tolist(),pa.string()),hs=pa.array(C('hs').astype('u1')),**{f:pa.array(C('at')[f]) for f in ATT.names})),f'{TMP}{by}_{bx}.parquet',compression='zstd')
    return f'{by}_{bx} in {n} out {N} drop {drop.sum()} hk {len(HO["g"]) if HO else 0} parts {len(EX)}'
def known():
    p=A+'/src/buildings/known_towers.json'; o={}
    if os.path.exists(p):
        from proj import ll2xy
        for t in json.load(open(p)):
            a,b=ll2xy(t['lon'],t['lat']); o.setdefault((int((b-Y0)//2e4),int((a-X0)//2e4)),[]).append((float(a),float(b),t['h'],t['name']))
    return o
def hkb():
    from proj import ll2xy
    T=pq.read_table('/tmp/prd/data/ov_division_area.parquet',columns=['subtype','class','country','geometry']) if not os.path.exists(R+'hkb.wkb') else None
    if T is not None:
        for s,c,co,g in zip(*[T[k].to_pylist() for k in('subtype','class','country','geometry')]):
            if s=='dependency' and c=='maritime' and co=='HK': G=shapely.transform(shapely.from_wkb(g),lambda p:np.column_stack(ll2xy(p[:,0],p[:,1]))); open(R+'hkb.wkb','wb').write(shapely.to_wkb(G))
    G=shapely.from_wkb(open(R+'hkb.wkb','rb').read()); shapely.prepare(G); return G
KN=known(); HKB=hkb(); UGS=np.array(list(json.load(open(R+'ug_stations.json'))) or ['-'])
HSN=['landsd official','osm height','osm levels','gba+model','model (no gba)','known-tower list','rule','gba footprint+height']
def merge():
    fs=sorted(glob.glob(TMP+'*.npz'),key=lambda p:tuple(map(int,os.path.basename(p)[:-4].split('_')))); t0=time.time()
    I=[];Rc=[];t=[];nv=[];src=[]
    for p in fs: z=np.load(p); I.append(z['I']);Rc.append(z['rc']);t.append(z['t']);nv.append(int(z['rc'].sum()))
    I=np.concatenate(I);Rc=np.concatenate(Rc);t=np.concatenate(t); N=len(I); od=np.argsort(t,kind='stable'); r0=np.r_[0,np.cumsum(I['nring'].astype('i8'))]; v0=np.r_[0,np.cumsum(Rc.astype('i8'))]
    def gather(st,cnt):  # indices of concatenated ranges
        s=np.repeat(st-np.r_[0,np.cumsum(cnt)[:-1]],cnt); return s+np.arange(cnt.sum())
    ri=gather(r0[od],I['nring'][od].astype('i8')); rcn=Rc[ri].astype('i8'); VS=np.lib.format.open_memmap(TMP+'V.npy','w+','f4',(int(v0[-1]),2)); a=0
    for p,m in zip(fs,nv): VS[a:a+m]=np.load(p)['V']; a+=m
    O=np.lib.format.open_memmap(D+'bld_verts.npy.tmp','w+','f4',VS.shape); a=0
    for s in range(0,len(ri),2000000): vi=gather(v0[ri[s:s+2000000]],rcn[s:s+2000000]); O[a:a+len(vi)]=VS[vi]; a+=len(vi)
    O.flush(); rings=np.column_stack([np.r_[0,np.cumsum(rcn)[:-1]],rcn]).astype('u4'); I=I[od]; I['ring0']=np.r_[0,np.cumsum(I['nring'].astype('i8'))[:-1]]
    c=np.bincount(t,minlength=NTX*NTY); TL=np.stack([np.r_[0,np.cumsum(c)[:-1]],c],1).astype('i8').reshape(NTY,NTX,2)
    T=pa.concat_tables([pq.read_table(p[:-4]+'.parquet') for p in fs]).take(pa.array(od)); T=T.append_column('i',pa.array(np.arange(N,dtype='u4'))); at=np.zeros(N,ATT); [at.__setitem__(f,T[f].to_numpy()) for f in ATT.names]; T=T.drop_columns(list(ATT.names)); T=T.set_column(T.schema.get_field_index('hs'),'h_source',pa.DictionaryArray.from_arrays(pa.array(T['hs'].to_numpy().astype('i8')),pa.array(HSN)))
    for n,v in(('items',I),('rings',rings),('tiles',TL),('attr',at)):
        with open(D+f'bld_{n}.npy.tmp','wb') as fo: np.save(fo,v)
    pq.write_table(T,D+'bld_ids.parquet.tmp',compression='zstd')
    for n in('bld_verts.npy','bld_rings.npy','bld_items.npy','bld_tiles.npy','bld_ids.parquet','bld_attr.npy'): os.replace(D+n+'.tmp',D+n)
    os.remove(TMP+'V.npy'); print('merged',N,'rings',len(rings),'verts',len(O),round(time.time()-t0))
if __name__=='__main__':
    os.makedirs(TMP,exist_ok=True); a=sys.argv[1:]
    resume='resume' in a; a=[k for k in a if k!='resume']
    if 'merge' not in a:
        t0=time.time(); fs=[p for p in glob.glob(R+'blk/ov_*.parquet') if not a or any(p.endswith(f'ov_{k}.parquet') for k in a)]; fs.sort(key=lambda p:-os.path.getsize(p)); fs=[p for p in fs if not(resume and os.path.exists(q:=TMP+os.path.basename(p)[3:-8]+'.parquet') and os.path.getmtime(q)>os.path.getmtime(__file__))]
        with ProcessPoolExecutor(int(os.environ.get('NP','1'))) as ex:
            for r in ex.map(block,fs): print(r,round(time.time()-t0),flush=True)
    if not a or 'merge' in a: merge()
    if not a or 'merge' in a:
        import set_lm; set_lm.run()
