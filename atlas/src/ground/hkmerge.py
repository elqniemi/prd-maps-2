"""Official Hong Kong data into the general layers.  usage: hkmerge.py lines   (after build.py lines, before detail.py)
        hkmerge.py points  (after detail.py)
lines : surveyed / fitted road decks, official footbridges, subways and stairs with true heights replace the OSM estimates; ln_hks.npy = share of a line on official pavement
points: official trees, lamp posts, signals and bus stops replace the OSM ones in Hong Kong"""
import sys,os,collections,numpy as np,shapely,pyarrow as pa,pyarrow.parquet as pq,rasterio
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import dijkstra; from scipy.spatial import cKDTree
A='/home/user/prd-atlas'; sys.path[:0]=[A+'/src/ground',A+'/src/common']; import build; from build import D,R,LIT,say; from hktwin_dec import *; from hkstreet import xy,seedof; from deckfix import key as nkey,official; from proj import ll2xy
def hkpoly():
    g=shapely.from_wkb(open(A+'/data/raw/buildings/hkb.wkb','rb').read()); shapely.prepare(g); return g
def decks():
    plan,run=highways(); O=collections.defaultdict(list); AP=collections.defaultdict(list)
    for key,k,s,f,i,a,b,nm,p,ex in features('streets'):
        if k!=2: continue
        P=[(q,None,True) for q,g in run.get((i,b),()) if len(g)==0]
        if not P and (i,b) not in run and f&96==32: P=[(b,p,False)]
        for q,p0,ap in P:
            w=plan.get((i,q)); r=w[1] if w and w[0]>0 else p0 if not w or w[0]<0 else None
            if r is not None and len(r)>1: (AP if ap else O)[i].append(np.column_stack([xy(r[:,[0,2]]),r[:,1]+HKPD]))
    return O,AP
def onto(v,L,rmax):
    """heights of the 3-D lines L at the plan points v; nan beyond rmax"""
    a=np.concatenate([l[:-1] for l in L]); b=np.concatenate([l[1:] for l in L]); z=np.full(len(v),np.nan)
    for s in range(0,len(v),2000):
        p=v[s:s+2000,None]; d=b[None,:,:2]-a[None,:,:2]; t=np.clip(((p-a[None,:,:2])*d).sum(2)/np.maximum((d**2).sum(2),1e-9),0,1); h=np.hypot(*(a[None,:,:2]+t[...,None]*d-p).transpose(2,0,1)); j=h.argmin(1); r=np.arange(len(j)); z[s:s+2000]=np.where(h[r,j]<rmax,a[j,2]+t[r,j]*(b[j,2]-a[j,2]),np.nan)
    return z
def runs(k):
    """(start, stop) of the true runs of a boolean vector"""
    e=np.diff(np.r_[0,k.astype(int),0]); return list(zip(np.nonzero(e==1)[0],np.nonzero(e==-1)[0]))
