"""areas/lines/points.parquet -> ar_*.npy, ln_*.npy, pt_items.npy (contract + docs/ground.md)."""
import sys,json,os,re,time,shapely,shapely.geometry,numpy as np,pyarrow as pa,pyarrow.parquet as pq,rasterio
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import dijkstra,connected_components; from scipy.sparse.linalg import spsolve
A='/home/user/prd-atlas'; sys.path[:0]=[A+'/src/common',A+'/src/ground']; R=os.environ.get('GROUND_RAW',A+'/data/raw/ground/'); D=os.environ.get('GROUND_OUT',A+'/data/derived/'); from classes import *; from proj import EXTENT,ll2xy
X0,Y0,X1,Y1=eval(os.environ.get('GROUND_EXTENT','EXTENT'));   # GROUND_* : part of the region, set by edge.py
NTX,NTY=143,120; t0=time.time(); say=lambda *a:print(*a,round(time.time()-t0),flush=True)
def save(n,v):
    with open(D+n+'.tmp','wb') as f: np.save(f,v)
    os.replace(D+n+'.tmp',D+n)
def tileindex(I,pre):
    a=np.clip(((I['x0']-X0)//2000).astype(int),0,NTX-1);b=np.clip(((I['x1']-X0)//2000).astype(int),0,NTX-1);c=np.clip(((I['y0']-Y0)//2000).astype(int),0,NTY-1);d=np.clip(((I['y1']-Y0)//2000).astype(int),0,NTY-1)
    T=[];K=[]; w,h=b-a+1,d-c+1
    for i in range(int(w.max())):
        for j in range(int(h.max())):
            k=np.nonzero((w>i)&(h>j))[0]
            if len(k): T.append((c[k]+j)*NTX+a[k]+i);K.append(k)
    T=np.concatenate(T);K=np.concatenate(K); o=np.lexsort((K,T)); cn=np.bincount(T,minlength=NTX*NTY); save(pre+'_tileidx.npy',K[o].astype('u4')); save(pre+'_tiles.npy',np.stack([np.r_[0,np.cumsum(cn)[:-1]],cn],1).astype('i8').reshape(NTY,NTX,2))
AIT=np.dtype([('x0','f4'),('y0','f4'),('x1','f4'),('y1','f4'),('ring0','u4'),('nring','u2'),('cls','u1'),('pr','u1'),('area','f4'),('h','f4'),('layer','i1'),('seed','u4'),('q','u1')])
def num(s,d=np.nan):
    m=re.match(r'\s*([0-9]+(?:\.[0-9]+)?)',str(s)) if s is not None else None; return float(m.group(1)) if m else d
def layer(t):
    try: return max(-9,min(9,int(float(t.get('layer',0)))))
    except ValueError: return 0
def newsea():
    p=A+'/src/terrain/sea_corrections.geojson'
    if not os.path.exists(p): return None
    return shapely.union_all([shapely.transform(shapely.geometry.shape(f['geometry']),lambda q:np.column_stack(ll2xy(q[:,0],q[:,1]))) for f in json.load(open(p))['features']]).buffer(.5,join_style='mitre')
def seacut(G,C,S,H,L,N):
    """land areas are cut where the terrain layer turned unbuilt reclamation back into sea (src/terrain/sea_corrections.geojson); water, tidal flats, piers, dams, breakwaters and bridge decks stay"""
    sea=newsea()
    if sea is None: return G,C,S,H,L,N
    k=np.nonzero(shapely.intersects(G,sea)&~np.isin(C,(11,22,23,24,25,26,27,42,43,44)))[0]
    if not len(k): return G,C,S,H,L,N
    a0=shapely.area(G[k]); R_=shapely.difference(G[k],sea); P,j=shapely.get_parts(R_,return_index=True); m=(shapely.get_type_id(P)==3)&(shapely.area(P)>np.maximum(100,.02*a0[j])); P,j=P[m],k[j[m]]; o=np.ones(len(G),bool); o[k]=False; ix=np.r_[np.nonzero(o)[0],j]
    say('areas cut by new sea',len(k),'left',len(j),'ha removed',round((a0.sum()-shapely.area(P).sum())/1e4,1)); return np.concatenate([G[o],P]),C[ix],S[ix],H[ix],L[ix],[N[i] for i in ix]
def listed_platforms(): return {d['id']*2+(d['kind']=='r') for d in json.load(open(A+'/data/stations/underground_platforms.json'))}
def areas():
    UP=listed_platforms(); B_=[]
    G=[];C=[];S=[];H=[];L=[];N=[]; f=pq.ParquetFile(R+'areas.parquet'); clip=shapely.box(X0,Y0,X1,Y1)
    for b in f.iter_batches(batch_size=60000):
        tg=[json.loads(t) for t in b['tags'].to_pylist()]; k=b['k'].to_pylist(); c=np.array([area_class(a,t) for a,t in zip(k,tg)],'u1'); ix=np.nonzero(c)[0]
        g=shapely.from_wkb(np.array(b['geom'].take(pa.array(ix)).to_pylist(),object)); g=shapely.simplify(g,0.4); v=~shapely.is_valid(g); g[v]=shapely.make_valid(g[v],method='structure',keep_collapsed=False) if v.any() else g[v]
        bd=shapely.bounds(g); o=(bd[:,0]<X0)|(bd[:,1]<Y0)|(bd[:,2]>X1)|(bd[:,3]>Y1); g[o]=shapely.intersection(g[o],clip) if o.any() else g[o]
        P,j=shapely.get_parts(g,return_index=True); m=(shapely.get_type_id(P)==3)&(shapely.area(P)>3); P,j=P[m],ix[j[m]]; G.append(P);C.append(c[j]); ids=b['id'].to_numpy(); S.append(ids[j]); B_+=[int(ids[z]) for z in ix if c[z]==51 and platform_below(int(ids[z]),tg[z],UP)]
        hh=np.array([num(t.get('height') or t.get('building:height')) if ci in(47,11) else np.nan for t,ci in zip(tg,c)]); H.append(hh[j]);L.append(np.array([layer(t) for t in tg])[j]);N+= [(tg[z].get('name'),tg[z].get('name:en')) for z in j]
    G=np.concatenate(G);C=np.concatenate(C);S=np.concatenate(S);H=np.concatenate(H);L=np.concatenate(L); G,C,S,H,L,N=seacut(G,C,S,H,L,N); a=shapely.area(G); pr=np.array([AR[c][2] if c in AR else 0 for c in range(256)])[C]
    m=(C==47)&~np.isfinite(H); H[m]=np.clip(0.55*np.sqrt(a[m]),5,18); o=np.lexsort((-a,pr)); G,C,S,H,L,a,pr=[z[o] for z in(G,C,S,H,L,a,pr)]
    G=shapely.orient_polygons(G,exterior_cw=False); _,co,(o1,o2)=shapely.to_ragged_array(G); rc=np.diff(o1)-1; keep=np.ones(len(co),bool); keep[o1[1:]-1]=False
    I=np.zeros(len(G),AIT); b=shapely.bounds(G); I['x0'],I['y0'],I['x1'],I['y1']=b.T; I['ring0']=o2[:-1]; I['nring']=np.minimum(np.diff(o2),65535); I['cls']=C; I['pr']=pr; I['area']=a; I['h']=np.nan_to_num(H); I['layer']=L; I['seed']=(S*2654435761)&0xffffffff; I['q']=1
    for k,c in AR_FIX.items(): m=S==k; I['cls'][m]=c; I['pr'][m]=AR[c][2]
    I['cls'][(I['cls']==51)&np.isin(S,B_)]=0   # platforms of underground stations
    save('ar_verts.npy',co[keep].astype('f4')); save('ar_rings.npy',np.column_stack([np.r_[0,np.cumsum(rc)[:-1]],rc]).astype('u4')); save('ar_items.npy',I); tileindex(I,'ar')
    k=[z for z,i in enumerate(o) if N[i][0]]; pq.write_table(pa.table(dict(i=pa.array(k,pa.uint32()),osm_area_id=pa.array(S[k]),name=[N[o[z]][0] for z in k],name_en=[N[o[z]][1] for z in k])),D+'ar_names.parquet',compression='zstd')
    say('areas',len(I)); u,n=np.unique(C,return_counts=True); print({AR[x][0]:int(y) for x,y in zip(u,n)})
LIT=np.dtype([('x0','f4'),('y0','f4'),('x1','f4'),('y1','f4'),('cls','u1'),('width','f4'),('layer','i1'),('flags','u1'),('lanes','u1'),('v0','u4'),('nv','u4'),('h','f4'),('seed','u4')])
class Dem:
    def __init__(s): d=rasterio.open(D+'dem_30.tif'); s.a=d.read(1); s.T=d.transform
    def __call__(s,x,y):
        c=(x-s.T.c)/s.T.a-.5; r=(y-s.T.f)/s.T.e-.5; c=np.clip(c,0,s.a.shape[1]-1.001); r=np.clip(r,0,s.a.shape[0]-1.001); i,j=r.astype(int),c.astype(int); u,v=r-i,c-j; a=s.a
        return np.nan_to_num((a[i,j]*(1-v)+a[i,j+1]*v)*(1-u)+(a[i+1,j]*(1-v)+a[i+1,j+1]*v)*u)
def width(c,t,ow):
    w=num(t.get('width')); ln=num(t.get('lanes'),0)
    if np.isfinite(w) and 0.5<w<90 and c not in(30,): return w,ln
    d=LN[c]; w=d[2] if ow else d[3]
    if c<=7 or 14<=c<=18:
        if 1<=ln<=14: 
            w=ln*(3.6 if c in(1,2,14,15) else 3.4)+(3.6 if c==1 else 2.0 if c in(2,14,15) else 0.8)
            if c in(6,7): w=min(w,ln*3.2+.4)
    return w,ln
def rivers(G,P,wat,gr,big):
    """deck level at the middle of every water crossing of 90-2500 m. returns node mask, target z"""
    from scipy.spatial import cKDTree; CL=json.load(open(A+'/src/ground/clearance.json')); W=shapely.LineString(np.column_stack(ll2xy(*np.array(CL['west_river']).T))); pub=[(*map(float,ll2xy(c['lon'],c['lat'])),c['r'],c['clear'],c['name']) for c in CL['bridges']]
    m=len(P); rv=np.zeros(m,bool); tz=np.zeros(m); t=cKDTree(P); M=shapely.get_parts(shapely.line_merge(shapely.multilinestrings(list(G)))); used={}; top=np.full(m,1e9)
    for l in M:
        co=shapely.get_coordinates(l); d=np.r_[0,np.cumsum(np.hypot(*np.diff(co,axis=0).T))]
        if d[-1]<90: continue
        _,n=t.query(co); w=wat[n]
        if not w.any(): continue
        k=np.nonzero(w)[0]; sp=np.nonzero(d[k[1:]]-d[k[:-1]]>60)[0]; a=np.r_[k[0],k[sp+1]]; b=np.r_[k[sp],k[-1]]
        for i,j in zip(a,b):
            L=d[j]-d[i]; c=(d[i]+d[j])/2; q=co[np.argmin(abs(d-c))]
            if L<90: continue
            h=[z for z in pub if np.hypot(q[0]-z[0],q[1]-z[1])<z[2]]
            if h and L>150: cl=h[0][3]; used[h[0][4]]=cl
            elif L>2500: continue
            elif L>450 and shapely.distance(W,shapely.Point(q))<1500: cl=22.
            else: cl=float(np.interp(L,[90,150,300,600,1000,1500],[2.5,4.5,8,12,16,18]))
            e=abs(d-c)<max(min(.2*L,150),25); nn=n[e]; nn=nn[~big[nn]]; rv[nn]=True; zt=np.median(gr[n[i:j+1]])+2.3+cl+(3.2 if L>450 else 2.2); tz[nn]=np.maximum(tz[nn],zt)
            if L>450 and h: top[n[i:j+1]]=zt   # layer tags do not lift a documented river bridge
    print('   published clearances used',used); return rv,tz,top
def lines():
    BIG=json.load(open(A+'/src/ground/bridges_src.json')) if os.path.exists(A+'/src/ground/bridges_src.json') else []
    X=[];M=[]; f=pq.ParquetFile(R+'lines.parquet'); NM=[]
    for b in f.iter_batches(batch_size=100000):
        ids=b['id'].to_numpy(); ge=shapely.from_wkb(np.array(b['geom'].to_pylist(),object))
        for i,(k,t) in enumerate(zip(b['k'].to_pylist(),b['tags'].to_pylist())):
            t=json.loads(t); c=line_class(k,t)
            if not c: continue
            ow=t.get('oneway') in('yes','-1','true','1') or c in(1,14) or t.get('junction')=='roundabout'; w,ln=width(c,t,ow); br=t.get('bridge') not in(None,'no') ; tu=t.get('tunnel') not in(None,'no','building_passage','avalanche_protector') or (t.get('covered')=='yes' and c==25) or t.get('location')=='underground'
            if t.get('indoor')=='yes' or (c in(10,12) and t.get('level') and not br and tu): tu=True
            X.append(ge[i]); M.append((int(ids[i]),c,w,layer(t),(1 if br else 0)|(2 if tu else 0)|(4 if ow else 0)|(16 if t.get('bridge')=='viaduct' else 0),int(min(max(ln,0),20)),num(t.get('height'),0.),bool(not br and (layer(t)>0 or num(t.get('level'),0)>0))))
            NM.append((t.get('name'),t.get('name:en'),t.get('ref'),t.get('bridge:name')))
    X=np.array(X,object); M=np.array(M,dtype=[('id','i8'),('c','u1'),('w','f4'),('l','i1'),('f','u1'),('n','u1'),('h','f4'),('up','?')]); say('lines read',len(X))
    clip=(X0-500,Y0-500,X1+500,Y1+500); bd=shapely.bounds(X); k=(bd[:,2]>clip[0])&(bd[:,0]<clip[2])&(bd[:,3]>clip[1])&(bd[:,1]<clip[3]); X,M=X[k],M[k]; NM=[NM[i] for i in np.nonzero(k)[0]]; sea=newsea()
    if sea is not None:                                                    # roads and tracks on the ground end where reclaimed land was turned back into sea
        k=np.nonzero(shapely.intersects(X,sea)&((M['c']<=28)|(M['c']>=39))&((M['f']&3)==0))[0]
        if len(k): P,j=shapely.get_parts(shapely.difference(X[k],sea),return_index=True); q=shapely.length(P)>5; P,j=P[q],k[j[q]]; o=np.ones(len(X),bool); o[k]=False; ix=np.r_[np.nonzero(o)[0],j]; say('lines cut by new sea',len(k),'parts left',len(j),'ids',M['id'][k].tolist()); X=np.concatenate([X[o],P]); M=M[ix]; NM=[NM[i] for i in ix]
    br=(M['f']&1)>0; import deckfix; deckfix.straighten(X,M['id'],ll2xy); OV=deckfix.overrides(); GROUND=[]
    # stairs that touch a footbridge get an absolute height too (flag 32): steep edges in the foot graph, so the deck is not pulled down to the ground there
    ends=lambda ix:np.round(np.concatenate([shapely.get_coordinates(shapely.get_point(X[ix],0)),shapely.get_coordinates(shapely.get_point(X[ix],-1))])*4).astype('i8'); hk=lambda q:(q[:,0]+10**7)*(2*10**8)+q[:,1]+10**7
    foot=np.isin(M['c'],(8,10,11,12,13)); fb=np.nonzero(br&foot)[0]; rdw=np.nonzero(((M['c']<=7)|((M['c']>=14)&(M['c']<=17))|((M['c']>=22)&(M['c']<=25)))&((M['f']&2)==0))[0]; a_,b_=shapely.STRtree(X[rdw]).query(X[fb],predicate='crosses'); over=np.zeros(len(X),bool); kq=(M['l'][rdw[b_]]<=np.maximum(M['l'][fb[a_]],1))&((M['f'][rdw[b_]]&1)==0); a_,b_=a_[kq],b_[kq]; over[fb[a_]]=True; cp=shapely.centroid(shapely.intersection(X[fb[a_]],X[rdw[b_]])); s_=shapely.line_locate_point(X[fb[a_]],cp); dm=np.minimum(s_,shapely.length(X[fb[a_]])-s_); need=np.ones(len(X)); np.maximum.at(need,fb[a_],np.clip(5.9/(.12*np.maximum(dm,1)),1.5,9)); cpt=shapely.get_coordinates(cp)
    rb=np.nonzero(br&((M['c']<=7)|((M['c']>=14)&(M['c']<=17))))[0]; a2,b2=shapely.STRtree(X[rdw]).query(X[rb],predicate='crosses'); kq=((M['f'][rdw[b2]]&1)==0); a2,b2=a2[kq],b2[kq]; c2=shapely.centroid(shapely.intersection(X[rb[a2]],X[rdw[b2]])); s2=shapely.line_locate_point(X[rb[a2]],c2); d2=np.minimum(s2,shapely.length(X[rb[a2]])-s2); steep1=np.ones(len(X)); np.maximum.at(steep1,rb[a2],np.where(shapely.length(X[rb[a2]])<300,np.clip(6.5/(.045*np.maximum(d2,1)),1,1.6),1))   # road spans over roads: up to 7 % on short overpasses
    for o in OV.get('steep_ramps',[]): steep1[np.isin(M['id'],o['ways'])]=o['factor']
    kk_=lambda ix:np.unique(hk(np.round(shapely.get_coordinates(X[ix])*4).astype('i8'))); st=np.nonzero(~br&(M['c']==12)&((M['f']&2)==0))[0]; stair=np.zeros(len(X),bool); stair[st[np.isin(hk(ends(st)),kk_(fb)).reshape(2,-1).any(0)]]=True
    # approach ramps: short footways that start at the end of a footbridge over a road or railway
    ro=np.nonzero(~br&np.isin(M['c'],(10,13))&((M['f']&2)==0)&~M['up'])[0]; ro=ro[shapely.length(X[ro])<120]; ro=ro[~shapely.is_closed(X[ro])]; ov=np.nonzero(over)[0]; ramp=ro[np.isin(hk(ends(ro)),np.unique(hk(ends(ov)))).reshape(2,-1).any(0)]
    a_,b_=shapely.STRtree(X[rdw]).query(X[ramp],predicate='crosses'); ramp=ramp[~np.isin(np.arange(len(ramp)),a_)]; st=st[np.isin(hk(ends(st)),kk_(ramp)).reshape(2,-1).any(0)] if len(ramp) else st[:0]; steep=np.ones(len(X)); steep[ov]=need[ov]; steep[ramp]=1.3; stair[st]=True; steep[stair]=5; stair[ramp]=True; M['f'][stair]|=32; say('footbridges over roads',int(over.sum()),'stairs and ramps',int(stair.sum())); br|=stair
    X[br]=shapely.segmentize(X[br],20.); dem=Dem(); n=len(X); LC=rasterio.open(D+'landcover_10.tif').read(1)
    # effective level: 1 + the number of mapped bridges that are really crossed below (the layer tag alone is often 3-5 without anything underneath)
    kb_=np.nonzero(br)[0]; a_,b_=shapely.STRtree(X[kb_]).query(X[kb_],predicate='crosses'); lo_=M['l'][kb_]; eff=np.ones(len(kb_)); q=lo_[b_]<lo_[a_]; a_,b_=a_[q],b_[q]
    for _ in range(6): e2=np.ones(len(kb_)); np.maximum.at(e2,a_,eff[b_]+1); eff=e2
    EFF=np.ones(len(X)); EFF[kb_]=np.minimum(eff,np.maximum(lo_,1)); say('bridge levels: tag',np.bincount(np.clip(lo_,0,6)).tolist(),'used',np.bincount(np.clip(EFF[kb_],0,6).astype(int)).tolist())
    Z={i:None for i in np.nonzero(br)[0]}; fam=np.zeros(256,int); fam[[1,2,3,4,5,6,7,8,14,15,16,17,18,9]]=1; fam[[10,11,12,13]]=2; fam[[22,23,24,25,28,26,27]]=3; fam[[20,21]]=4
    Bz=[]
    for F,g,clr in((1,.045,(6.5,7.0)),(2,.12,(5.8,5.5)),(3,.022,(8.0,7.5)),(4,.015,(6.,6.))):
        ix=np.nonzero(br&(fam[M['c']]==F))[0]
        if not len(ix): continue
        co,own=shapely.get_coordinates(X[ix],return_index=True); key=np.round(co*4).astype('i8'); kk=(key[:,0]+10**7)*(2*10**8)+key[:,1]+10**7; u,fi,inv=np.unique(kk,return_index=True,return_inverse=True); m=len(u); P=co[fi]; same=own[1:]==own[:-1]; a,b=inv[:-1][same],inv[1:][same]; L=np.maximum(np.hypot(*(co[1:]-co[:-1])[same].T),.05); L=L*(steep[ix[own[:-1][same]]] if F==2 else steep1[ix[own[:-1][same]]] if F==1 else 1)   # local grade limit: stairs 0.6, spans over roads 0.36
        # abutments: bridge nodes shared with non-bridge ways of the same family, or dead ends
        nb=np.nonzero(~br&((M['f']&2)==0)&(fam[M['c']]==F)&~((F==2)&M['up']))[0]; q=shapely.get_coordinates(X[nb]); q=np.round(q*4).astype('i8'); ab=np.isin(u,(q[:,0]+10**7)*(2*10**8)+q[:,1]+10**7)
        deg=np.bincount(np.r_[a,b],minlength=m); only=np.ones(m,bool); only[inv[~stair[ix[own]]]]=False; ab|=only&(deg==1)   # lower end of a stair stands on the ground
        
        lay=np.ones(m); np.maximum.at(lay,inv,EFF[ix[own]]); gz=dem(P[:,0],P[:,1]); wat=(gz<0.3)|(LC[np.clip(((Y1-P[:,1])/10).astype(int),0,LC.shape[0]-1),np.clip(((P[:,0]-X0)/10).astype(int),0,LC.shape[1]-1)]==1); gr=np.maximum(gz,1.0); zab=np.maximum(gz,1.2)+.3; free=(deg==1)&~ab
        W=coo_matrix((L,(a,b)),(m,m)).tocsr(); W=W.maximum(W.T); nc,lab=connected_components(W,False); has=np.zeros(nc,bool); has[lab[ab]]=True; ab|=(~has[lab])&(deg==1); lone=~np.isin(np.arange(nc),lab[ab]); 
        def cone(seed,z,gg):  # lower envelope min(z_j+g*d)
            if not seed.any(): return np.full(m,1e9)
            s0=z[seed].min(); e=np.nonzero(seed)[0]; W2=coo_matrix((np.r_[W.tocoo().data,(z[e]-s0)/gg+1e-3],(np.r_[W.tocoo().row,np.full(len(e),m)],np.r_[W.tocoo().col,e])),(m+1,m+1)).tocsr(); d=dijkstra(W2,True,m); return s0+d[:m]*gg
        G=np.full(m,g); T=gr+clr[0]+clr[1]*(lay-1); T[wat]=np.maximum(T[wat],clr[0]+3.5); big=np.zeros(m,bool); mg=g
        if F in(1,3):
            for B in BIG:
                if F==3 and not B.get('rail'): continue
                if F==1 and B.get('base_z') and B.get('name_match'):
                    nk=np.array([bool(re.search(B['name_match'],' '.join(v for v in NM[i] if v))) for i in ix]); bk=np.zeros(m,bool); bk[inv[nk[own]]]=True; bk&=(gz<4); T[bk]=np.maximum(T[bk],B['base_z']); say('   base',B['name'],int(bk.sum()))
                dz=B.get('rail_deck_drop',0) if F==3 else 0
                for sp in B['spans']:
                    p=np.array([ll2xy(*c) for c in sp['axis']]).reshape(-1,2); ln=shapely.LineString(p); d=shapely.distance(ln,shapely.points(P)); k=d<sp.get('r',45)+20; T[k]=sp['deck']-dz; big|=k
            for o in OV['level_caps']: c_=ll2xy(o['lon'],o['lat']); k=np.hypot(P[:,0]-c_[0],P[:,1]-c_[1])<o['r']; T[k]=np.minimum(T[k],o['z_max'])
            # near a documented span the grade limit is gentle: include by lowering g inside those components
            if big.any():
                cb=np.unique(lab[big]); inb=np.isin(lab,cb)
        for o in OV['shared_deck']:   # deck level given: flat, or per axis point
            if F in(2,4) or (F==3 and not o['rail']): continue
            p=np.column_stack(ll2xy(*np.array(o['axis'],float).T)); l_=shapely.LineString(p); pp=shapely.points(P); k=shapely.distance(l_,pp)<o['r']+20; dz_=np.atleast_1d(o['deck_z']).astype(float); T[k]=dz_[0] if len(dz_)==1 else np.interp(shapely.line_locate_point(l_,pp[k]),np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))],dz_); big|=k; say('   shared deck',o['bridge'],int(k.sum()))
        # river crossings: navigation clearance (published, else from the width of the water) + flood level + girder
        rv=np.zeros(m,bool)
        if F in(1,3): rv,tz,top=rivers(X[ix],P,wat,gr,big); T=np.where(big,T,np.minimum(T,top)); cr=cone(ab,zab,.06 if F==1 else g); T[rv]=np.maximum(T[rv],np.minimum(tz[rv],cr[rv])); say('   river spans: nodes',int(rv.sum()),'max z',float(tz.max().round(1)))
        # straight interpolation between abutments (weighted Laplace), then clearance hump
        Lp=coo_matrix((np.r_[1/L,1/L],(np.r_[a,b],np.r_[b,a])),(m,m)).tocsr(); dg=np.asarray(Lp.sum(1)).ravel(); fx=ab|lone[lab]; from scipy.sparse import diags; fr=np.nonzero(~fx)[0]; zi=np.where(ab,zab,gr+clr[0]); K=(diags(dg)-Lp).tocsr()
        if len(fr): zi[fr]=spsolve(K[fr][:,fr].tocsc(),-(K[fr][:,np.nonzero(fx)[0]]@zi[fx])) if len(fr)<400000 else zi[fr]
        cap=cone(ab,zab,g); cap=np.where(rv,np.maximum(cap,T),cap)
        if (rv|big).any(): cap=np.maximum(cap,np.minimum(-cone(rv|big,-T,g*.8),cone(ab,zab,.06 if F==1 else g)))   # approach ramps
        T=np.where(big,T,np.maximum(T,zi)); T=np.where(ab,zab,np.minimum(T,np.maximum(cap,zi)))
        if (big|rv).any(): zc=-cone(big|rv,-T,.03 if F==1 else g*.8); T=np.where(ab,T,np.maximum(T,np.where(zc>-1e8,np.minimum(zc,np.maximum(cap,zi)),T)))
        if F==2:
            from scipy.spatial import cKDTree; dd_,_=cKDTree(cpt).query(P); hot=(dd_<9)&~ab; hot&=np.isin(np.arange(m),inv[over[ix[own]]]); T=np.where(hot,np.maximum(T,gr+5.6),T)
        z=-cone(np.ones(m,bool),-T,g); z=np.where(ab,zab,np.minimum(z,np.maximum(cap,zi)))
        nbr=(Lp>0).astype(float); dd=np.maximum(np.asarray(nbr.sum(1)).ravel(),1)
        for _ in range(12): z=np.where(ab,z,.5*z+.5*(nbr@z)/dd)
        if F==2: z=np.where(hot,np.maximum(z,gr+5.2),z)
        if F in(1,3): GROUND.append(u[ab])
        zz=z[inv]; s=np.r_[0,np.cumsum(np.bincount(own,minlength=len(ix)))]
        for j,i in enumerate(ix): Z[i]=zz[s[j]:s[j+1]]
        say('bridge family',F,'ways',len(ix),'nodes',m,'abut',int(ab.sum()),'z q50/95/max',np.percentile(z,[50,95,100]).round(1),'above ground',np.percentile(z-gr,[5,50,95]).round(1))
    # parallel carriageways of the same bridge at one height
    k=np.nonzero(br&np.isin(fam[M['c']],(1,3))&~stair)[0]; nm=[(NM[i][3] or NM[i][0]) for i in k]; gd={}; grp=np.full(n,-1); 
    for i,s_ in zip(k,nm):
        if s_: grp[i]=gd.setdefault(s_,len(gd))
    fx_=np.concatenate(GROUND); gn=list(gd); b0,b1=deckfix.equalize(X,Z,k,grp,M['l'],fx_,say); print('   before >1 m on',len(b0),'bridges',sorted(((round(v,1),gn[a]) for a,v in b0.items()),reverse=True)[:40]); print('   after',len(b1),sorted(((round(v,1),gn[a]) for a,v in b1.items()),reverse=True)[:40])
    json.dump(dict(before={gn[a]:round(v,2) for a,v in b0.items()},after={gn[a]:round(v,2) for a,v in b1.items()}),open(R+'parallel_decks.json','w'),ensure_ascii=False,indent=0)
    for o in OV['shared_deck']:
        if not o['rail']: continue   # road only: the level above is the same for both carriageways
        ax=shapely.LineString(np.column_stack(ll2xy(*np.array(o['axis'],float).T))); q=k[shapely.dwithin(X[k],ax,o['r']-10)]; g2=np.full(n,-1); g2[q]=0; deckfix.equalize(X,Z,k,g2,M['l'],fx_,say,layers=False)
    deckfix.lay(X,Z,M['id'],ll2xy,say)
    # order: by class priority inside is the renderer's job; items sorted by tile of the bbox centre
    bd=shapely.bounds(X); t=np.clip(((bd[:,1]+bd[:,3])/2-Y0)//2000,0,NTY-1)*NTX+np.clip(((bd[:,0]+bd[:,2])/2-X0)//2000,0,NTX-1); od=np.argsort(t,kind='stable'); co,own=shapely.get_coordinates(X[od],return_index=True); cnt=np.bincount(own,minlength=n); s=np.r_[0,np.cumsum(cnt)]; V=np.full((len(co),3),np.nan,'f4'); V[:,:2]=co
    for j,i in enumerate(od):
        if br[i] and Z[i] is not None: V[s[j]:s[j+1],2]=Z[i]
    I=np.zeros(n,LIT); Mo=M[od]; I['x0'],I['y0'],I['x1'],I['y1']=bd[od].T; 
    for a,b in(('cls','c'),('width','w'),('layer','l'),('flags','f'),('lanes','n'),('h','h')): I[a]=Mo[b]
    I['v0']=s[:-1]; I['nv']=cnt; wt=LC[np.clip(((Y1-co[:,1])/10).astype(int),0,LC.shape[0]-1),np.clip(((co[:,0]-X0)/10).astype(int),0,LC.shape[1]-1)]; wf=np.bincount(own,np.isin(wt,(1,5,9)),n)/cnt; I['flags'][np.isin(I['cls'],(30,31,32,33))&(wf>0.4)]|=8; I['seed']=(Mo['id']*2654435761)&0xffffffff
    save('ln_verts.npy',V); save('ln_items.npy',I); tileindex(I,'ln'); NM=[NM[i] for i in od]; k=[i for i in range(n) if any(NM[i])]
    pq.write_table(pa.table(dict(i=pa.array(np.arange(n),pa.uint32()),osm_way_id=pa.array(Mo['id']),**{c:pa.array([z[j] for z in NM],pa.string()) for j,c in enumerate(('name','name_en','ref','bridge_name'))})),D+'ln_names.parquet',compression='zstd')
    say('lines',n,'verts',len(V)); u,c=np.unique(I['cls'],return_counts=True); print({LN[x][0]:int(y) for x,y in zip(u,c)}); print('bridge without z',int(sum(Z[i] is None for i in Z)))
PT={1:'transmission tower (lattice)',2:'power pole',3:'single tree',4:'lighthouse / beacon',5:'chimney',6:'mast / antenna',7:'tower (other)',8:'crane (port gantry / construction)',9:'wind turbine',10:'street lamp',11:'monument / statue / memorial',12:'fountain',13:'flagpole',14:'storage tank / silo',15:'buoy / navigation mark',16:'mountain peak',17:'bridge pylon (mapped)',18:'aerialway pylon',19:'water tower',20:'windsock / other',
21:'pedestrian crossing',22:'tree of a mapped tree row',23:'traffic island',24:'traffic signal',25:'metro entrance',26:'railway station entrance',27:'street lift (elevator)',28:'bus stop',29:'ferry terminal',30:'bollard',31:'toll booth',32:'gate / barrier arm',33:'helipad',34:'playground / play equipment',35:'bench / picnic table',36:'shelter',37:'advertising board / screen',38:'fire hydrant',39:'post box / telephone',40:'crane with mapped outline or rail',41:'aircraft jet bridge',42:'small wind turbine (on a roof or in a park)'}
def points():
    T=pq.read_table(R+'points.parquet'); O=[];N=[]
    for i,(id,k,t,g) in enumerate(zip(T['id'].to_pylist(),T['k'].to_pylist(),T['tags'].to_pylist(),shapely.get_coordinates(shapely.from_wkb(np.array(T['geom'].to_pylist(),object))))):
        t=json.loads(t); e=t.get; m=e('man_made'); c=0
        if e('bridge:support')=='pylon': c=17
        elif e('aerialway')=='pylon': c=18
        elif e('power')=='tower': c=1
        elif e('power')=='pole': c=2
        elif e('power')=='generator' and e('generator:source')=='wind': c=9
        elif e('natural')=='tree': c=3
        elif e('natural')=='peak': c=16
        elif m: c=dict(lighthouse=4,beacon=4,chimney=5,mast=6,communications_tower=6,antenna=6,tower=7,crane=8,flagpole=13,storage_tank=14,silo=14,water_tower=19,obelisk=11).get(m,0)
        elif e('highway')=='street_lamp': c=10
        elif e('historic') in('monument','memorial') or e('tourism')=='artwork': c=11
        elif e('amenity')=='fountain': c=12
        elif (e('seamark:type') or '').startswith(('buoy','beacon','light')): c=15
        if c: O.append((g[0],g[1],c,num(e('height'),0.) if c!=16 else num(e('ele'),0.),(id*2654435761)&0xffffffff)); N.append((e('name'),e('name:en'),e('species'),e('species:en')))
    I=np.array(O,dtype=[('x','f4'),('y','f4'),('cls','u1'),('h','f4'),('seed','u4')]); save('pt_items.npy',I); k=[i for i in range(len(N)) if any(N[i])]
    pq.write_table(pa.table(dict(i=pa.array(k,pa.uint32()),**{c:pa.array([N[i][j] for i in k],pa.string()) for j,c in enumerate(('name','name_en','species','species_en'))})),D+'pt_names.parquet'); u,c=np.unique(I['cls'],return_counts=True); say('points',{PT[x]:int(y) for x,y in zip(u,c)})
def bridges():
    B=json.load(open(A+'/src/ground/bridges_src.json')); hk=pq.read_table(A+'/data/raw/buildings/hk.parquet',columns=['csuid','geom','h','area']); g=shapely.from_wkb(np.array(hk['geom'].to_pylist(),object)); tr=shapely.STRtree(g)
    for b in B:
        for p in b['pylons']:
            p['x'],p['y']=[round(float(v),1) for v in ll2xy(p['lon'],p['lat'])]
            if p['pos_q']==0: p['bld_csuid']=[hk['csuid'][int(i)].as_py() for i in tr.query(shapely.Point(p['x'],p['y']).buffer(30),predicate='intersects') if hk['h'][int(i)].as_py()>100 and hk['area'][int(i)].as_py()<200]
        b['spans']=[dict(axis_xy=[[round(float(v),1) for v in ll2xy(*c)] for c in s_['axis']],deck_z=s_['deck']) for s_ in b['spans']]; b.pop('name_match',None)
    json.dump(B,open(D+'bridges.json.tmp','w'),ensure_ascii=False,indent=1); os.replace(D+'bridges.json.tmp',D+'bridges.json'); say('bridges',len(B),[len(p.get('bld_csuid',[])) for b in B for p in b['pylons']])
if __name__=='__main__':
    for a in(sys.argv[1:] or ['areas','lines','points','bridges']): globals()[a]()
