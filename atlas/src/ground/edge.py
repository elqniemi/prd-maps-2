"""edge.py extract|build|merge : ground layer for the strips west and south of the first data area, appended to the finished files.
extract  cuts the strips from the OSM file -> data/raw/ground/edge_W, edge_S (areas, lines, points .parquet)
build    same steps as all.sh on each strip plus a band of the old area as context (needs dem_30.tif and landcover_10.tif for the new extent in data/staging_edge)
merge    old records first, unchanged, then the new ones -> data/staging_edge/{ar,ln,pt}_*, bridges.json, entrances.parquet
The old records come from data/derived; all.sh writes files without the strips, so run edge.py again after it."""
import sys,os,subprocess,json,shutil,numpy as np,shapely,rasterio,pyarrow as pa,pyarrow.parquet as pq
from rasterio.windows import from_bounds
A='/home/user/prd-atlas/'; G=A+'src/ground/'; RAW=A+'data/raw/ground/'; D=A+'data/derived/'; E=A+'data/staging_edge/'; TMP=A+'data/tmp_ground/'; OSM=A+'data/raw/osm/prd.osm.pbf'
OLD=(-150000.,-120000.,135000.,120000.); NEW=(-158520.,-135540.,135000.,120000.); GX,GY,NTX,NTY=-160000,-136000,148,128      # 2 km tile grid: old grid plus 5 columns west, 8 rows south
S={'W':dict(ll='112.05,21.4,112.40,24.1',ctx=(-158520.,-135540.,-138600.,120000.),box=(-158520.,-135540.,-150000.,120000.)),'S':dict(ll='112.10,21.4,115.2,22.0',ctx=(-150000.,-135540.,135000.,-108000.),box=(-150000.,-135540.,135000.,-120000.))}
def run(k,ext,*c): e=dict(os.environ,GROUND_EXTENT=repr(ext),GROUND_RAW=RAW+'edge_'+k+'/',GROUND_OUT=TMP+k+'/'); subprocess.run(['nice','-n','10','python3','-W','ignore',*c],check=True,env=e)
def extract():
    for k,s in S.items():
        r=RAW+'edge_'+k+'/'; os.makedirs(r,exist_ok=True); p=r+'strip.osm.pbf'; subprocess.run(['osmium','extract',OSM,'-b',s['ll'],'--strategy','smart','-o',p,'--overwrite','--no-progress'],check=True); run(k,s['ctx'],G+'extract.py',p,'areas','lines')
def build():
    for k,s in S.items():
        r=RAW+'edge_'+k+'/'; t=TMP+k+'/'; os.makedirs(t,exist_ok=True); p=r+'strip.osm.pbf'
        for f in('dem_30.tif','landcover_10.tif'):
            with rasterio.open(E+f) as d: w=from_bounds(*s['ctx'],d.transform); w=w.round_offsets().round_lengths(); a=d.read(1,window=w); m=dict(d.profile,height=a.shape[0],width=a.shape[1],transform=d.window_transform(w)); assert a.shape==(round((s['ctx'][3]-s['ctx'][1])/d.res[1]),round((s['ctx'][2]-s['ctx'][0])/d.res[0])),(f,a.shape)
            with rasterio.open(t+f,'w',**m) as o: o.write(a,1)
        os.path.lexists(t+'dem_hk5.tif') or os.symlink(D+'dem_hk5.tif',t+'dem_hk5.tif')
        run(k,s['box'],G+'build.py','areas'); run(k,s['ctx'],G+'build.py','lines','points')
        x=np.load(RAW+'hk_ln_extra.npy',mmap_mode='r'); np.save(r+'hk_ln_extra.npy',np.zeros(len(np.load(t+'ln_items.npy',mmap_mode='r')),x.dtype)); run(k,s['ctx'],G+'gradefix.py')
        run(k,s['ctx'],G+'detail.py',p,'lines','areas','points')
def save(n,v):
    with open(E+n+'.tmp','wb') as f: np.save(f,v)
    os.replace(E+n+'.tmp',E+n)
