"""False buildings: machine-detected footprints that are really fields or ponds in three satellite years.
fields.py table                    -> fld/tab.npy    every footprint >=500 m2: source group, area (no network)
fields.py local                    -> same file      inner pixels, local colour and land cover (resumes)
fields.py sat big|small [seconds]  -> fld/sat*.npy   NDVI, NDWI, near infrared of the inner pixels, Q4 2023/2024/2025 (network, resumes)
fields.py apply LIST.npy [measured.json]             bld_items.npy.new beside the old files, checked; swapping is a separate step
rule(d,T) is the decision, KEEP the rows left standing after looking.
Groups: 0 machine detection without any other evidence (may be hidden), 1 official HK, 2 OSM with height, floors, class or name, 3 OSM outline only, 4 other machine rows (tag, name, parts, landmark)."""
import sys,os,glob,time,json,numpy as np
A='/home/user/prd-atlas/'; S=A+'data/staging_edge/'; B=A+'data/raw/buildings/'; O=B+'fld/'; sys.path[:0]=[A+'src/common',A+'src/buildings',A+'src/terrain']; cmd=sys.argv[1]; t0=time.time(); YR=('2023/Q4','2024/Q4','2025/Q4'); X0,Y1=-158520.,120000.
def load(): return [np.load(S+f'bld_{k}.npy',mmap_mode='r') for k in('items','rings','verts','attr')]
def rings(I,Rg,V,i): a=int(I['ring0'][i]); return [np.asarray(V[int(Rg[e][0]):int(Rg[e][0])+int(Rg[e][1])],'f8') for e in range(a,a+int(I['nring'][i]))]
DT=np.dtype([('row','u4'),('g','u1'),('area','f4'),('peri','f4'),('h','f4'),('cls','u1'),('hs','u1'),('x','f4'),('y','f4'),('npx','u2'),('in_','f4'),('r0','i4'),('r1','i4'),('c0','i4'),('c1','i4'),('R','f4'),('G','f4'),('B','f4'),('lcw','f4'),('lcv','f4'),('nv','u2'),('gh','u1')])
def mask(rs,d,r0,r1,c0,c1):
    """pixels whose centre lies at least d inside the outline"""
    import shapely; P=shapely.Polygon(rs[0],[r for r in rs[1:] if len(r)>2]); P=P if P.is_valid else shapely.make_valid(P); P=P.buffer(-d)
    if P.is_empty: return None
    shapely.prepare(P); g=np.meshgrid(X0+(np.arange(c0,c1)+.5)*10,Y1-(np.arange(r0,r1)+.5)*10); return shapely.contains_xy(P,g[0],g[1])
def inner(rs,win):
    for e in(12.,9.,6.):
        m=mask(rs,e,*win)
        if m is not None and m.sum()>=(6 if e>6 else 3): return e,m
    return 0,None
