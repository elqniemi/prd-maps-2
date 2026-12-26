"""Second step for Macau: estimated heights (q 2, 3) again with the model trained on corrected levels (macau_est.py -> raw/buildings/macau_new.lgb).
macau_q2.py -> data/derived/bld_macau_est.npy (fields as bld_macau.npy; limit 5 new estimate, 6 same but below an older cap; only downwards) and bld_items.npy.macau; then macau.py swap BACKUPDIR bld_macau_est.npy"""
import sys,glob; sys.path[:0]=['/home/user/prd-atlas/src/buildings','/home/user/prd-atlas/src/common']; import numpy as np,json,rasterio,collections,pyarrow as pa,pyarrow.parquet as pq,lightgbm as lgb; from scipy.spatial import cKDTree; import model as M; from proj import ll2xy,xy2ll
A='/home/user/prd-atlas/data/'; O=np.load(A+'derived/bld_macau.npy'); I,R,V,T=[np.load(A+f'derived/bld_{k}.npy',mmap_mode='r') for k in('items','rings','verts','attr')]; reg=rasterio.open(A+'derived/region_30.tif'); dem=rasterio.open(A+'derived/dem_10.tif'); x0,y0=map(float,ll2xy(113.50,22.09)); x1,y1=map(float,ll2xy(113.63,22.24))
cx,cy=(I['x0']+I['x1'])/2,(I['y0']+I['y1'])/2; k=np.nonzero((cx>x0)&(cx<x1)&(cy>y0)&(cy<y1))[0]; r=np.array([v[0] for v in reg.sample(np.column_stack([cx[k],cy[k]]))]); f=pq.ParquetFile(A+'derived/bld_ids.parquet').read(columns=['oid','h_source']); mac=k[r==2]; oid=f['oid'].take(mac).to_pylist(); hs=np.array(f['h_source'].take(mac).to_pylist(),object); del f
s=(I['q'][mac]>=2)&(I['lm'][mac]==0)&(I['h0'][mac]==0)&(I['h'][mac]>0)&np.isin(hs,['gba+model','model (no gba)']); want={o:int(i) for o,i,u in zip(oid,mac,s) if u and o}; print('estimated rows',s.sum(),'with id',len(want),collections.Counter(hs[s]),'other q2+',collections.Counter(hs[(I['q'][mac]>=2)&~s]),flush=True)
z=dict(np.load(M.R+'tags.npz')); bx=np.column_stack([cx[O['row'].astype(int)],cy[O['row'].astype(int)]]); e=np.load('/tmp/prd/est.npz') if 0 else None
F=[];B=[]; tg=[]; allm={o:int(i) for o,i in zip(oid,mac) if o}; pos={int(q):n for n,q in enumerate(O['row'])}
for p in sorted(glob.glob(M.R+'feat/f_*.parquet')):
    oo=pq.read_table(p.replace('feat/f_','blk/ov_'),columns=['oid'])['oid'].to_pylist(); m=np.array([allm.get(o,-1) for o in oo]); j=np.nonzero(m>=0)[0]
    if not len(j): continue
    ft=pq.read_table(p).take(j); F.append(ft); B.append(pq.read_table(p.replace('feat/f_','blk/ov_'),columns=['oid','height','num_floors','class','osm']).take(j)); tg.append(m[j])
F=pa.concat_tables(F); B=pa.concat_tables(B); rw=np.concatenate(tg); x,y=F['x'].to_numpy().astype(float),F['y'].to_numpy().astype(float); od=B['oid'].to_pylist()
W=cKDTree(np.column_stack([x,y])); d,j=W.query(np.column_stack([z['x'],z['y']]),distance_upper_bound=.6); t=z['t'].copy(); keep=np.ones(len(t),bool); n=0
for a in np.nonzero(np.isfinite(d))[0]:
    n_=pos.get(int(rw[j[a]]))
    if n_ is None or abs(t[a]-O['h_old'][n_])>.6: continue
    if O['limit'][n_]<2: t[a]=O['h_new'][n_]; n+=1
    else: keep[a]=False