def tiles(I,pre):
    c=lambda v,o,n:np.clip(((v.astype('f8')-o)//2000).astype(int),0,n-1); a,b,c0,d=c(I['x0'],GX,NTX),c(I['x1'],GX,NTX),c(I['y0'],GY,NTY),c(I['y1'],GY,NTY); w,h=b-a+1,d-c0+1; T=[];K=[]
    for i in range(int(w.max())):
        for j in range(int(h.max())):
            k=np.nonzero((w>i)&(h>j))[0]
            if len(k): T.append((c0[k]+j)*NTX+a[k]+i); K.append(k)
    T=np.concatenate(T);K=np.concatenate(K); o=np.lexsort((K,T)); cn=np.bincount(T,minlength=NTX*NTY); save(pre+'_tileidx.npy',K[o].astype('u4')); save(pre+'_tiles.npy',np.stack([np.r_[0,np.cumsum(cn)[:-1]],cn],1).astype('i8').reshape(NTY,NTX,2))
def names(f,parts):
    """parts: (table, old row -> new row or -1)"""
    o=pq.read_table(D+f); L=[o]
    for t,m in parts:
        i=m[t['i'].to_numpy()]; k=i>=0; u=t.filter(pa.array(k)); u=u.set_column(u.schema.get_field_index('i'),'i',pa.array(i[k],pa.uint32())); L.append(u.select(o.schema.names).cast(o.schema))
    pq.write_table(pa.concat_tables(L),E+f+'.tmp',compression='zstd'); os.replace(E+f+'.tmp',E+f)
def merge():
    ld=lambda k,n:np.load((TMP+k+'/' if k else D)+n)
    # areas: the strip boxes touch the old area without overlap
    I=ld('','ar_items.npy'); R=ld('','ar_rings.npy'); V=ld('','ar_verts.npy'); Q=ld('','ar_attr.npy'); n0=len(I); P=[]
    for k in S:
        i,r,v,q=(ld(k,'ar_'+x+'.npy') for x in('items','rings','verts','attr')); i['ring0']+=len(R); r[:,0]+=len(V); P.append((pq.read_table(TMP+k+'/ar_names.parquet'),np.arange(len(i))+len(I))); I=np.concatenate([I,i]); R=np.concatenate([R,r]); V=np.concatenate([V,v]); Q=np.concatenate([Q,q])
    save('ar_items.npy',I); save('ar_rings.npy',R); save('ar_verts.npy',V); save('ar_attr.npy',Q); tiles(I,'ar'); names('ar_names.parquet',P); print('areas',n0,'+',len(I)-n0,flush=True)
    # lines: whole ways that the old files do not hold (they hold every way that comes within 500 m of the old area)
    I=ld('','ln_items.npy'); V=ld('','ln_verts.npy'); Q=ld('','ln_attr.npy'); H=ld('','ln_hks.npy'); have=set(pq.read_table(D+'ln_names.parquet',columns=['osm_way_id'])['osm_way_id'].to_numpy().tolist()); n0=len(I); P=[]; W=[]
    key=lambda v:(np.round(v[:,0].astype('f8')*4).astype('i8')+10**7)*(2*10**8)+np.round(v[:,1].astype('f8')*4).astype('i8')+10**7
    nr=(V[:,0]<OLD[0]+12000)|(V[:,1]<OLD[1]+12000); ov=V[nr&np.isfinite(V[:,2])]; ok=dict(zip(key(ov).tolist(),ov[:,2].tolist()))
    for k in S:
        i,v,q=(ld(k,'ln_'+x+'.npy') for x in('items','verts','attr')); t=pq.read_table(TMP+k+'/ln_names.parquet'); id_=t['osm_way_id'].to_numpy(); far=(i['x1']<=OLD[0]-500)|(i['x0']>=OLD[2]+500)|(i['y1']<=OLD[1]-500)|(i['y0']>=OLD[3]+500); isin=np.array([z in have for z in id_.tolist()]); s=~isin&far; print(k,'ways',len(i),'held already',int(isin.sum()),'new',int(s.sum()),'neither (left out on purpose earlier)',int((~isin&~far).sum()))
        c=np.nonzero(s)[0]; nv=i['nv'].astype('i8'); o=i['v0'].astype('i8'); ix=np.concatenate([np.arange(o[a],o[a]+nv[a]) for a in c]); u=v[ix].copy(); own=np.repeat(np.arange(len(c)),nv[c])
        z=np.array([ok.get(h,np.nan) for h in key(u).tolist()]); m=np.nonzero(np.isfinite(z)&np.isfinite(u[:,2]))[0]; d=z[m]-u[m,2]; print('   deck joints with old lines',len(m),'height differences >0.05 m',np.round(d[abs(d)>.05],2).tolist())
        for a,b in zip(m[abs(d)>.05],d[abs(d)>.05]):                      # the old height rules; the difference fades out along the new way
            e=np.nonzero(own==own[a])[0]; l=np.r_[0,np.cumsum(np.hypot(*np.diff(u[e,:2],axis=0).T))]; l=abs(l-l[a-e[0]]); u[e,2]+=b*np.clip(1-l/max(min(l.max(),30*abs(b)),1),0,1)
        i=i[c].copy(); i['v0']=len(V)+np.r_[0,np.cumsum(i['nv'].astype('i8'))[:-1]]; m=np.full(len(id_),-1); m[c]=np.arange(len(c))+len(I); P.append((t,m)); have|=set(id_[c].tolist()); I=np.concatenate([I,i]); V=np.concatenate([V,u.astype('f4')]); Q=np.concatenate([Q,q[c]]); H=np.concatenate([H,np.zeros(len(c),'u1')])
    save('ln_items.npy',I); save('ln_verts.npy',V); save('ln_attr.npy',Q); save('ln_hks.npy',H); tiles(I,'ln'); names('ln_names.parquet',P); print('lines',n0,'+',len(I)-n0,flush=True)
    # points: outside the old area and not held already
    I=ld('','pt_items.npy'); Q=ld('','pt_attr.npy'); n0=len(I); P=[]; kp=lambda p:list(zip(p['x'].tolist(),p['y'].tolist(),p['cls'].tolist())); out=lambda p:(p['x']<OLD[0])|(p['y']<OLD[1])|(p['x']>OLD[2])|(p['y']>OLD[3]); have=set(kp(I[out(I)]))
    for k in S:
        i,q=ld(k,'pt_items.npy'),ld(k,'pt_attr.npy'); s=out(i); s[s]=[z not in have for z in kp(i[s])]; c=np.nonzero(s)[0]; have|=set(kp(i[c])); m=np.full(len(i),-1); m[c]=np.arange(len(c))+len(I); P.append((pq.read_table(TMP+k+'/pt_names.parquet'),m)); I=np.concatenate([I,i[c]]); Q=np.concatenate([Q,q[c]])
    save('pt_items.npy',I); save('pt_attr.npy',Q); names('pt_names.parquet',P); print('points',n0,'+',len(I)-n0)
    for f in('bridges.json','entrances.parquet'): shutil.copy2(D+f,E+f)
if __name__=='__main__': os.makedirs(E,exist_ok=True); [globals()[a]() for a in sys.argv[1:]]
