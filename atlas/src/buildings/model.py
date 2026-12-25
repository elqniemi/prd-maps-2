"""Height model: monotone gradient boosting on GBA height + context + nearby tagged heights, trained on OSM-tagged (and thinned official HK) heights.
Validation: 5-fold spatial hold-out in 2 km cells (all tags of the cell's fold hidden, also as neighbours) and in-fill (only the building itself hidden)."""
import sys,glob,os,shapely,json,numpy as np,pyarrow as pa,pyarrow.parquet as pq,lightgbm as lgb
from scipy.spatial import cKDTree
A='/home/user/prd-atlas'; R=A+'/data/raw/buildings/'
BASE=['gh_w','gh_x','gcov','gvar','gba_a','nb_med','nb_p90','nb_max','d1','d12','nb_area','n60','n200','L','W','rect','comp','nv','holes','lu','est','lar','area','osm','res','off','ind','hk']; KN=['k_t','k_r','k_d','k_tu']; FT=BASE+KN
RES={'apartments','residential','house','detached','dormitory','terrace','semidetached_house','bungalow','villa','farm','hut','cabin'}; OFF={'office','commercial','hotel','retail'}; IND={'industrial','warehouse','factory','shed','hangar'}
def basef(F,B,hk):
    c=np.array(B['class'].to_pylist(),object); X=[]
    for f in BASE:
        v=B['osm'].to_numpy() if f=='osm' else np.isin(c,list(RES)) if f=='res' else np.isin(c,list(OFF)) if f=='off' else np.isin(c,list(IND)) if f=='ind' else hk if f=='hk' else F[f].to_numpy(zero_copy_only=False)
        X.append(np.asarray(v,'f4'))
    return np.column_stack(X)
def typ(ar,W,gx): return np.where((ar<330)&~(gx>35),0,np.where(np.nan_to_num(gx)>35,2,1))   # small low / large low / tall
class Tags:
    """nearby tagged heights: median height, median height/GBA ratio, distance – among the 9 nearest tags of the same type"""
    def __init__(s,x,y,t,gx,ty): s.k={}; [s.k.__setitem__(q,(cKDTree(np.column_stack([x[m],y[m]])),np.log(t[m]),np.log(t[m]/gx[m]))) for q in range(3) for m in [ty==q]]
    def __call__(s,x,y,ty,xself=True):
        O=np.full((len(x),4),np.nan,'f4')
        for q,(T,lt,lr) in s.k.items():
            i=np.nonzero(ty==q)[0]
            if not len(i) or T.n<12: continue
            d,j=T.query(np.column_stack([x[i],y[i]]),k=10,distance_upper_bound=4000); 
            if xself: d=np.where(d<0.5,np.inf,d)
            ok=np.isfinite(d); a=np.where(ok,np.append(lt,np.nan)[np.minimum(j,T.n)],np.nan); b=np.where(ok,np.append(lr,np.nan)[np.minimum(j,T.n)],np.nan); n=ok.sum(1); h=n>=3
            O[i[h],0]=np.nanmedian(a[h],1);O[i[h],1]=np.nanmedian(b[h],1);O[i[h],2]=np.nanmean(np.where(ok,d,np.nan)[h],1);O[i[h],3]=np.nanstd(a[h],1)
        return O
def tagh(B):
    h=B['height'].to_numpy(zero_copy_only=False).astype(float).copy(); f=B['num_floors'].to_numpy(zero_copy_only=False).astype(float).copy(); c=np.array(B['class'].to_pylist() if 'class' in B.schema.names else [None]*len(B),object)
    off=np.isin(c,list(OFF)); k=np.where(off,4.0,np.where(np.isin(c,list(IND)),4.5,3.2)); f[(f<=0)|(f>130)]=np.nan; h[(h<2)|(h>610)]=np.nan
    bad=np.isfinite(h)&np.isfinite(f)&((h<f*1.8)|((h>f*9)&(h>60))); h[bad]=np.nan   # height contradicting the floor count grossly = tagging slip
    return np.where(np.isfinite(h),h,f*k),np.where(np.isfinite(h),1,np.where(np.isfinite(f),2,0))
P=dict(objective='huber',alpha=0.2,learning_rate=0.08,num_leaves=31,min_data_in_leaf=40,feature_fraction=0.7,bagging_fraction=0.8,bagging_freq=1,lambda_l2=5,num_threads=1,verbose=-1,monotone_constraints=[1 if f in('gh_w','gh_x','k_t','k_r') else 0 for f in FT],categorical_feature=[FT.index('lu')])
def stretch(v,a,b): return np.where(v<25,v,np.exp(0.4*np.log(v)+0.6*np.log(np.interp(v,a,b))))
def collect():
    X=[];Y=[];H=[];C=[]; hk=pq.read_table(R+'hk.parquet'); hg=shapely.from_wkb(np.array(hk['geom'].to_pylist(),object)); hh=hk['h'].to_numpy(); hq=hk['q'].to_numpy(); ha=hk['area'].to_numpy(); k=(hq==0)&(ha>15); hg,hh,ha=hg[k],hh[k],ha[k]; ht=shapely.STRtree(hg); hb=shapely.total_bounds(hg); HB=shapely.from_wkb(open(R+'hkb.wkb','rb').read()); shapely.prepare(HB); rng=np.random.default_rng(1)
    for p in sorted(glob.glob(R+'feat/f_*.parquet')):
        F=pq.read_table(p); B=pq.read_table(p.replace('feat/f_','blk/ov_'),columns=['height','num_floors','class','osm','geom']); x=F['x'].to_numpy(); y=F['y'].to_numpy()
        t,s=tagh(B); hkh=np.full(len(t),np.nan); near=(x>hb[0])&(x<hb[2])&(y>hb[1])&(y<hb[3]); ix=np.nonzero(near)[0]; off=np.zeros(len(t),bool); ih=np.zeros(len(t),bool)
        if len(ix):
            ih[ix]=shapely.contains_xy(HB,x[ix],y[ix]); g=shapely.from_wkb(np.array(B['geom'].take(pa.array(ix)).to_pylist(),object)); i,j=ht.query(g,predicate='intersects'); ia=shapely.area(shapely.intersection(g[i],hg[j])); u=ia/(shapely.area(g[i])+ha[j]-ia); k=u>0.6; hkh[ix[i[k]]]=hh[j[k]]; off=np.isfinite(hkh)
        use=np.nonzero(np.isfinite(t)&~off&~ih|(off&(rng.random(len(t))<np.where(np.nan_to_num(hkh)>40,0.8,0.25))))[0]
        if not len(use): continue
        X.append(basef(F.take(pa.array(use)),B.take(pa.array(use)),ih[use])); Y.append(np.where(off,hkh,t)[use]); H.append(off[use]); C.append(np.column_stack([x[use],y[use],s[use]]))
    np.savez(R+'train.npz',X=np.concatenate(X),Y=np.concatenate(Y),H=np.concatenate(H),C=np.concatenate(C).astype(float))
