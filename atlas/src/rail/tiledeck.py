"""Trackbed heights from the official 3D structure models of Hong Kong (LandsD, railsheets.py) -> data/raw/rail/tiledeck.pkl: [(chain, s, bed z msl)]
Lowest continuous upward-facing surface under both rails, followed along the track; parapets, noise barriers and canopies do not form such a path.
tiledeck.py compare [rail_phys.npy]: finished track against the trackbed every 20 m, per line."""
import json,sys,pickle,collections,numpy as np,shapely
A='/home/user/prd-atlas/'; sys.path.insert(0,A+'src/common'); from proj import ll2xy
R=A+'data/raw/rail/'; D=A+'data/derived/'
DECK=('05','06')                                            # model types of railway viaducts and bridges (found by comparison with the tracks; the type list is not published with the data)
RAIL=.22                                                    # top of rail above the trackbed of the tile, same figure as in the renderer (assumed, no source)
def tiles(kinds=None):
    """upward faces of the structure models per sheet: [(sheet, bbox, triangles [n,3,3] PRDTM and m msl, tree)]; model type = characters 12 and 13 of the id"""
    sys.path.insert(0,A+'src/landmarks_hk'); import gltf,os; o=[]; S=R+'lsd3d/nt/'
    for sh in sorted(os.listdir(S)):
        if not os.path.isdir(S+sh): continue
        c=S+sh+'.tops.npz'; ids=sorted(os.listdir(S+sh))
        if os.path.exists(c) and int((z:=np.load(c))['n'])==len(ids): t,k=z['t'],z['k']
        else:
            t=[];k=[]
            for i in ids:
                try: Q=gltf.read(S+sh+'/'+i)
                except Exception: continue                     # folder still being written, or an empty model
                for q in Q:
                    v=gltf.toprd(q['v'])[q['f']]; v[...,2]-=1.23; n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]); v=v[n[:,2]>.9*np.maximum(np.linalg.norm(n,axis=1),1e-9)]; t.append(v); k+=[i[11:13]]*len(v)
            t=np.concatenate(t) if t else np.zeros((0,3,3)); k=np.array(k,'U2'); np.savez(c,t=t,k=k,n=len(ids))
        if kinds: t=t[np.isin(k,kinds)]
        if len(t): o.append((sh,(t[...,0].min(),t[...,1].min(),t[...,0].max(),t[...,1].max()),t,shapely.STRtree(shapely.box(t[...,0].min(1),t[...,1].min(1),t[...,0].max(1),t[...,1].max(1)))))
    return o
def tops(t,tr,P):
    """heights of the upward faces under each point"""
    pi,ti=tr.query(shapely.points(P)); a,b,c=t[ti,0],t[ti,1],t[ti,2]; p=P[pi]; D_=(b[:,1]-c[:,1])*(a[:,0]-c[:,0])+(c[:,0]-b[:,0])*(a[:,1]-c[:,1]); D_=np.where(abs(D_)<1e-9,np.nan,D_)
    u=((b[:,1]-c[:,1])*(p[:,0]-c[:,0])+(c[:,0]-b[:,0])*(p[:,1]-c[:,1]))/D_; w=((c[:,1]-a[:,1])*(p[:,0]-c[:,0])+(a[:,0]-c[:,0])*(p[:,1]-c[:,1]))/D_; k=np.minimum(np.minimum(u,w),1-u-w)>=-1e-6; h=u*a[:,2]+w*b[:,2]+(1-u-w)*c[:,2]
    o=[[] for _ in P]
    for i,z in zip(pi[k],h[k]): o[i].append(float(z))
    return o