print('tags corrected',n,'dropped',(~keep).sum(),flush=True)
c=np.array([o in want for o in od]); F,B,rw=F.filter(pa.array(c)),B.filter(pa.array(c)),np.array([want[o] for o,u in zip(od,c) if u]); x,y=x[c],y[c]; X=M.basef(F,B,np.zeros(len(x),bool)); ty=M.typ(X[:,M.FT.index('area')],0,X[:,M.FT.index('gh_x')]); mj=json.load(open(M.R+'height.json'))
def pr(b,t,k): K=M.Tags(z['x'][k],z['y'][k],t[k],z['gx'][k],z['ty'][k])(x,y,ty); return M.stretch(np.exp(b.predict(np.hstack([X,K]),num_threads=2)),mj['a'],mj['b'])
old=pr(lgb.Booster(model_file=M.R+'height.lgb'),z['t'],np.ones(len(t),bool)); new=pr(lgb.Booster(model_file=M.R+'macau_new.lgb'),t,keep); h=I['h'][rw].astype(float); fix=T['fix'][rw]; plain=np.abs(h-old)<.11; print('rows',len(rw),'table = model',plain.sum(),'others by fix',collections.Counter(fix[~plain].tolist()),'median table-model there',np.median((h-old)[~plain]).round(2) if (~plain).any() else '')
N=np.minimum(h,np.maximum(new,2.5)); u=np.argsort(rw); L=np.zeros(len(rw),O.dtype); L['row'],L['h_old'],L['h0_old'],L['h_new'],L['ground'],L['limit']=rw[u],I['h'][rw[u]],I['h0'][rw[u]],np.where(np.abs(N-h)<.05,h,np.round(N,1))[u],[max(float(v[0]),0) for v in dem.sample(np.column_stack([cx[rw[u]],cy[rw[u]]]))],np.where(plain,5,6)[u]; assert (L['h0_old']==0).all() and len(np.unique(rw))==len(rw) and not set(rw.tolist())&set(O['row'].tolist()); np.save(A+'derived/bld_macau_est.npy',L)
print('changed',(L['h_old']!=L['h_new']).sum(),'rising',(L['h_new']>L['h_old']+.05).sum(),'max rise',(L['h_new']-L['h_old']).max().round(1),'change 5/50/95%',np.quantile(L['h_new']-L['h_old'],(.05,.5,.95)).round(1),'old>150',(L['h_old']>150).sum(),'new>150',(L['h_new']>150).sum())
lon,lat=xy2ll(cx[mac],cy[mac]); est=dict(zip(L['row'].tolist(),L['h_new'].tolist())); ho=dict(zip(O['row'].tolist(),O['h_old'].tolist())); lim=dict(zip(O['row'].tolist(),O['limit'].tolist()))
for nm,b in {'old town':(113.533,113.546,22.188,22.200),'Taipa village':(113.5545,113.5600,22.1515,22.1560),'Coloane village':(113.5495,113.5530,22.1150,22.1195),'Iao Hon':(113.5485,113.5545,22.2080,22.2140)}.items():
    i=mac[(lon>b[0])&(lon<b[1])&(lat>b[2])&(lat<b[3])]; a=[v for v in i if int(v) in est]; m=[v for v in i if lim.get(int(v),9)==0]; g=[v for v in i if T['floors_src'][v]==1 and I['h'][v]>0]; q=lambda w:np.quantile(w,(.1,.5,.9)).round(1) if len(w) else '-'
    print(nm,'| estimates',len(a),q([float(I['h'][v]) for v in a]),'->',q([est[int(v)] for v in a]),'floors at 3 m',round(float(np.median([est[int(v)] for v in a]))/3,1) if a else '','| corrected mapped',len(m),q([float(I['h'][v]) for v in m]),'| mapped floors',len(g),q([float(T['floors'][v]) for v in g]))
for a in('derived','staging_edge'):
    p=A+a+'/bld_items.npy'; o=np.load(p); o['h'][L['row']]=L['h_new']; o['h0'][L['row']]=L['h0_new']; np.save(open(p+'.macau','wb'),o)
