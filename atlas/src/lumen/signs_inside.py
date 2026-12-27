"""signs_inside.py: which names of signs.parquet belong to shops inside a building and so have no sign on the street. Writes data/derived/signs_inside.npy, one reason per name:
0 may hang outside, 1 mapped on an upper or lower level or as indoor, 2 inside a shopping centre or department store, 3 more than 5 m from every outside wall of its building,
4 its sign would hang on the wall of a shopping centre or department store.
Names of whole buildings (hotels, centres, mapped as an area) are not touched. Needs data/derived/noshop.parquet (noshop.py). Run: python3 src/lumen/signs_inside.py"""
import sys,json,re,numpy as np,shapely,pyarrow.parquet as pq,pandas as pd
A='/home/user/prd-atlas/'; D=A+'data/derived/'; R=A+'data/raw/lumen/'; sys.path.insert(0,A+'src/common'); from proj import ll2xy
def level(t):
    """True = has a door on the ground or the first level, False = only elsewhere, None = not said"""
    v=str(t.get('level') or t.get('addr:floor') or '')
    if t.get('indoor') in('yes','room','area'): return False
    if not v: return None
    o=[]
    for a in re.split(r'[;,\s]+',v):
        a=a.strip().upper().removesuffix('/F')
        if a in('G','GF','UG','LG','UG/F'): return True
        m=re.fullmatch(r'(-?\d+(?:\.\d+)?)(?:-(-?\d+))?',a)
        if m: o+=[float(m[1])]+([float(m[2])] if m[2] else [])
    return any(0<=a<=1 for a in o) if o else None
def main():
    N=pq.read_table(D+'signs.parquet').to_pandas(); ix={s:i for i,s in enumerate(N['src'])}; w=np.zeros(len(N),'u1'); xy=np.full((len(N),2),np.nan)
    for p in pq.read_table(R+'osm_poi.parquet').to_pylist():
        i=ix.get('osm:'+str(p['id'])); 
        if i is None: i=ix.get(f"osm:{p['t']}{p['id']}")
        if i is None: continue
        xy[i]=[float(v) for v in ll2xy(p['lon'],p['lat'])]; t=p['tags']; t=json.loads(t) if isinstance(t,str) else dict(t or {}); w[i]=1 if level(t) is False else 0
    T=pq.read_table(R+'places.parquet',columns=['id','geometry']); c=shapely.get_coordinates(shapely.from_wkb(T['geometry'].to_pylist())); x,y=ll2xy(c[:,0],c[:,1])
    for k,s in enumerate(T['id'].to_pylist()):
        i=ix.get('ov:'+s)
        if i is not None: xy[i]=x[k],y[k]
    ok=np.isfinite(xy[:,0]); print('names',len(N),'with a point',ok.sum(),'level or indoor',(w==1).sum())
    whole=N['src'].str.match(r'osm:[wr]').values|np.isin(N['group'].values,(5,6)); free=ok&~whole&(w==0); i=np.nonzero(free)[0]; P=shapely.points(xy[i])
    M=pd.read_parquet(D+'noshop.parquet'); M=M[M['why']=='mall']; g=shapely.make_valid(shapely.from_wkb(M['wkb'].values)); a,_=shapely.STRtree(g).query(P,predicate='within'); w[i[np.unique(a)]]=2; print('malls',len(g),'names inside',(w==2).sum())
    I=np.load(D+'bld_items.npy',mmap_mode='r'); RR=np.load(D+'bld_rings.npy',mmap_mode='r'); VV=np.load(D+'bld_verts.npy',mmap_mode='r'); bx=np.stack([np.asarray(I[k]) for k in('x0','y0','x1','y1')],1); B=shapely.STRtree(P); area=(bx[:,2]-bx[:,0])*(bx[:,3]-bx[:,1]); big=np.nonzero(area>150)[0]; n=0
    qx=shapely.box(*bx[big].T); a,b=B.query(qx,predicate='intersects') if len(big) else (np.zeros(0,int),)*2
    o=np.argsort(a,kind='stable'); a,b=a[o],b[o]; st=np.r_[0,np.nonzero(np.diff(a))[0]+1,len(a)]
    for s,e in zip(st[:-1],st[1:]):
        if e<=s: continue
        k=big[a[s]]; r0=int(I['ring0'][k]); v0,nv=(int(q) for q in RR[r0]); v=np.asarray(VV[v0:v0+nv],float)
        if len(v)<3: continue
        p=shapely.Polygon(v); pt=P[b[s:e]]; j=b[s:e][shapely.contains(p,pt)&(shapely.distance(p.exterior,pt)>5.)]; j=j[w[i[j]]==0]; w[i[j]]=3; n+=len(j)
    # the building that carries the sign is itself a shopping centre or department store: its shops have no sign of their own outside
    sg=np.load(D+'signs.npy',mmap_mode='r'); tb=np.asarray(sg['tid']); bb=np.asarray(sg['bld']); k=np.nonzero((tb>=0)&(bb>=0))[0]; k=k[~whole[tb[k]]&(w[tb[k]]==0)]; u=np.unique(bb[k]); u=u[u<len(bx)]; a,b=shapely.STRtree(g).query(shapely.box(*bx[u].T),predicate='intersects'); m=set()
    for i_,j_ in zip(a,b):
        v0,nv=(int(q) for q in RR[int(I['ring0'][u[i_]])]); v=np.asarray(VV[v0:v0+nv],float)
        if len(v)>2: p=shapely.make_valid(shapely.Polygon(v)); (p.intersection(g[j_]).area>.5*p.area) and m.add(int(u[i_]))
    z=np.unique(tb[k[np.isin(bb[k],list(m))]]); w[z]=4; print('signs on the walls of',len(m),'malls and stores',len(z))
    np.save(D+'signs_inside.npy',w); print('deep inside a building',n,'| kept outside',int((w==0).sum()),'of',len(w))
if __name__=='__main__': main()