def path(s,C):
    """one height per sample (nan = none): least cost of steps above 3 % slope, gaps, and height among the candidates"""
    n=len(s); best=[]; back=[]
    for i in range(n):
        b=[];k=[]
        for z in C[i]:
            c0,k0=30.,None
            for j in range(i-1,max(-1,i-13),-1):
                for q,zq in enumerate(C[j]):
                    c=best[j][q]+3.*(i-j-1)+8.*max(0.,abs(z-zq)-.03*(s[i]-s[j])-.12)
                    if c<c0: c0,k0=c,(j,q)
            b.append(c0-6.+.15*(z-min(C[i]))); k.append(k0)
        best.append(b); back.append(k)
    z=np.full(n,np.nan); used=set()
    for c,i,q in sorted((best[i][q],i,q) for i in range(n) for q in range(len(C[i]))):    # best path first, then others where nothing is taken yet
        if i in used: continue
        w=[]; k=(i,q)
        while k is not None and k[0] not in used: w.append(k); k=back[k[0]][k[1]]
        if len(w)<12: continue
        for i_,q_ in w: z[i_]=C[i_][q_]
        used|=set(range(min(v[0] for v in w),max(v[0] for v in w)+1))
    # pieces that no track could reach from the longest one (canopies, footbridges, podiums) are dropped
    k=np.flatnonzero(np.isfinite(z)); G=np.split(k,np.flatnonzero((np.diff(k)>1)|(abs(np.diff(z[k]))>1.))+1) if len(k) else []; keep=[]
    for q in sorted(G,key=len,reverse=True):
        if all(abs(z[q[0]]-z[e])<.04*abs(s[q[0]]-s[e])+.6 and abs(z[q[-1]]-z[e])<.04*abs(s[q[-1]]-s[e])+.6 for e in keep) and len(q)>5: keep+=[q[0],q[-1]]
        else: z[q]=np.nan
    return z
def sample(P,TT,lo,hi):
    """candidates every 5 m under a track [n,2]; lo/hi: search band per vertex -> (s, lists)"""
    sv=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; s=np.arange(0,sv[-1],5.); C=[[] for _ in s]
    if len(s)<3: return s,C
    X=np.column_stack([np.interp(s,sv,P[:,i]) for i in(0,1)]); d=np.gradient(X,axis=0); d/=np.maximum(np.hypot(*d.T),1e-9)[:,None]; n=np.c_[-d[:,1],d[:,0]]; l_,h_=np.interp(s,sv,lo),np.interp(s,sv,hi)
    for _,b,t,tr in TT:
        i=np.flatnonzero((X[:,0]>b[0])&(X[:,0]<b[2])&(X[:,1]>b[1])&(X[:,1]<b[3]))
        if not len(i): continue
        for sh in(0.,-1.6,1.6):                                # a track mapped onto the parapet reads the deck right beside it
            i=np.array([j for j in i if sh==0 or not C[j]],int)
            if not len(i): break
            W=[tops(t,tr,X[i]+n[i]*(sh+o)) for o in(-.9,0.,.9)]
            for j,(a,m,c) in zip(i,zip(*W)):
                for z in m:                                    # the same surface under both rails
                    q=[min([v for v in w if abs(v-z)<.35],key=lambda v:abs(v-z),default=None) for w in(a,c)]
                    if None not in q and l_[j]<z<h_[j]: C[j].append(float(np.median([z,*q])))
    return s,[sorted(set(np.round(c,2))) for c in C]
REACH={'subway':.033,'rail':.025,'light_rail':.05}              # steepest way from a platform to a track bed that is believed
def follow(P,TT,lo,hi,plat=(),gr=.033):
    """plat: known platforms [(s0, s1, rail z)]; they decide which of several decks above each other belongs to the track"""
    s,C=sample(P,TT,lo,hi)
    for s0,s1,z0 in plat: C=[[z for z in c if abs(z+RAIL-z0)<=gr*max(s0-t-10,t-s1-10,0)+.6] for t,c in zip(s,C)]
    return s,path(s,C) if len(s)>=12 else np.full(len(s),np.nan)
def grounded(s,z,gr,br):
    """covers above a track at grade do not count: a connected piece needs 40 m on a mapped bridge or within 3 m of the ground"""
    k=np.flatnonzero(np.isfinite(z)); z=z.copy()
    if not len(k): return z
    for q in np.split(k,np.flatnonzero((np.diff(k)>4)|(abs(np.diff(z[k]))>.05*np.diff(s[k])+.6))+1):
        if (br[q]|(abs(z[q]-gr[q])<3)).sum()<8: z[q]=np.nan
    return z
