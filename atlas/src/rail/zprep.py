"""station depth targets -> absolute rail levels (needs ground) -> raw/rail/anchors.pkl"""
import pickle,sys,collections,json,os
import numpy as np
sys.path.insert(0,'/home/user/prd-atlas/src/common'); import proj
from linecfg import *
from zsolve import Raster,ground,R,D
def main():
    a=pickle.load(open(R+'anchors_raw.pkl','rb')); g=pickle.load(open(R+'geom.pkl','rb')); dem=Raster('dem_30.tif');lc=Raster('landcover_10.tif')
    ctr=collections.defaultdict(list)
    Z=[]; zz={}
    for c,s0,s1,k,r in a['zone']:
        P=np.array([pos for pos in [g['pos'][c][r['tracks'][0][1]] if False else None]]) if False else None
        xy=np.array([u['xy'] for u in r['runs']]); gg=ground(xy[:,0],xy[:,1],dem,lc)[0]; ground_=float(np.median(gg)); r['ground']=ground_; zz[k]=ground_
        z=None;w=0
        if r.get('zabs') is not None: z=r['zabs'];w=30.
        elif r['depth'] is not None:
            z=ground_-r['depth']; w={0:30.,1:3.,2:.6}[r['qz']]
        Z.append((c,s0,s1,z,w))
    # Hong Kong: surveyed platform levels replace the estimates
    H=g.get('hk',[]); hk_c={}
    import hk
    for h in H:
        P=g['pos'][h['chain']]; pr=hk.proj(P,h['tce'][[0,-1]]); s0,s1=sorted(pr[:,0]); hk_c.setdefault(h['chain'],[]).append((s0,s1,h['z']))
    if H:
        # line-stations that have at least one official platform: drop the estimate on the matched chains, copy it to unmatched ones
        zs={}
        for h in H: 
            if h['node'] is None: continue
            zs.setdefault((h['line'],h['node']),[]).append(h['z'])
        Z2=[]
        for (c,s0,s1,z,w),(_,_,_,k,r) in zip(Z,a['zone']):
            m=[q for q in hk_c.get(c,[]) if q[0]<s1 and q[1]>s0]
            if m: continue
            if k in zs: z=float(np.mean(zs[k])) ; w=6.
            Z2.append((c,s0,s1,z,w))
        Z=Z2+[(c,s0-6,s1+6,z,3e4) for c,v in hk_c.items() for s0,s1,z in v]
    # double-deck bridges: rail inside the girder, a fixed depth below the real road deck, point by point over the whole bridge
    from scipy.spatial import cKDTree
    import pyarrow.parquet as pq
    a['deck']=[]; dk=collections.defaultdict(list); BR={q['name']:q for q in json.load(open(D+'bridges.json'))}; prof=[]
    wid=pq.read_table(D+'ln_names.parquet',columns=['osm_way_id'])['osm_way_id'].to_numpy(); IT=np.load(D+'ln_items.npy',mmap_mode='r'); LV=np.load(D+'ln_verts.npy',mmap_mode='r'); SRC='/home/user/prd-atlas/src/ground/'
    for q in json.load(open(SRC+'official_decks.json')):
        if q.get('lower_drop'): v=np.array(q['profile']); prof.append((q['bridge'],[np.column_stack([*proj.ll2xy(v[:,0],v[:,1]),v[:,2]-q['lower_drop']])]))
    for q in json.load(open(SRC+'bridge_overrides.json')).get('lower_deck',()):             # Sai Van: road layer of the upper deck
        if not q.get('above'): continue
        drop=BR.get(q['bridge'],{}).get('rail_deck_drop') or q['drop']; ways=[]
        for i in np.where(np.isin(wid,q['above']))[0]:
            v=np.asarray(LV[int(IT['v0'][i]):int(IT['v0'][i])+int(IT['nv'][i])],float); v=v[np.isfinite(v[:,2])]; ways.append(v-[0,0,drop])
        prof.append((q['bridge'],ways))
    dn={}
    for name,ways in prof:
        S=[]
        for v in ways:
            s=np.r_[0,np.cumsum(np.hypot(*np.diff(v[:,:2],axis=0).T))]; t=np.arange(0,s[-1],5.); S.append(np.column_stack([np.interp(t,s,v[:,i]) for i in(0,1,2)]))
        S=np.vstack(S); T=cKDTree(S[:,:2]); n0=len(dn); cs=set()
        for c,P in enumerate(g['pos']):
            if g['kind'][c]=='tram': continue
            for j,q in enumerate(T.query_ball_point(P,26.)):
                if q: dn[(c,j)]=float(S[q,2].mean()); cs.add(c)
        z_=[v for (c,j),v in dn.items() if c in cs]; print('  rail in the girder of',name,'nodes',len(dn)-n0,'chains',len(cs),'z %.1f to %.1f'%(min(z_),max(z_)))
    a['decknode']=[(c,j,z) for (c,j),z in dn.items()]
    DK=[]
    DK+=[('Jinhai Bridge',np.array([-25242.,-89213.]),np.array([-24335.,-88743.]),30.2,40.)]                        # road and rail on one deck: tower 137 m less 106.8 m above deck, pylon to pylon
    for en,A,B,zr,wd in DK:
        d=(B-A)/np.hypot(*(B-A)); n_=0
        for c,P in enumerate(g['pos']):
            if g['kind'][c]=='tram' or abs(P[:,0]-A[0]).min()>3000: continue
            t=(P-A)@d; o=abs((P-A)@np.array([-d[1],d[0]])); k=(o<wd)&(t>-20)&(t<np.hypot(*(B-A))+20)
            if k.sum()<2: continue
            s=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; dk[c].append((s[k].min(),s[k].max(),zr)); n_+=1
        print('  rail deck',en,zr,'tracks',n_)
    Z+=[(c,s0,s1,z,300.) for c,v in dk.items() for s0,s1,z in v]
    # route spans between points of known level in Hong Kong: the viaducts there run straight from one to the next
    import hkcompare
    REF={}; nr=[0,0]
    for l,_,_,xy,h,_ in hkcompare.metro(): REF.setdefault(l,[]).append((xy[:-1],xy[1:],h[:-1],h[1:]))
    REF={l:[np.concatenate(q) for q in zip(*v)] for l,v in REF.items()}
    sp=[]; pt=pickle.load(open(R+'stn.pkl','rb'))['PATHS']; cs_={}
    for r,recs in zip(g['routes'],pt):
        for rc in recs:
            if rc is None: continue
            s,C=rc[1],rc[2]; K=[]
            for i,cj in enumerate(C):
                if not cj: continue
                c,j=cj
                if (c,j) in dn: K.append((i,dn[(c,j)])); continue
                if c not in hk_c and c not in dk: continue
                if c not in cs_: cs_[c]=np.r_[0,np.cumsum(np.hypot(*np.diff(g['pos'][c],axis=0).T))]
                for s0,s1,z in hk_c.get(c,[])+dk.get(c,[]):
                    if s0-6<=cs_[c][j]<=s1+6: K.append((i,z)); break
            CC=np.array([u if u else (-1,0) for u in C]); s=np.asarray(s)
            for (i,za),(k,zb) in zip(K,K[1:]):
                if k-i>1 and s[k]-s[i]>60 and s[k]-s[i]<8000: sp.append((CC[i:k+1],za+(zb-za)*(s[i:k+1]-s[i])/(s[k]-s[i]),False))
            # heights fitted in generated-hk-twin-game for the same line and direction of travel; not on the Lantau Link, where the deck level above decides
            if K and r['line'] in REF:
                xy=np.array([g['pos'][c][j] if c>=0 else (np.nan,np.nan) for c,j in CC]); xy=np.column_stack([np.interp(s,s[CC[:,0]>=0],xy[CC[:,0]>=0,i]) for i in(0,1)]); hd=np.gradient(xy,axis=0); hd/=np.maximum(np.hypot(*hd.T),1e-6)[:,None]
                A,B,za,zb=REF[r['line']]; e=B-A; n2=np.maximum((e**2).sum(1),1e-6); u_=e/np.sqrt(n2)[:,None]; T=cKDTree((A+B)/2); zr=np.full(len(xy),np.nan)
                for v,(q,nb) in enumerate(zip(xy,T.query_ball_point(xy,12.))):
                    if not nb: continue
                    nb=np.array(nb); t=np.clip(((q-A[nb])*e[nb]).sum(1)/n2[nb],0,1); d=np.hypot(*(A[nb]+e[nb]*t[:,None]-q).T)+20*((u_[nb]@hd[v])<.7); m=int(np.argmin(d))
                    if d[m]<5: zr[v]=za[nb[m]]+(zb[nb[m]]-za[nb[m]])*t[m]
                if r['line'] in('AEL','TCL'): zr[(xy[:,0]>35400)&(xy[:,0]<40700)&(xy[:,1]>-62300)]=np.nan
                sp.append((CC,zr,True)); nr[0]+=int(np.isfinite(zr).sum()); nr[1]+=len(zr)
    # trams and Light Rail: fitted rail heads
    Lg=hkcompare.light(); A=np.vstack([q[:-1] for q,_ in Lg]); B=np.vstack([q[1:] for q,_ in Lg]); za=np.concatenate([h[:-1] for _,h in Lg]); zb=np.concatenate([h[1:] for _,h in Lg]); T=cKDTree((A+B)/2); e=B-A; n2=np.maximum((e**2).sum(1),1e-9); nl=0
    for c,P in enumerate(g['pos']):
        if g['kind'][c] not in('tram','light_rail') or P[0,0]<12000 or P[0,1]>-42500: continue
        zr=np.full(len(P),np.nan)
        for v,(q,nb) in enumerate(zip(P,T.query_ball_point(P,6.))):
            if not nb: continue
            nb=np.array(nb); t=np.clip(((q-A[nb])*e[nb]).sum(1)/n2[nb],0,1); d=np.hypot(*(A[nb]+e[nb]*t[:,None]-q).T); m=int(np.argmin(d))
            if d[m]<2.2: zr[v]=za[nb[m]]+(zb[nb[m]]-za[nb[m]])*t[m]
        nl+=int(np.isfinite(zr).sum()); sp.append((np.c_[np.full(len(P),c),np.arange(len(P))],zr,True))
    # river crossings outside Hong Kong: deck level of the ground module (ship clearance), matched by OSM way
    rows=np.where(np.isin(np.asarray(IT['cls']),(22,23,24,25,28))&((np.asarray(IT['flags'])&1)>0))[0]; DZ={}
    for i in rows: DZ.setdefault(int(wid[i]),[]).append(np.asarray(LV[int(IT['v0'][i]):int(IT['v0'][i])+int(IT['nv'][i])],float))
    CL=json.load(open('/home/user/prd-atlas/src/ground/clearance.json')); wr=np.column_stack(proj.ll2xy(*np.array(CL['west_river'],float).T)); bx=np.column_stack(proj.ll2xy([q['lon'] for q in CL['bridges']],[q['lat'] for q in CL['bridges']])); br=np.array([q['r'] for q in CL['bridges']])+600.; bh=np.array([q['clear'] for q in CL['bridges']])+8.
    bx=np.vstack([bx,np.column_stack(proj.ll2xy([113.1228],[22.4249]))]); br=np.r_[br,1500.]; bh=np.r_[bh,30.]              # West River bridge of the Guangzhou-Zhuhai railway near Jiangmen
    def caps(P):
        """highest credible deck: documented ship clearance, West River trunk 22 m, other water from 90 m width at most 18 m, each plus flood reserve and girder; 0 on land"""
        s=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; w=lc(P[:,0],P[:,1])==1; wt=np.zeros(len(P),bool); r=np.flatnonzero(np.diff(np.r_[0,w.astype(int),0])).reshape(-1,2).tolist(); m_=[]
        for i0,i1 in r:                                       # water at least 90 m wide along the track; gaps up to 60 m are piers or the deck itself in the land cover
            if m_ and s[i0]-s[m_[-1][1]-1]<60: m_[-1][1]=i1
            else: m_.append([i0,i1])
        for i0,i1 in m_:
            if s[min(i1,len(P)-1)]-s[max(i0-1,0)]>=90: wt[i0:i1]=True
        c=np.where(wt,22.5,0.); e=wr[1:]-wr[:-1]; t=np.clip(((P[:,None]-wr[:-1])*e).sum(2)/(e**2).sum(1),0,1); d=np.hypot(*np.moveaxis(wr[:-1]+t[...,None]*e-P[:,None],2,0)).min(1); c=np.where(wt&(d<1500),30.,c)
        m=np.hypot(*np.moveaxis(P[:,None]-bx,2,0))<br; return np.where(m.any(1),(m*bh).max(1),c)
    del wid; nw=set(); nn=0; hi=0.; riv=[]
    for c,(ch,P) in enumerate(zip(g['chains'],g['pos'])):
        w_=[g['ew'][(min(q,v),max(q,v))] for q,v in zip(ch,ch[1:])]
        if not any(q in DZ for q in w_): continue
        hk__=(P[:,0]>12000)&(P[:,1]<-42500)&(P[:,1]+42500<(P[:,0]-39000)*.28+1500); cap=caps(P)
        gd=ground(P[:,0],P[:,1],dem,lc)[0]
        for j in range(len(P)):
            q=w_[min(j,len(w_)-1)]
            if q not in DZ or gd[j]>6 or hk__[j] or cap[j]<=0: continue
            v=np.vstack(DZ[q]); d=np.hypot(*(v[:,:2]-P[j]).T); k=np.argsort(d)[:2]; h=v[k,2]
            if d[k[0]]>120 or not np.isfinite(h).all(): continue
            h=float((h/np.maximum(d[k],.1)).sum()/(1/np.maximum(d[k],.1)).sum())
            h=min(h,cap[j])
            if h-gd[j]>8: riv.append((c,j,h)); nw.add(q); nn+=1; hi=max(hi,h)          # deck raised for ships
    print('  river decks from the ground module: ways',len(nw),'nodes',nn,'highest %.1f'%hi)
    a['river']=riv; a['span']=sp; print('  spans between known levels',sum(not q[2] for q in sp),'; heights taken over: MTR nodes',nr[0],'of',nr[1],', tram and Light Rail',nl)
    a['stacked']=[(tuple(h['tce'].mean(0)),260.,h['line']) for h in H]
    a['zone']=Z; pickle.dump(a,open(R+'anchors.pkl','wb'),4)
    S=pickle.load(open(R+'stn.pkl','rb'))
    for k,v in zz.items(): S['ST'][k]['ground']=v
    pickle.dump(S,open(R+'stn.pkl','wb'),4)
if __name__=='__main__': main()