def main():
    if 'collect' in sys.argv or not os.path.exists(R+'train.npz'): collect()
    z=np.load(R+'train.npz'); X,Y,H,C=z['X'],z['Y'],z['H'],z['C']; x,y=C[:,0],C[:,1]; gi=FT.index('gh_x'); gx=X[:,gi]; ty=typ(X[:,FT.index('area')],0,gx); ok=np.isfinite(gx)
    cell=(x//2000).astype(int)*1000+(y//2000).astype(int); fold=(np.abs(cell*2654435761)%5).astype(int); print('train',len(Y),'hk',H.sum(),flush=True)
    G=np.where(ok,gx,np.nan); K1=Tags(x[ok],y[ok],Y[ok],gx[ok],ty[ok])(x,y,ty); K2=np.zeros_like(K1)
    for f in range(5): te=fold==f; tr=ok&~te; K2[te]=Tags(x[tr],y[tr],Y[tr],gx[tr],ty[tr])(x[te],y[te],ty[te])
    A1,A2=np.hstack([X,K1]),np.hstack([X,K2]); ly=np.log(Y); W=np.where(H,0.3,1.0); m=~H; p1=np.zeros(len(Y));p2=np.zeros(len(Y))
    def fit(tr,n=300): return lgb.train(P,lgb.Dataset(np.vstack([A1[tr],A2[tr]]),np.r_[ly[tr],ly[tr]],weight=np.r_[W[tr],W[tr]]),n)
    for f in range(5): te=fold==f; M=fit(~te); p1[te]=np.exp(M.predict(A1[te])); p2[te]=np.exp(M.predict(A2[te]))
    q=np.linspace(0,1,400); a=np.quantile(p2[m],q); b=np.maximum.accumulate(np.quantile(Y[m],q)); r={}
    f2,f1=stretch(p2,a,b),stretch(p1,a,b); bins=[0,6,12,20,30,50,80,120,180,1000]
    for nm,M_ in(('mainland+Macau OSM tags',m),('Hong Kong official',H)):
        r[nm]=[]; print(nm); print('  class        n    GBA  model  final(spatial) final(infill) | bias GBA / spatial / infill')
        for lo,hi in list(zip(bins[:-1],bins[1:]))+[(0,1000)]:
            k=M_&(Y>=lo)&(Y<hi)&ok; e=lambda v:float(np.mean(np.abs(v[k]-Y[k]))); bi=lambda v:float(np.median(v[k]-Y[k])); row=[f'{lo}-{hi}',int(k.sum()),e(gx),e(p2),e(f2),e(f1),bi(gx),bi(f2),bi(f1)]; r[nm].append(row); print('  %-9s %6d %6.1f %6.1f %6.1f %6.1f | %6.1f %6.1f %6.1f'%tuple(row))
    kk=m&ok&(X[:,FT.index('n60')]>=9)&(X[:,FT.index('area')]<260); print('dense small mainland: truth/GBA/spatial/infill medians',np.median(Y[kk]).round(1),np.median(gx[kk]).round(1),np.median(f2[kk]).round(1),np.median(f1[kk]).round(1))
    M=fit(np.ones(len(Y),bool),330); M.save_model(R+'height.lgb'); mm=ok&m; np.savez(R+'tags.npz',x=x[ok],y=y[ok],t=Y[ok],gx=gx[ok],ty=ty[ok]); json.dump(dict(a=a.tolist(),b=b.tolist(),val=r,features=FT),open(R+'height.json','w'))
    im=M.feature_importance('gain'); print([(FT[i],round(float(im[i]/im.sum()),3)) for i in np.argsort(-im)[:16]])
def predict(F,B,hk):
    z=np.load(R+'tags.npz'); mj=json.load(open(R+'height.json')); X=basef(F,B,hk); gx=X[:,FT.index('gh_x')]; ty=typ(X[:,FT.index('area')],0,gx); K=Tags(z['x'],z['y'],z['t'],z['gx'],z['ty'])(F['x'].to_numpy().astype(float),F['y'].to_numpy().astype(float),ty)
    v=np.exp(lgb.Booster(model_file=R+'height.lgb').predict(np.hstack([X,K]),num_threads=1)); return stretch(v,mj['a'],mj['b'])
if __name__=='__main__': main()