inb=lambda P,TT:any(((P[:,0]>b[0])&(P[:,0]<b[2])&(P[:,1]>b[1])&(P[:,1]<b[3])).any() for _,b,_,_ in TT)
def main():
    from zsolve import ground,Raster; g=pickle.load(open(R+'geom.pkl','rb')); TT=tiles(DECK); dem=Raster('dem_30.tif'); lc=Raster('landcover_10.tif'); out=[]; tot=0; import hk; PL=collections.defaultdict(list)
    for h in override(g['hk']): q=sorted(hk.proj(g['pos'][h['chain']],h['tce'][[0,-1]])[:,0]); PL[h['chain']].append((q[0],q[1],h['z']))
    for c,P in enumerate(g['pos']):
        if g['kind'][c] not in('rail','subway','light_rail') or not inb(P,TT): continue
        gr=ground(P[:,0],P[:,1],dem,lc)[0]; s,z=follow(P,TT,gr-6,gr+32,PL[c],REACH[g['kind'][c]])
        ch=g['chains'][c]; tg=[g['ways'][g['ew'][(min(q,v),max(q,v))]][2] for q,v in zip(ch,ch[1:])]; tu=np.array([t.get('tunnel','no') not in('no','building_passage') for t in tg]); sv=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]
        e=np.clip(np.searchsorted(sv,s,side='right')-1,0,len(tu)-1); br=np.array([t.get('bridge','no')!='no' for t in tg]); z[tu[e]]=np.nan; z=grounded(s,z,np.interp(s,sv,gr),br[e]); k=np.isfinite(z)                    # what lies above a tunnel is another line's deck
        if k.any(): out.append((c,s[k],z[k])); tot+=int(k.sum())*5
    pickle.dump(out,open(R+'tiledeck.pkl','wb'),4); print('  trackbed in official tiles: chains',len(out),'length %.1f km'%(tot/1000))
def compare(f=D+'rail_phys.npy',js=D+'rail.json'):
    J=json.load(open(js)); V=np.load(f,mmap_mode='r'); TA=np.load(f.replace('phys.npy','phys_attr.npy'),mmap_mode='r'); TT=tiles(DECK); S=[(shapely.LineString(p['edge']),s['zh']) for s in J['stations'] for l in s['lines'] for p in l['platforms'] if p.get('edge')]; tr=shapely.STRtree([q[0] for q in S]); Q=collections.defaultdict(list)
    for o in J['phys']:
        X=np.asarray(V[o['v0']:o['v0']+o['nv']],float)
        if o['kind']!='main' or not o['lines'] or not inb(X,TT): continue
        s,z=follow(X[:,:2],TT,X[:,3]-6,X[:,3]+32); sv=np.r_[0,np.cumsum(np.hypot(*np.diff(X[:,:2],axis=0).T))]; st=np.asarray(TA[o['v0']:o['v0']+o['nv'],0])[np.clip(np.searchsorted(sv,s,side='right')-1,0,len(sv)-2)]; z=np.where(st==1,np.nan,z); z=grounded(s,z,np.interp(s,sv,X[:,3]),np.isin(st,(2,4)))
        for i in range(0,len(s),4):
            if np.isfinite(z[i]):
                p=[np.interp(s[i],sv,X[:,k]) for k in(0,1,2)]; n=tr.query(shapely.Point(p[:2]),predicate='dwithin',distance=2.6); Q[(o['lines'][0],S[n[0]][1] if len(n) else 'between stations')].append(p[2]-z[i]-RAIL)
    for l in sorted({k[0] for k in Q}): Q[(l,'all')]=sum((v for k,v in Q.items() if k[0]==l),[])
    for (l,w),v in sorted(Q.items()): print('%-4s %-18s n %4d  track minus tile rail level: 5 %% %6.2f  median %6.2f  95 %% %6.2f'%(l,w,len(v),*np.percentile(v,[5,50,95])))