if cmd=='table':
    import pyarrow.parquet as pq,pyarrow as pa; from collections import Counter
    I,Rg,V,At=load(); w=(I['x1']-I['x0'])*(I['y1']-I['y0']); K=np.nonzero(w>500)[0]; ar=np.empty(len(K),'f4'); pe=np.empty(len(K),'f4'); nv=np.empty(len(K),'i4')
    for z,i in enumerate(K):
        s=0
        for q,p in enumerate(rings(I,Rg,V,i)):
            p=p-p[0]; e=np.roll(p,-1,0); c=.5*abs(np.dot(p[:,0],e[:,1])-np.dot(p[:,1],e[:,0])); s+=-c if q else c
            if q==0: pe[z]=np.hypot(*(e-p).T).sum(); nv[z]=len(p)
        ar[z]=s
    k=ar>=500; K,ar,pe,nv=K[k],ar[k],pe[k],nv[k]; print('>=500 m2',len(K),round(time.time()-t0),flush=True)
    F=pq.ParquetFile(S+'bld_ids.parquet'); oid=[];nm=[];cs=[];hs=[]; b=0; HS=['landsd official','osm height','osm levels','gba+model','model (no gba)','known-tower list','rule','gba footprint+height']
    for g in range(F.metadata.num_row_groups):
        n=F.metadata.row_group(g).num_rows; ix=pa.array(K[(K>=b)&(K<b+n)]-b); b+=n
        for c,l in(('oid',oid),('name',nm),('csuid',cs),('h_source',hs)): l+=F.read_row_group(g,columns=[c])[c].take(ix).to_pylist()
    want={o for o in oid if o}; info={}; print('ids',round(time.time()-t0),flush=True)
    for p in sorted(glob.glob(B+'blk/ov_*.parquet')+glob.glob(A+'data/raw/buildings_edge/blk/ov_*.parquet')):
        c0=('oid','osm','class','subtype','name','height','num_floors','level','has_parts')
        for o,s,c,u,n,h,f,l,hp in zip(*pq.read_table(p,columns=list(c0),filters=[('area','>',400)]).select(c0).to_pydict().values()):
            if o in want: q=info.get(o,(0,0,0)); info[o]=(max(q[0],s),max(q[1],int(any(v is not None for v in(c,u,n,h,f,l)) or bool(hp))),max(q[2],int(c=='greenhouse')))
    cn=Counter(o for o in oid if o); print('ov',len(info),round(time.time()-t0),flush=True); D=np.zeros(len(K),DT); D['row']=K; D['area']=ar; D['peri']=pe; D['nv']=np.minimum(nv,65535)
    for z,(o,n,c,h) in enumerate(zip(oid,nm,cs,hs)):
        q=info.get(o); h=HS.index(h); D['hs'][z]=h
        D['g'][z]=1 if h==0 or c else 0 if o is None else 4 if q is None else (2 if (q[1] or n or h in(1,2,5)) else 3) if q[0] else 0 if not q[1] and not n and h in(3,4,6) and cn[o]==1 else 4
        D['gh'][z]=q[2] if q else 0
    D['g'][(I['lm'][K]>0)|(I['h0'][K]>0)]=4; k=(At['fmat'][K]>0)|(At['floors_src'][K]>0)|((At['rmat'][K]>0)&(At['rmat'][K]!=12))|(At['status'][K]>0); D['g'][k&(D['g']==0)]=4
    for f in('h','cls'): D[f]=I[f][K]
    D['x']=(I['x0'][K]+I['x1'][K])/2; D['y']=(I['y0'][K]+I['y1'][K])/2; print('groups',np.bincount(D['g']),round(time.time()-t0),flush=True); np.save(O+'tab.npy',D); os.path.exists(O+'local.pos') and os.remove(O+'local.pos')
