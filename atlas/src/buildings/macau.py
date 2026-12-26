"""Mapped heights of Macau are roof levels above the sea, all from one import: h = level - lowest terrain on the outline (dem_10).
macau.py build | swap BACKUPDIR [LIST].  build -> data/derived/bld_macau.npy (row, h_old, h0_old, h_new, h0_new, ground, limit 0 none / 1 floors x 2.6 m / 2 3 m / 3 estimate from neighbours / 4 estimate from the model) and bld_items.npy.macau beside both live tables; nothing else but h and h0 of these rows changes, and q = 2 for estimates (limit 3, 4). Models (lm > 0) and heights from floors stay."""
import sys,os,time; sys.path.insert(0,'/home/user/prd-atlas/src/common'); import numpy as np
A='/home/user/prd-atlas/data/'; L=A+'derived/bld_macau.npy'; F=[A+'derived/bld_items.npy',A+'staging_edge/bld_items.npy']; DT=[('row','<u4'),('h_old','<f4'),('h0_old','<f4'),('h_new','<f4'),('h0_new','<f4'),('ground','<f4'),('limit','u1')]
def rows():
    import rasterio,pyarrow.parquet as pq; from proj import ll2xy
    I,R,V,T=[np.load(A+f'derived/bld_{k}.npy',mmap_mode='r') for k in('items','rings','verts','attr')]; reg=rasterio.open(A+'derived/region_30.tif'); dem=rasterio.open(A+'derived/dem_10.tif'); x0,y0=map(float,ll2xy(113.50,22.09)); x1,y1=map(float,ll2xy(113.63,22.24))
    cx,cy=(I['x0']+I['x1'])/2,(I['y0']+I['y1'])/2; k=np.nonzero((cx>x0)&(cx<x1)&(cy>y0)&(cy<y1))[0]; r=np.array([v[0] for v in reg.sample(np.column_stack([cx[k],cy[k]]))]); hs=np.array(pq.ParquetFile(A+'derived/bld_ids.parquet').read(columns=['h_source'])['h_source'].take(k).to_pylist(),object)
    k=k[(r==2)&(hs=='osm height')&(I['lm'][k]==0)&(I['h'][k]>0)]; O=np.zeros(len(k),DT)
    for o,i in zip(O,k):
        s,n=(int(q) for q in R[I['ring0'][i]]); v=np.asarray(V[s:s+n]).astype(float); w=np.r_[v,v[:1]]; e=np.linspace(0,1,5)[:-1]; g=max(min(float(q[0]) for q in dem.sample((w[:-1,None]+(w[1:]-w[:-1])[:,None]*e[None,:,None]).reshape(-1,2))),0.)
        h,h0=float(I['h'][i]),float(I['h0'][i]); fl=int(T['floors'][i]) if T['floors_src'][i]==1 and h0==0 else 0; lo=max(3.,2.6*fl); n=min(h,max(h-g,lo)); o['row'],o['h_old'],o['h0_old'],o['h_new'],o['ground']=i,h,h0,n,g; o['limit']=0 if h-g>=lo or n==h else 1 if fl>1 else 2; o['h0_new']=max(n-(h-h0),0.) if h0>0 else 0.
    # level fails (below 3 m), or below 5 m on over 150 m2 among clearly taller ones: median of 3+ corrected rows of 0.5-2 x the footprint within 100 m, else model; never above the mapped level
    from scipy.spatial import cKDTree; P=[]
    for i in O['row']: s,n=(int(q) for q in R[I['ring0'][i]]); v=np.asarray(V[s:s+n]).astype(float); v-=v[0]; x,y=v.T; P.append(((I['x0'][i]+I['x1'][i])/2,(I['y0'][i]+I['y1'][i])/2,abs(np.dot(x,np.roll(y,1))-np.dot(y,np.roll(x,1)))/2))
    P=np.array(P); ar=P[:,2]; known=T['floors_src'][O['row'].astype(int)]==1; part=O['h0_old']>0; low=(O['h_new']<5)&(ar>150)&(O['limit']==0)&~known&~part&(O['h_new']<O['h_old']); good=np.nonzero((O['limit']==0)&~low&~part)[0]; K=cKDTree(P[good,:2]); est=np.load(A+'raw/buildings/macau_est.npy'); est=dict(zip(est['row'].tolist(),est['h'].tolist())); new=O.copy()
    for j in np.nonzero((low|(O['limit']==2))&~part)[0]:
        q=good[K.query_ball_point(P[j,:2],100)]; q=q[(ar[q]>ar[j]/2)&(ar[q]<ar[j]*2)]; m=float(np.median(O['h_new'][q])) if len(q)>2 else None; e=est.get(int(O['row'][j]))
        if low[j] and (m is None or m<10): continue
        if m is None and e is None: continue
        new['h_new'][j]=max(3.,min(m if m is not None else e,float(O['h_old'][j]))) if O['h_old'][j]>3 else O['h_old'][j]; new['limit'][j]=3 if m is not None else 4
    return new
def same(a,b,O):
    c=a.copy(); c['h'][O['row']]=O['h_new']; c['h0'][O['row']]=O['h0_new']; c['q'][O['row'][(O['limit']==3)|(O['limit']==4)]]=2; return bool((a['h'][O['row']]==O['h_old']).all() and (a['h0'][O['row']]==O['h0_old']).all()) and all(np.array_equal(c[f],b[f]) for f in a.dtype.names)
if sys.argv[1]=='build':
    O=rows(); np.save(L,O)
    for f in F:
        a=np.load(f); b=a.copy(); b['h'][O['row']]=O['h_new']; b['h0'][O['row']]=O['h0_new']; b['q'][O['row'][O['limit']>2]]=2; np.save(open(f+'.macau','wb'),b); assert same(a,np.load(f+'.macau'),O); print(f,len(a),'rows changed',int(((a['h']!=b['h'])|(a['h0']!=b['h0'])).sum())); del a,b
elif sys.argv[1]=='swap':
    L=A+'derived/'+sys.argv[3] if len(sys.argv)>3 else L; O=np.load(L); B=A+'backup/'+sys.argv[2]; os.makedirs(B)
    for f in F: assert same(np.load(f),np.load(f+'.macau'),O),f
    np.save(B+'/'+os.path.basename(L),O)                      # the list holds the old values: enough to restore both tables
    for f in F: os.replace(f+'.macau',f); print(time.strftime('%H:%M:%S',time.gmtime()),'UTC replaced',f)