def roads(TT):
    """function: is there a carriageway on the ground within 6 m of these points"""
    IT=np.load(D+'ln_items.npy',mmap_mode='r'); V=np.load(D+'ln_verts.npy',mmap_mode='r'); cl=np.asarray(IT['cls']); r=np.flatnonzero((cl>=1)&(cl<=7)&((np.asarray(IT['flags'])&3)==0)); a=V[np.asarray(IT['v0'])[r].astype(int)]; k=np.zeros(len(r),bool)
    for _,b,_,_ in TT: k|=(a[:,0]>b[0]-300)&(a[:,0]<b[2]+300)&(a[:,1]>b[1]-300)&(a[:,1]<b[3]+300)
    tr=shapely.STRtree([shapely.LineString(V[int(IT['v0'][i]):int(IT['v0'][i])+int(IT['nv'][i]),:2]) for i in r[k]])
    def f(X): o=np.zeros(len(X),bool); o[tr.query(shapely.points(X),predicate='dwithin',distance=6.)[0]]=True; return o
    return f
def levels(quiet=False):
    """indoor-map level against the trackbed at every surveyed platform in any city tile -> data/raw/rail/tilelevels.json; use=true: the bed replaces the indoor level
    (median difference over 0.5 m, tracks of one level within 0.3 m of each other, bed under 70 % of the platform, running on for 100 m on both sides (or to the end of the track) without step, under 3 % gradient, girder 1.9 m deep at least 5 m above every carriageway below)"""
    from zsolve import ground,Raster; g=pickle.load(open(R+'geom.pkl','rb')); TT=tiles(DECK); TA=tiles(); RT=roads(TT); dem=Raster('dem_30.tif'); lc=Raster('landcover_10.tif'); T=[]; slug={}
    for s in json.load(open(D+'hk_station_levels.json'))['stations']:
        for l in s['lines']: slug.setdefault((l,s['zh']),s['slug'])
    import hk
    for h in g['hk']:
        c=h['chain']; P=g['pos'][c]
        if not inb(h['tce'],TT): continue
        zi=h.get('z_indoor',h['z']); gr=ground(P[:,0],P[:,1],dem,lc)[0]; sv=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; s0,s1=sorted(hk.proj(P,h['tce'][[0,-1]])[:,0]); k=(sv>s0-400)&(sv<s1+400)
        if k.sum()<3 or zi<np.interp((s0+s1)/2,sv,gr)-4: continue                     # underground
        o=sv[k][0]; s,C=sample(P[k],TT,np.minimum(gr[k],zi)-5,np.maximum(gr[k],zi)+7); z=path(s,C) if len(s)>=12 else np.full(len(s),np.nan); s=s+o; f=np.isfinite(z); on=(s>=s0)&(s<=s1)
        q=dict(line=h['line'],slug=h['slug'],platform=h['no'],node=h['node'],rail_indoor=round(float(zi),2),cover=round(float(f[on].mean()) if on.any() else 0,2))
        if (f&on).sum()>5:
            zz=np.interp(s,s[f],z[f]); sm=np.convolve(np.pad(zz,5,'edge'),np.ones(11)/11,'valid'); near=f&(s>s0-150)&(s<s1+150); gx=[abs(sm[j+10]-sm[j])/50 for j in range(len(s)-10) if near[j] and near[j+10]]; zb=float(np.median(z[f&on])); q.update(rail_tile=round(zb+RAIL,2),diff=round(zb+RAIL-float(zi),2),bed_5_95=np.round(np.percentile(z[f&on],[5,95]),2).tolist(),grade=round(float(max(gx,default=9)),4),step=round(float(np.max(abs(np.diff(z[near])),initial=0)),2),before=int((f&(s<s0)&(s>s0-150)).sum()*5),after=int((f&(s>s1)&(s<s1+150)).sum()*5),clear=round(float(np.min((z-1.9-np.interp(s,sv,gr))[near&(z-np.interp(s,sv,gr)>3)&RT(np.column_stack([np.interp(s,sv,P[:,v]) for v in(0,1)]))],initial=99)),1))
            # platform floor in the tile: a face 0.8-1.7 m above the bed, 1 m and 2 m inside the edge
            E=np.asarray(h['edge']); X=np.asarray(h['tce']); m=shapely.LineString(E); u=np.array([np.array(m.interpolate(t,normalized=True).coords[0]) for t in np.linspace(.1,.9,25)]); w=np.array([np.array(shapely.LineString(X).interpolate(shapely.LineString(X).project(shapely.Point(v))).coords[0]) for v in u]); n=(u-w)/np.maximum(np.hypot(*(u-w).T),.1)[:,None]; pf=[]
            for _,b,t,tr in TA:
                if ((u[:,0]>b[0])&(u[:,0]<b[2])&(u[:,1]>b[1])&(u[:,1]<b[3])).any():
                    for a_,b_ in zip(tops(t,tr,u+n),tops(t,tr,u+2*n)): pf+=[v for v in a_ if .8<v-zb<1.7 and any(abs(v-y)<.15 for y in b_)][:1]
            q['floor_seen']=[len(pf),round(float(np.median(pf)),2)] if len(pf)>=10 else None
            q['ok']=bool(q['cover']>=.7 and q['before']>=min(100,s0-15) and q['after']>=min(100,sv[-1]-s1-15) and q['grade']<.03 and q['step']<.6 and q['clear']>=5)
        T.append(q)
    by=collections.defaultdict(list)
    for q in T: by[(q['slug'],round(q['rail_indoor'],1))].append(q)
    for k,v in by.items():                                                      # one level of a station changes as a whole and to one value, or not at all
        u=[q for q in v if 'diff' in q]; rt=[q['rail_tile'] for q in u]; d=float(np.median([q['diff'] for q in u])) if u else 0.
        ok=len(u)>=.5*len(v) and all(q['ok'] for q in u) and abs(d)>.5 and max(rt)-min(rt)<.3; z=round(float(np.median(rt)),2) if ok else None
        fl=[q['floor_seen'][1]-q['rail_tile'] for q in u if q.get('floor_seen')]; seen=ok and bool(fl) and .85<np.median(fl)<1.35
        for q in v: q['rail_new']=z; q['floor_new']=round(z+(float(np.median(fl)) if seen else 1.1),2) if ok else None; q['floor_measured']=bool(seen)
        for q in v: q['clear']=None if q.get('clear')==99 else q.get('clear')
    json.dump(T,open(R+'tilelevels.json','w'),indent=0)
    if not quiet:
        for q in T: print(' ',q)
def override(H):
    """apply tilelevels.json to the platforms of geom.pkl (z rail, zp floor); indoor values stay in z_indoor, zp_indoor"""
    import os
    if not os.path.exists(R+'tilelevels.json'): return H
    N={(q['slug'],q['line'],round(q['rail_indoor'],1)):q for q in json.load(open(R+'tilelevels.json')) if q.get('rail_new') is not None}
    for h in H:
        q=N.get((h['slug'],h['line'],round(h.get('z_indoor',h['z']),1)))
        if q and 'z_indoor' not in h: h['z_indoor'],h['zp_indoor']=h['z'],h['zp']; h['z']=q['rail_new']; h['zp']=h['z']+h['zp_indoor']-h['z_indoor']; h['zp']=q.get('floor_new') or h['zp']; h['fq']=0 if q.get('floor_measured') else 1; h['fsrc']='platform surface of the official 3D structure model (LandsD)' if q.get('floor_measured') else 'derived from the trackbed of the official 3D structure model (LandsD)'
    return H
if __name__=='__main__':
  if sys.argv[1:2]==['levels']: levels()
  else: compare(*sys.argv[2:]) if sys.argv[1:2]==['compare'] else main()