if cmd=='local':
    import rasterio; from rasterio.windows import Window
    I,Rg,V,At=load(); D=np.load(O+'tab.npy'); al,lc=rasterio.open(S+'albedo_10.tif'),rasterio.open(S+'landcover_10.tif'); assert al.transform.c==X0 and al.transform.f==Y1 and al.shape==lc.shape; H,W=al.shape
    st=O+'local.pos'; pos=int(open(st).read()) if os.path.exists(st) else 0; BL=512; key=((Y1-D['y'])//10//BL).astype(int)*1000+((D['x']-X0)//10//BL).astype(int); od=np.argsort(key,kind='stable'); u,s=np.unique(key[od],return_index=True); s=np.r_[s,len(od)]
    for z in range(pos,len(u)):
        k=od[s[z]:s[z+1]]; q=D['row'][k]; r0=int(max(0,(Y1-I['y1'][q].max())//10)); r1=int(min(H,(Y1-I['y0'][q].min())//10+1)); c0=int(max(0,(I['x0'][q].min()-X0)//10)); c1=int(min(W,(I['x1'][q].max()-X0)//10+1)); wn=Window(c0,r0,c1-c0,r1-r0); a=al.read([1,2,3],window=wn).astype('f4'); l=lc.read(1,window=wn)
        for j,i in zip(k,q):
            w=(max(r0,int((Y1-I['y1'][i])//10)),min(r1,int((Y1-I['y0'][i])//10)+1),max(c0,int((I['x0'][i]-X0)//10)),min(c1,int((I['x1'][i]-X0)//10)+1)); d=D[j:j+1]; d['r0'],d['r1'],d['c0'],d['c1']=w; e,m=inner(rings(I,Rg,V,i),w)
            if m is None: continue
            sl=np.s_[w[0]-r0:w[1]-r0,w[2]-c0:w[3]-c0]; d['npx']=min(65535,m.sum()); d['in_']=e; d['R'],d['G'],d['B']=np.median(a[(slice(None),)+sl][:,m],1); t=l[sl][m]; d['lcw']=np.isin(t,(1,5)).mean(); d['lcv']=np.isin(t,(2,3,4,8)).mean()
        if z%100==99 or z==len(u)-1: np.save(O+'tab.tmp.npy',D); os.replace(O+'tab.tmp.npy',O+'tab.npy'); open(st,'w').write(str(z+1)); print(z+1,len(u),round(time.time()-t0),flush=True)
ST=np.dtype([('i','u4'),('nd','f4',(3,3)),('nw','f4',(3,3)),('nir','f4',(3,3)),('red','f4',(3,)),('grn','f4',(3,)),('out','f4',(3,))])   # per year: median and the 10 % / 90 % quantile of NDVI, NDWI, near infrared; out = median NDVI in a ring 15-35 m outside
def sel(D):
    s=D['R']+D['G']+D['B']; return (D['npx']>0)&((D['G']>np.maximum(D['R'],D['B']))|((s<330)&(np.maximum(D['G'],D['B'])>=D['R'])))
if cmd=='sat':
    import rasterio,threading; os.environ.setdefault('GDAL_HTTP_MAX_RETRY','4'); os.environ.setdefault('GDAL_HTTP_RETRY_DELAY','2'); os.environ['GDAL_CACHEMAX']='96'; os.environ['CPL_VSIL_CURL_CACHE_SIZE']='50000000'; os.environ['ATLAS_BOX']='-158520,-135540,135000,120000'; os.environ['ATLAS_DIR']=O[:-1]
    from s3_s2 import Quarter,X0 as x0_,Y1 as y1_; from concurrent.futures import ThreadPoolExecutor
    I,Rg,V,At=load(); D=np.load(O+'tab.npy'); big=sys.argv[2]=='big'; J=np.nonzero(sel(D)&((D['area']>=3000)==big))[0]; tag='sat'+sys.argv[2]; print('selected',len(J),np.bincount(D['g'][J]),'grid',x0_,y1_,flush=True); do,dr=int(round((X0-x0_)/10)),int(round((y1_-Y1)/10)); lim=float(sys.argv[3]) if len(sys.argv)>3 else 780
    ex=ThreadPoolExecutor(4); Q=list(ex.map(lambda z:Quarter(z[0],10,(z[1],)),[(q,b) for q in YR for b in('B04','B03','B08')])); print('open',round(time.time()-t0),flush=True); BL=512; key=(D['r0'][J]//BL)*1000+D['c0'][J]//BL; od=np.argsort(key,kind='stable'); u,s=np.unique(key[od],return_index=True); s=np.r_[s,len(od)]
    fs=glob.glob(O+tag+'_*.npy'); z0=max([int(f[:-4].split('_')[-1]) for f in fs] or [0]); R=[]; z=z0
    if 1:
        while z<len(u) and time.time()-t0<lim:
            k=J[od[s[z]:s[z+1]]]; r0,r1,c0,c1=int(D['r0'][k].min()),int(D['r1'][k].max()),int(D['c0'][k].min()),int(D['c1'][k].max())
            def get(q):
                for t in range(3):
                    try: return q.read(r0+dr,r1+dr,c0+do,c1+do)
                    except rasterio.errors.RasterioIOError as e: time.sleep(3*(t+1)); er=e
                raise er
            a=np.concatenate(list(ex.map(get,Q))); a=a.reshape(3,3,*a.shape[1:])
            with np.errstate(all='ignore'): nd=(a[:,2]-a[:,0])/(a[:,2]+a[:,0]); nw=(a[:,1]-a[:,2])/(a[:,1]+a[:,2])
            o=np.zeros(len(k),ST)
            for n,j in enumerate(k):
                d=D[j]; w=(int(d['r0']),int(d['r1']),int(d['c0']),int(d['c1'])); rs=rings(I,Rg,V,int(d['row'])); m=mask(rs,float(d['in_']),*w); sl=np.s_[w[0]-r0:w[1]-r0,w[2]-c0:w[3]-c0]; o['i'][n]=j; f=lambda v:np.nanpercentile(v[(slice(None),)+sl][:,m],[50,10,90],axis=1).T
                o['nd'][n],o['nw'][n],o['nir'][n]=f(nd),f(nw),f(a[:,2]); g=lambda b:np.nanmedian(a[(slice(None),b)+sl][:,m],1); o['red'][n],o['grn'][n]=g(0),g(1)
            R.append(o); z+=1
            if z%50==0: np.save(O+f'{tag}_{z0:05d}_{z:05d}.npy',np.concatenate(R)); R=[]; z0=z
            if z%25==0: print(z,len(u),round(time.time()-t0),flush=True)
    if R: np.save(O+f'{tag}_{z0:05d}_{z:05d}.npy',np.concatenate(R))
    print('end',z,len(u),round(time.time()-t0)); sys.exit(0 if z>=len(u) else 3)
KEEP={4735814,383619,1666088,3014176,3348309,5994399,5845254,4735815,4788557,153695,3924487,3068019,2142566,6586621,3282783,3622439,3384480,5118765, 815241,4291996,5010312,1609965,2045175,4554750}   # looked at one by one: mixed, doubtful or a real roof -> stays a building
def rule(d,T):
    """fields/woods and open water, both in all three years (medians of the inner pixels; 10 % quantile in the second term keeps courtyard buildings out; green minus blue keeps blue and cyan roofs out)"""
    nd=T['nd'][:,:,0]; veg=(nd.min(1)>=.4)&(nd.mean(1)>=.55)&(T['red'].max(1)<=900)&(T['nd'][:,:,1].min(1)>=.35)&(d['G']-d['B']>=27)&(T['nir'][:,:,0].min(1)>=1500)
    return veg,~veg&(T['nw'][:,:,0].min(1)>.1)&(T['nir'][:,:,0].max(1)<900)&(T['nir'][:,:,2].max(1)<1200)
def check(a,b,r,val):
    """b equals a byte for byte except h and h0 of rows r, which hold val and 0"""
    I,N=np.load(a,mmap_mode='r'),np.load(b,mmap_mode='r'); assert I.dtype==N.dtype and len(I)==len(N) and np.array_equal(N['h'][r],val) and (N['h0'][r]==0).all(); m=np.zeros(len(I),bool); m[r]=True; n=0; W=I.dtype.itemsize; X,Y=(np.memmap(q,'u1','r',offset=I.offset).reshape(-1,W) for q in(a,b)); keep=np.ones(W,bool)
    for c in('h','h0'): o=I.dtype.fields[c][1]; keep[o:o+4]=False
    for i in range(0,len(I),1000000): d=X[i:i+1000000]!=Y[i:i+1000000]; assert not d[~m[i:i+1000000]].any() and not d[:,keep].any(); n+=int(d.any(1).sum())
    print(b,'rows',len(I),'intended',len(r),'changed',n)
def hits(c):
    D=np.load(O+'tab.npy'); T=np.concatenate([np.load(f) for f in sorted(glob.glob(O+f'sat{c}_*.npy'))]); d=D[T['i']]; v,w=rule(d,T); return D,d,T,v,w
if cmd=='apply':
    """apply LIST.npy [measured.json] : bld_items.npy.new beside data/derived and data/staging_edge (hidden rows h = h0 = 0; measured rows get the measured h), old values in fld/hidden_h.npy and fld/measured_h.npy; nothing is swapped"""
    import shutil,json
    L=np.unique(np.load(sys.argv[2])['row']).astype(int); assert not np.isin([1537859,1181599,895560,851844],L).any(); D=np.load(O+'tab.npy'); assert (D['g'][np.isin(D['row'],L)]==0).all()
    K={int(k):float(v) for k,v in json.load(open(sys.argv[3])).items() if k!='_'} if len(sys.argv)>3 else {}; assert not set(K)&set(L.tolist())
    for b in(A+'data/derived/',S):
        p=b+'bld_items.npy'; I=np.load(p,mmap_mode='r'); l=L[L<len(I)]; r=np.r_[l,sorted(K)].astype(int); val=np.r_[np.zeros(len(l)),[K[k] for k in sorted(K)]].astype('f4'); assert (I['lm'][r]==0).all() and (I['nring'][r]>0).all() and (I['h'][l]>0).all()
        oh,o0,sz,off=I.dtype.fields['h'][1],I.dtype.fields['h0'][1],I.dtype.itemsize,I.offset; assert (I['h0'][r[len(l):]]==0).all()
        old=np.zeros(len(r),[('row','u4'),('h','f4'),('h0','f4')]); old['row'],old['h'],old['h0']=r,I['h'][r],I['h0'][r]
        shutil.copyfile(p,p+'.new')
        with open(p+'.new','r+b') as f:
            for i,v in zip(r.tolist(),val): f.seek(off+i*sz+oh); f.write(v.tobytes()); f.seek(off+i*sz+o0); f.write(b'\0'*4)
        check(p,p+'.new',r,val); 
        if b==S: np.save(O+'hidden_h.npy',old[:len(l)]); np.save(O+'measured_h.npy',old[len(l):])
