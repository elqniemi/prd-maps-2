"""tiles touched by the rows of data/derived/bld_hidden.npy : hidden_tiles.py [LIST.npy OUT.json], default data/derived/bld_hidden.npy -> bld_hidden_tiles.json {grid: {own: {row_col:[building rows]}, shadow: [row_col ...]}}; 'shadow' = further tiles within 1.5 heights around the outline. LIST may also be a plain table of row numbers (bld_hide.npy): then the overview counts only rows over 1,000 m2 (area from the .parquet beside it) and the key "city" says for each city tile which sheets show it"""
import sys,json,numpy as np,rasterio
A='/home/user/prd-atlas/'; L,OUT=sys.argv[1:3] if len(sys.argv)>2 else(A+'data/derived/bld_hidden.npy',A+'data/derived/bld_hidden_tiles.json'); H=np.load(L); I=np.load(A+'data/staging_edge/bld_items.npy',mmap_mode='r'); G=json.load(open(A+'src/carto/products/tiles.json')); z=rasterio.open(A+'data/derived/dem_30.tif'); a,b=np.radians(12),np.radians(55); out={}; plain=H.dtype.names is None
if plain:
    import pyarrow.parquet as pq; r=H; H=np.zeros(len(r),[('row','i8'),('h_old','f4'),('h_new','f4')]); H['row']=r; T=pq.read_table(L[:-3]+'parquet'); assert T['row'].to_pylist()==r.tolist(); H['h_old']=T['h'].to_numpy(); area=T['area'].to_numpy()
B=np.array([[float(I[c][r]) for c in('x0','y0','x1','y1')] for r in H['row']]); m=np.column_stack([(B[:,0]+B[:,2])/2,(B[:,1]+B[:,3])/2]); Z=np.nan_to_num(np.array([float(q[0]) for q in z.sample(m)])); Z=np.where(Z<-50,0,Z); top=np.maximum(H['h_old'],H['h_new'])
def rng(pad,s):
    x0,y0,x1,y1=(B+np.array([-1,-1,1,1])*pad[:,None]).T; U=[];V=[]
    for x in(x0,x1):
        for y in(y0,y1):
            for h in(0*top,top): U.append((x*np.cos(a)-y*np.sin(a)+157286.4)/s); V.append((104857.6-((x*np.sin(a)+y*np.cos(a))*np.sin(b)+(Z+h)*np.cos(b)))/s)
    return [np.floor(f(q,0)).astype(int) for q in(V,U) for f in(np.min,np.max)]
for n,g in G['grids'].items():
    s=G['tile_px']*g['m_per_px']; run={(r,c) for r,c0,c1 in g['runs'] for c in range(c0,c1+1)}; own={}; sh=set()
    for pad,own_ in((0*top,1),(1.5*top,0)):
        for i,(r0,r1,c0,c1) in enumerate(zip(*rng(pad,s))):
            if plain and n=='overview' and area[i]<=1000: continue
            for t in((r,c) for r in range(r0,r1+1) for c in range(c0,c1+1)):
                if t in run: own.setdefault(f'{t[0]}_{t[1]}',[]).append(int(H['row'][i])) if own_ else sh.add(f'{t[0]}_{t[1]}')
    k=lambda t:tuple(map(int,t.split('_'))); out[n]=dict(own={t:own[t] for t in sorted(own,key=k)},shadow=sorted(sh-set(own),key=k)); u={r for v in own.values() for r in v}; print(n,'rows',len(u),'tiles',len(own),'+ shadow',len(sh-set(own)), out[n] if not plain and n in('guangzhou','foshan','shenzhen','hk-harbour') else '')
if plain:
    ct={}; [ct.setdefault(t,[]).append(n) for n in G['grids'] if n not in('overview','wall','wall_far') for t in [*out[n]['own'],*out[n]['shadow']]]; out['city']={t:ct[t] for t in sorted(ct,key=k)}; print('different city tiles',len(ct),'with outlines',len({t for n in out if n not in('overview','wall','wall_far','city') for t in out[n]['own']}))
json.dump(out,open(OUT,'w'))
