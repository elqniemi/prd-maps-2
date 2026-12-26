"""Height estimates for Macau with the corrected levels as tags (needs the first bld_macau.npy); compares model, satellite and neighbour median. The retrained model is used for Macau rows only."""
import sys,glob,os; sys.path[:0]=['/home/user/prd-atlas/src/buildings','/home/user/prd-atlas/src/common']; import numpy as np,json,pyarrow as pa,pyarrow.parquet as pq,lightgbm as lgb; from scipy.spatial import cKDTree; import model as M
S='/home/user/prd-atlas/data/raw/buildings/macau_'; A='/home/user/prd-atlas/data/'; O=np.load(A+'derived/bld_macau.npy'); f=pq.ParquetFile(A+'derived/bld_ids.parquet'); oid=f.read(columns=['oid'])['oid'].take(O['row'].astype(int)).to_pylist(); pos={o:i for i,o in enumerate(oid)}
F=[];B=[];ix=[]
for p in sorted(glob.glob(M.R+'feat/f_*.parquet')):
    o=pq.read_table(p.replace('feat/f_','blk/ov_'),columns=['oid'])['oid'].to_pylist(); j=[a for a,q in enumerate(o) if q in pos]
    if j: F.append(pq.read_table(p).take(j)); B.append(pq.read_table(p.replace('feat/f_','blk/ov_'),columns=['oid','height','num_floors','class','osm']).take(j)); ix+=[pos[o[a]] for a in j]
F=pa.concat_tables(F); B=pa.concat_tables(B); ix=np.array(ix); O=O[ix]; print('rows with features',len(ix),'of',len(oid),flush=True); x,y=F['x'].to_numpy().astype(float),F['y'].to_numpy().astype(float); ar=F['area'].to_numpy().astype(float)
att=np.load(A+'derived/bld_attr.npy',mmap_mode='r'); fl=np.where(att['floors_src'][O['row'].astype(int)]==1,att['floors'][O['row'].astype(int)],0).astype(float); T=cKDTree(np.column_stack([x,y]))
def corr(z,yk):
    t=z[yk].copy(); d,j=T.query((np.column_stack([z['x'],z['y']]) if 'x' in z else z['C'][:,:2]),distance_upper_bound=.6); k=np.nonzero(np.isfinite(d))[0]; k=k[np.abs(t[k]-O['h_old'][j[k]])<.6]; g=O['limit'][j[k]]==0; t[k[g]]=O['h_new'][j[k[g]]]; keep=np.ones(len(t),bool); keep[k[~g]]=False; print('tags matched',len(k),'dropped',(~g).sum(),flush=True); return t,keep
z=dict(np.load(M.R+'tags.npz')); zt,zk=corr(z,'t'); mj=json.load(open(M.R+'height.json')); X=M.basef(F,B,np.zeros(len(x),bool)); gx=X[:,M.FT.index('gh_x')]; ty=M.typ(X[:,M.FT.index('area')],0,gx)
def pred(bst,t,k): K=M.Tags(z['x'][k],z['y'][k],t[k],z['gx'][k],z['ty'][k])(x,y,ty); return M.stretch(np.exp(bst.predict(np.hstack([X,K]),num_threads=1)),mj['a'],mj['b'])
old=lgb.Booster(model_file=M.R+'height.lgb'); al=np.ones(len(z['t']),bool); P=dict(table_model=pred(old,z['t'],al),old_model_new_tags=pred(old,zt,zk))
Z=dict(np.load(M.R+'train.npz')); Y2,Yk=corr(Z,'Y'); C=Z['C']; H=Z['H']; g_=Z['X'][:,M.FT.index('gh_x')]; ok=np.isfinite(g_); t_=M.typ(Z['X'][:,M.FT.index('area')],0,g_)
if os.path.exists(S+'new.lgb'): new=lgb.Booster(model_file=S+'new.lgb')
else:
    s=ok&Yk; cell=(C[:,0]//2000).astype(int)*1000+(C[:,1]//2000).astype(int); fo=(np.abs(cell*2654435761)%5).astype(int); K1=M.Tags(C[s,0],C[s,1],Y2[s],g_[s],t_[s])(C[:,0],C[:,1],t_); K2=np.zeros_like(K1)
    for q in range(5): te=fo==q; tr=s&~te; K2[te]=M.Tags(C[tr,0],C[tr,1],Y2[tr],g_[tr],t_[tr])(C[te,0],C[te,1],t_[te])
    k=Yk; W=np.where(H,.3,1.)[k]; ly=np.log(np.maximum(Y2,2))[k]; new=lgb.train(M.P,lgb.Dataset(np.vstack([np.hstack([Z['X'],K1])[k],np.hstack([Z['X'],K2])[k]]),np.r_[ly,ly],weight=np.r_[W,W]),330); new.save_model(S+'new.lgb'); print('retrained',flush=True)
P['new_model_new_tags']=pred(new,zt,zk); P['satellite']=gx; good=O['limit']==0; nb=np.full(len(x),np.nan); cnt=np.zeros(len(x),int)
G=np.nonzero(good)[0]; TG=cKDTree(np.column_stack([x,y])[G])
for i,q in enumerate(TG.query_ball_point(np.column_stack([x,y]),100)):
    q=G[q]; q=q[(q!=i)&(ar[q]>ar[i]/2)&(ar[q]<ar[i]*2)]; cnt[i]=len(q)
    if len(q)>=3: nb[i]=np.median(O['h_new'][q])
P['neighbours']=nb; gr=np.exp(.5*(np.log(np.maximum(nb,3))+np.log(P['old_model_new_tags']))); P['mean_of_both']=gr
np.savez(S+'est.npz',ix=ix,x=x,y=y,ar=ar,fl=fl,cnt=cnt,**P)
def tab(nm,m,tr):
    com=m&np.all([np.isfinite(v) for v in P.values()],0); print(nm,'n',com.sum()); 
    for k,v in P.items(): e=v[com]-tr[com]; print('   %-20s mean abs %.1f median abs %.1f bias %.1f | up to 7 floors/25 m %.1f'%(k,np.abs(e).mean(),np.median(np.abs(e)),np.median(e),np.abs(e)[tr[com]<=25].mean()))
tab('known floors, 3.0*fl+1.5',(fl>0),fl*3+1.5); tab('known floors, footprint <1000',(fl>0)&(ar<1000),fl*3+1.5); tab('corrected level, flat land (<5 m)',good&(O['ground']<5)&(fl==0),O['h_new'].astype(float)); tab('corrected level, hills (>=10 m)',good&(O['ground']>=10)&(fl==0),O['h_new'].astype(float))
l=O['limit']==2; print('limit rows',l.sum(),'with neighbours',np.isfinite(nb[l]).sum(),'satellite',np.isfinite(gx[l]).sum()); [print('   ',k,np.nanquantile(v[l],(.1,.5,.9)).round(1)) for k,v in P.items()]
s=(O['h_new']<5)&(ar>150)&(O['limit']!=1); print('below 5 m and over 150 m2',s.sum(),'neighbour median >=10',(s&(nb>=10)).sum(),'>=8',(s&(nb>=8)).sum(),'not limited',(s&~l).sum(),(s&~l&(nb>=10)).sum())