def lines():
    I=np.load(D+'ln_items.npy'); V=np.load(D+'ln_verts.npy'); N=pq.read_table(D+'ln_names.parquet'); ids=N['osm_way_id'].to_numpy(); assert (ids>0).all(),'already merged: run build.py lines first'
    NM=N.select(['name','name_en','ref','bridge_name']).to_pydict(); H=hkpoly(); hk=np.nonzero(shapely.contains_xy(H,(I['x0']+I['x1'])/2.,(I['y0']+I['y1'])/2.))[0]; say('lines',len(I),'in Hong Kong',len(hk))
    v0=I['v0'].astype('i8'); nv=I['nv'].astype('i8'); G={i:np.asarray(V[v0[i]:v0[i]+nv[i]],float) for i in hk}; new=[]; drop=set(); c=I['cls']; fl=I['flags']; road=lambda i:c[i]<=8 or 14<=c[i]<=18
    # ---- road decks
    O,AP=decks(); brd=[i for i in hk if fl[i]&1 and (road(i) or c[i] in(10,11,12,13))]; th={}
    for i in brd:
        L=O.get(int(ids[i])&0xffffffff)
        if L: th[i]=onto(G[i][:,:2],L,4.)
    od_=set()   # surveyed decks of the long-span bridges (official_decks.json) win over the fit
    for i in brd:
        z_=official(G[i][:,:2],int(c[i]),ll2xy); k=np.isfinite(z_)
        if k.any(): t_=th.get(i,np.full(len(G[i]),np.nan)).copy(); t_[k]=z_[k]; th[i]=t_; od_|=set(nkey(G[i][k,:2]).tolist())
    P=np.concatenate([G[i] for i in brd]); own=np.repeat(np.arange(len(brd)),[len(G[i]) for i in brd]); T=np.concatenate([th.get(i,np.full(len(G[i]),np.nan)) for i in brd]); u,fi,inv=np.unique(nkey(P[:,:2]),return_index=True,return_inverse=True); m=len(u); mine=P[fi,2]; ok=np.isfinite(T); n=np.bincount(inv[ok],minlength=m); off=np.where(n>0,np.bincount(inv[ok],T[ok],m)/np.maximum(n,1),np.nan)
    d30=rasterio.open(D+'dem_30.tif'); gz=np.array([s[0] for s in d30.sample(P[fi,:2])]); isr=np.array([road(i) for i in brd])[own][fi]; wat=np.zeros(m,bool)
    for j,i in enumerate(brd):
        q=inv[own==j] if 0 else None
    s=np.r_[0,np.cumsum(np.bincount(own,minlength=len(brd)))]
    for j,i in enumerate(brd):   # long spans over water: the source project has no survey there
        if not road(i): continue
        q=inv[s[j]:s[j+1]]; w=gz[q]<-.5; L=np.hypot(*np.diff(G[i][:,:2],axis=0).T).sum()
        if w.sum()>3 and w.mean()*L>120: wat[q[w]]=True
    keep=(wat|(isr&(off-mine<-20)))&~np.isin(u,list(od_)); sm=own[1:]==own[:-1]; a,b=inv[:-1][sm],inv[1:][sm]; l=np.maximum(np.hypot(*np.diff(P[:,:2],axis=0)[sm].T),.05); W=coo_matrix((l,(a,b)),(m,m)).tocsr(); W=W.maximum(W.T); C=W.tocoo(); e=np.nonzero(keep)[0]; W2=coo_matrix((np.r_[C.data,np.full(len(e),1e-3)],(np.r_[C.row,np.full(len(e),m)],np.r_[C.col,e])),(m+1,m+1)).tocsr(); dist=np.minimum(dijkstra(W2,True,m)[:m],1e5)
    dl=off-mine; kn=np.isfinite(dl)&~keep; f=np.where(kn,dl,0.); B=(W>0).astype(float); dg=np.maximum(np.asarray(B.sum(1)).ravel(),1)
    for _ in range(400): f=np.where(kn,dl,np.where(keep,0,(B@f)/dg))
    f=np.where(keep,0,np.clip(f,-.045*dist,.045*dist)); z=mine+f; zi=z[inv]; q0=np.zeros(len(brd),bool)
    for j,i in enumerate(brd): G[i][:,2]=zi[s[j]:s[j+1]]
    for i in hk:   # railway in the lower deck: same surveyed profile, blended into the graded line over 300 m
        if fl[i]&1 and 20<=c[i]<=25:
            z_=official(G[i][:,:2],int(c[i]),ll2xy); k=np.isfinite(z_)
            if k.any(): s_=np.r_[0,np.cumsum(np.hypot(*np.diff(G[i][:,:2],axis=0).T))]; e_=np.interp(s_,s_[k],(z_-G[i][:,2])[k]); w_=np.clip(1-np.maximum(s_[k][0]-s_,s_-s_[k][-1])/300,0,1); G[i][:,2]+=e_*w_
    node=dict(zip(u.tolist(),range(m))); say('deck ways',len(brd),'with fitted profile',len(th),'nodes changed',int(kn.sum()),'kept (long water spans)',int(keep.sum()),'change m pct',np.percentile(f[kn],[5,25,50,75,95]).round(1))
    # approaches: raised parts of ways that carry no bridge tag
    na=0
    for i in hk:
        L=AP.get(int(ids[i])&0xffffffff)
        if not L or fl[i]&3 or not road(i): continue
        g=shapely.segmentize(shapely.LineString(G[i][:,:2]),6.); p=shapely.get_coordinates(g); z_=onto(p,L,2.5); k=np.isfinite(z_)
        if k.sum()<2: continue
        for e_ in(0,-1):   # meet the bridge deck
            j=node.get(int(nkey(p[[e_]])[0]))
            if j is not None and k[e_]: s_=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; dd=np.abs(s_-s_[e_]); z_+=(z[j]-z_[e_])*np.clip(1-dd/80,0,1)
        drop.add(i); na+=1; R_=runs(k)
        for x,y in R_:
            if y-x>1: new.append((i,np.column_stack([p[x:y],z_[x:y]]),fl[i]|1,None))
        for x,y in runs(~k): x,y=max(x-1,0),min(y+1,len(p)); y-x>1 and new.append((i,np.column_stack([p[x:y],np.full(y-x,np.nan)]),fl[i],None))
    say('ways with raised approaches',na)
    # ---- footbridges, subways, stairs of the pedestrian network
    WD={8:1.64,9:1.64,10:1.65,12:2.25,4:4.65,2:3.7}; F=[]; sid=set(); lifts=[]
    for key,k,s_,f_,i,a_,b_,nm,p,ex in features('structures'):
        sid.add(i); q=np.column_stack([xy(p[:,[0,2]]),p[:,1]+HKPD]); md=f_&7
        if s_==10: lifts.append((*q[0,:2],q[:,2].min(),q[:,2].max(),i)); continue
        F.append((md,s_,f_,i,nm,q))
    ns=len(F)
    ind=set()
    for key,k,s_,f_,i,a_,b_,nm,p,ex in features('paths'):
        if f_&7==2 or f_&8: ind.add(i)
        if s_==12 and f_&15==1 and i not in sid: F.append((0,12,f_,i,nm,np.column_stack([xy(p[:,[0,2]]),p[:,1]+HKPD])))
    say('official structures',ns,'other outdoor stairs',len(F)-ns,'lifts',len(lifts))
    gm=np.array([shapely.LineString(q[5][:,:2]) for q in F],object); md=np.array([q[0] for q in F]); tr={k:shapely.STRtree(gm[md==k]) for k in(0,2,4)}; st12=shapely.STRtree(gm[np.array([q[1] for q in F])==12]); rm=collections.Counter()
    for i in hk:
        if c[i] not in(8,10,11,12,13): continue
        t=[(tr[2],5.)] if fl[i]&33 else [(tr[4],6.)] if fl[i]&2 else []
        if c[i]==12: t.append((st12,4.))
        if not t: continue
        g=shapely.LineString(G[i][:,:2]); p=shapely.line_interpolate_point(g,np.arange(.5,max(g.length,1),4)); hit=np.zeros(len(p),bool)
        for tt,r in t: hit[tt.query(p,predicate='dwithin',distance=r)[0]]=True
        if hit.mean()>=.6: drop.add(i); rm[('bridge' if fl[i]&1 else 'ramp/stair' if fl[i]&32 else 'subway' if fl[i]&2 else 'ground stair')]+=1
    say('OSM ways replaced',dict(rm)); CL={8:12,9:10,12:12,11:10}; ex_=[]
    for mdv,s_,f_,i,nm,q in F: new.append((-1,q,1 if mdv==2 and s_!=12 else 2 if mdv==4 else 32,(CL.get(s_,10),WD.get(s_,2.86),-int(i),nm or None,bool(f_&8) if mdv else bool(f_&16),s_,i in ind)))
    # ---- write
    kp=np.ones(len(I),bool); kp[list(drop)]=False; old=np.nonzero(kp)[0]; ish=np.zeros(len(I),bool); ish[hk]=True; J=np.zeros(len(old)+len(new),LIT); J[:len(old)]=I[old]; src=np.r_[old,[x[0] for x in new]]; geo=[None]*len(old)+[x[1] for x in new]; oid=np.r_[ids[old],np.zeros(len(new),'i8')]; ex=np.zeros(len(J),[('sub','u1'),('covered','u1'),('conveying','i1')]); nmn={}
    for k,(i,q,f_,o) in enumerate(new,len(old)):
        if i>=0: J[k]=I[i]; oid[k]=ids[i]; J['flags'][k]=f_
        else: J['cls'][k],J['width'][k]=o[0],o[1]; J['layer'][k]=1 if f_&33 and f_!=32 else -1 if f_&2 else 0; J['flags'][k]=f_; oid[k]=o[2]; nmn[k]=o[3]; ex[k]=(33 if o[6] else 31 if f_&2 else 32 if o[0]==12 else 30,o[4],1 if o[5] in(8,9) else 0); J['seed'][k]=seedof(q[:1,:2])[0]
        J['x0'][k],J['y0'][k]=q[:,:2].min(0); J['x1'][k],J['y1'][k]=q[:,:2].max(0); J['nv'][k]=len(q)
    od=np.argsort(np.clip(((J['y0']+J['y1'])/2-build.Y0)//2000,0,build.NTY-1)*build.NTX+np.clip(((J['x0']+J['x1'])/2-build.X0)//2000,0,build.NTX-1),kind='stable'); cnt=J['nv'][od].astype('i8'); s=np.r_[0,np.cumsum(cnt)]; U=np.full((s[-1],3),np.nan,'f4')
    for k,j in enumerate(od):
        i=src[j]; U[s[k]:s[k+1]]=geo[j] if geo[j] is not None else G[i] if ish[i] else V[v0[i]:v0[i]+nv[i]]
    J=J[od]; J['v0']=s[:-1]; build.save('ln_verts.npy',U); build.save('ln_items.npy',J); build.tileindex(J,'ln'); np.save(R+'hk_ln_extra.npy',ex[od])
    pq.write_table(pa.table(dict(i=pa.array(np.arange(len(J)),pa.uint32()),osm_way_id=pa.array(oid[od]),**{q:pa.array([(NM[q][src[j]] if src[j]>=0 else nmn[j] if q=='name_en' else None) for j in od],pa.string()) for q in NM})),D+'ln_names.parquet.tmp',compression='zstd'); os.replace(D+'ln_names.parquet.tmp',D+'ln_names.parquet'); np.save(R+'hk_lifts.npy',np.array(lifts)); say('lines written',len(J),'official',int((oid<0).sum()))
    cover(J,U,H)
def cover(J,U,H):
    """share of each ground line that runs on an official pavement polygon"""
    AI=np.load(D+'hks_ar_items.npy'); RG=np.load(D+'hks_ar_rings.npy'); AV=np.load(D+'hks_ar_verts.npy').astype(float); k=np.nonzero(AI['cls']<=110)[0]; r0=AI['ring0'][k]; pg=shapely.polygons(shapely.linearrings(np.concatenate([np.r_[AV[a:a+n],AV[a:a+1]] for a,n in RG[r0]]),indices=np.repeat(np.arange(len(k)),RG[r0,1]+1))); tr=shapely.STRtree(pg)
    h=np.nonzero(((J['cls']<=14)|((J['cls']>=15)&(J['cls']<=17)))&((J['flags']&3)==0)&shapely.contains_xy(H,(J['x0']+J['x1'])/2.,(J['y0']+J['y1'])/2.))[0]; g=np.array([shapely.LineString(U[J['v0'][i]:J['v0'][i]+J['nv'][i],:2]) for i in h],object); L=shapely.length(g); n=np.maximum((L/6).astype(int),1); o=np.repeat(np.arange(len(h)),n); f=(np.arange(n.sum())-np.repeat(np.cumsum(n)-n,n)+.5)/np.repeat(n,n); p=shapely.line_interpolate_point(g[o],f*L[o]); hit=np.zeros(len(p),bool); hit[tr.query(p,predicate='intersects')[0]]=True
    q=np.zeros(len(J),'u1'); q[h]=np.round(np.bincount(o,hit,len(h))/n*255); build.save('ln_hks.npy',q); rd=(J['cls'][h]<=7)|(J['cls'][h]>=14); say('on official pavement: road km',round(float((L*q[h]/255)[rd].sum()/1000)),'of',round(float(L[rd].sum()/1000)))
def points():
    I=np.load(D+'pt_items.npy'); T=np.load(D+'pt_attr.npy'); NM={r['i']:r for r in pq.read_table(D+'pt_names.parquet').to_pylist()}; K=np.load(D+'hks_rp_items.npy'); KT=np.load(D+'hks_rp_attr.npy'); KN=pq.read_table(D+'hks_rp_names.parquet').to_pylist(); E=pq.read_table(D+'entrances.parquet'); H=hkpoly(); hk=shapely.contains_xy(H,I['x'].astype(float),I['y'].astype(float)); xyz=lambda A:np.column_stack([A['x'],A['y']]).astype(float)
    assert not ((I['cls']==10)&(T['q']==0)).any(),'already merged: run detail.py points first'
    rm=hk&np.isin(I['cls'],(10,28)); t=cKDTree(xyz(K[K['cls']==3])); z=np.nonzero(hk&np.isin(I['cls'],(3,22)))[0]; rm[z[t.query(xyz(I[z]))[0]<np.where(I['cls'][z]==22,8,3)]]=True; t=cKDTree(xyz(K[K['cls']==24])); z=np.nonzero(hk&(I['cls']==24))[0]; rm[z[t.query(xyz(I[z]))[0]<30]]=True
    L=np.load(R+'hk_lifts.npy'); z=np.nonzero(hk&(I['cls']==27))[0]; rm[z[cKDTree(L[:,:2]).query(xyz(I[z]))[0]<12]]=True; Lp=np.zeros(len(L),I.dtype); Lt=np.zeros(len(L),T.dtype); Lp['x'],Lp['y']=L[:,:2].T; Lp['cls']=27; Lp['h']=L[:,3]-L[:,2]+3; Lp['seed']=seedof(L[:,:2]); Lt['dir']=np.nan
    kp=np.nonzero(~rm)[0]; mp=np.full(len(I),-1); mp[kp]=np.arange(len(kp)); n0=len(kp); J=np.concatenate([I[kp],K,Lp]); Q=np.concatenate([T[kp],KT,Lt]); say('OSM points removed',{int(a):int(b) for a,b in zip(*np.unique(I['cls'][rm],return_counts=True))},'official added',len(K)+len(L))
    M={int(mp[i]):r for i,r in NM.items() if mp[i]>=0}
    for r in KN: M[n0+r['i']]=r
    # station exits: door position, level and direction from the station survey
    ST={l.split('\t')[0]:l.split('\t') for l in open(SRC+'stations.txt',encoding='utf8').read().splitlines()}; X=[l.split() for l in open(SRC+'exits.txt',encoding='utf8').read().splitlines()]; W=np.array([x[-6:] for x in X],float); d=xy(W[:,[0,2]]); o=xy(W[:,[3,5]]); di=np.degrees(np.arctan2(*(d-o).T[::-1]))%360; e=E.to_pydict(); ex=np.column_stack([e['x'],e['y']]); e['z']=[None]*len(ex); e['station_code']=[None]*len(ex); e['i']=mp[E['i'].to_numpy()].tolist(); assert min(e['i'])>=0; nm=no=0; add=[]
    for a in range(len(X)):
        h=np.hypot(*(ex-d[a]).T); c=np.nonzero(h<60)[0]; c=[q for q in c if (e['ref'][q] or '').replace(' ','').upper()==X[a][1].upper() and e['station_code'][q] is None] or [q for q in c if h[q]<6 and not e['ref'][q] and e['station_code'][q] is None]
        if c: q=min(c,key=lambda q:h[q]); e['x'][q],e['y'][q]=map(float,d[a]); e['z'][q]=float(W[a,1]+HKPD); e['dir_in'][q]=float(di[a]); e['ref'][q]=e['ref'][q] or X[a][1]; e['station_code'][q]=X[a][0]; J['x'][e['i'][q]],J['y'][e['i'][q]]=d[a]; Q['dir'][e['i'][q]]=di[a]; nm+=1
        else: add.append(a)
    Y=np.zeros(len(add),J.dtype); Yt=np.zeros(len(add),Q.dtype)
    for z,a in enumerate(add):
        Y[z]=(d[a][0],d[a][1],25,0,seedof(d[a:a+1])[0]); Yt[z]=(di[a],0,0,4,0); i=len(J)+z; s=ST[X[a][0]]; M[i]=dict(ref=X[a][1]); row=dict(i=i,x=float(d[a][0]),y=float(d[a][1]),kind='metro',ref=X[a][1],station_near=s[1]+' '+s[2],station_near_en=s[2],station_dist=0.,dir_in=float(di[a]),z=float(W[a,1]+HKPD),station_code=X[a][0])
        for n in e: e[n].append(row.get(n))
    J=np.concatenate([J,Y]); Q=np.concatenate([Q,Yt]); say('station exits surveyed',len(X),'matched to OSM',nm,'added',len(add)); E=pa.table(e)
    k=sorted(M); build.save('pt_items.npy',J); build.save('pt_attr.npy',Q); pq.write_table(pa.table(dict(i=pa.array(k,pa.uint32()),**{n:pa.array([M[z].get(n) for z in k],pa.string()) for n in('name','name_en','species','species_en','ref')})),D+'pt_names.parquet.tmp',compression='zstd'); os.replace(D+'pt_names.parquet.tmp',D+'pt_names.parquet')
    pq.write_table(E,D+'entrances.parquet.tmp'); os.replace(D+'entrances.parquet.tmp',D+'entrances.parquet'); say('points',len(J))
if __name__=='__main__':
    for a in sys.argv[1:]: globals()[a]()
