"""False buildings: machine-detected footprints that are really fields or ponds in three satellite years.
fields.py table                    -> fld/tab.npy    every footprint >=500 m2: source group, area (no network)
fields.py local                    -> same file      inner pixels, local colour and land cover (resumes)
fields.py sat big|small [seconds]  -> fld/sat*.npy   NDVI, NDWI, near infrared of the inner pixels, Q4 2023/2024/2025 (network, resumes)
fields.py list                     -> fld/hide_small.npy  hits of 500-3,000 m2: rule, clean, KEEP2
fields.py apply LIST.npy [measured.json] [tag]       bld_items.npy.new beside the old files, checked
fields.py swap BACKUPDIR                             second swap: checks the .new files against data/derived/bld_hidden_2.npy, backs up, replaces, checks again, merges the lists
fields.py swap BACKUPDIR list=NAME.npy                same for another list in data/derived (container stacks: bld_port_boxes.npy); the row list goes to BACKUPDIR, which may exist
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
# 500-3,000 m2: left standing after looking (dense blocks, courtyards, roofs; bright or cyan roofs and shadows among the water hits)
KEEP2=set(map(int,"""203072 125475 264060 358543 668910 260675 924648 1082421 1159711 1169612 1177928 1260332 1445445 1467963 1511930 1529754 1686757 1760250 1589782 1602447 1234379 1329047
1840892 1927257 1945605 1969381 2211877 2244121 2207778 2327385 2167015 2132116 2409895 1931149 2608085 2846331 2861873 2677488 2731135 2963036 2954917 2982789 3072085 3079638 3132725 3228149 3298177 3305391 3310069 3222851 2972690
3405874 3587484 3587679 3589077 3593228 3605914 3546108 3846995 3927717 3927745 3933046 3703651 3788254 3846948 3861305 3869205
4137884 4247894 4284753 4315598 4410493 4450096 4598374 4424813 4131259 4087558 4095249 4086253 4094527 4083914 4412020 4426492 4593750 4235861 4602256 4602412 4783992 4856901 5018611 5024578 5107637 5103066 5192756 5241815 5250040 5256379 5259445 5291757 5299960 5308540 5336658 4888560 4906656 5020963 5175583 4776313
5367341 5383065 5437038 5460563 5467970 5468049 5558181 5775339 5771333 5807155 5667790 5676490 5677003 5519968 5496850 5647622 5369826 5370056 5682064 5898075 5961642 5978685 5997394 5580596 5492182
6136601 6145274 6145275 6145277 6254998 6282795 6334347 6432232 6434561 6684381 6716850 6742905 7026717 7114775 7178089 7091582 6484315 6569057 6273730 7286021 6293277 6270028 7350592 7429825 7434064 7434128 7477086
7113606 6415549 6101478 5740655 5436551 5464286 5465816 5465825 5475176 5475177 5354573 5238935 5373016 4866114 4920776 4966729 4794344 4363317 4229121 4291442 4686399 4072452 4220422 4241493 3805951 3809521 3869505 3363493 3458961 3482662 2904303 2522123 3819451 3161368 3242385
206247 1839395 2271968 5241131 703258 5309454 2412943 2460314 1943952 1734395 1746436 1642842 1606058 1396485 1437944 1267555 496143 447916 1860275""".split()))
KEEP2|=set(map(int,json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"fields_keep.json")))))   # construction or cleared sites in OSM, real neighbours of the same height, not green or wet in Q1/Q2 2026
EXTRA={1541903}   # trees in all three years, no roof on the picture; only its edge strip fails the test below
def clean(d):
    """second test for 500-3,000 m2, on the 10 m colour mosaic: hardly any grey pixel inside, none of eight 15 m shifts lands on a grey roof (outlines may be off by that much), and not much less green than the ring 8-30 m outside"""
    import rasterio,shapely; from rasterio.windows import Window; I,Rg,V,_=load(); al=rasterio.open(S+'albedo_10.tif'); ok=np.zeros(len(d),bool); sh=[(15*np.cos(t),15*np.sin(t)) for t in np.arange(8)*np.pi/4]
    for j,q in enumerate(d):
        i=int(q['row']); r0,r1,c0,c1=int(q['r0'])-4,int(q['r1'])+4,int(q['c0'])-4,int(q['c1'])+4; a=al.read([1,2,3],window=Window(c0,r0,c1-c0,r1-r0),boundless=True).astype(float); e=(2*a[1]-a[0]-a[2])/a.sum(0).clip(1); p=rings(I,Rg,V,i); g=shapely.make_valid(shapely.Polygon(p[0],[z for z in p[1:] if len(z)>2])); shapely.prepare(g)
        X,Y=np.meshgrid(X0+c0*10+(np.arange(2*(c1-c0))+.5)*5,Y1-r0*10-(np.arange(2*(r1-r0))+.5)*5); G=np.repeat(np.repeat(e,2,0),2,1)<.05; f=lambda x,y:G[shapely.contains_xy(g,X-x,Y-y)].mean()
        if f(0,0)>.1 or max(f(*z) for z in sh)>.4: continue
        X,Y=np.meshgrid(X0+(np.arange(c0,c1)+.5)*10,Y1-(np.arange(r0,r1)+.5)*10); o=shapely.contains_xy(g.buffer(30),X,Y)&~shapely.contains_xy(g.buffer(8),X,Y); ok[j]=np.median(e[inner(p,(r0,r1,c0,c1))[1]])-np.median(e[o])>=-.04
    return ok
def check(a,b,r,val):
    """b equals a byte for byte except h and h0 of rows r, which hold val and 0"""
    I,N=np.load(a,mmap_mode='r'),np.load(b,mmap_mode='r'); assert I.dtype==N.dtype and len(I)==len(N) and np.array_equal(N['h'][r],val) and (N['h0'][r]==0).all(); m=np.zeros(len(I),bool); m[r]=True; n=0; W=I.dtype.itemsize; X,Y=(np.memmap(q,'u1','r',offset=I.offset).reshape(-1,W) for q in(a,b)); keep=np.ones(W,bool)
    for c in('h','h0'): o=I.dtype.fields[c][1]; keep[o:o+4]=False
    for i in range(0,len(I),1000000): d=X[i:i+1000000]!=Y[i:i+1000000]; assert not d[~m[i:i+1000000]].any() and not d[:,keep].any(); n+=int(d.any(1).sum())
    print(b,'rows',len(I),'intended',len(r),'changed',n)
def hits(c):
    D=np.load(O+'tab.npy'); T=np.concatenate([np.load(f) for f in sorted(glob.glob(O+f'sat{c}_*.npy'))]); d=D[T['i']]; v,w=rule(d,T); return D,d,T,v,w
if cmd=='list':
    D,d,T,v,w=hits('small'); g=d['g']; c=clean(d[v]); vc=v.copy(); vc[np.nonzero(v)[0]]=c; al=(D['area']<3000)&(D['npx']>0); n=(al&np.isin(D['g'],(1,2))).sum(); print('field rule',int((v&(g==0)).sum()),'after clean',int((vc&(g==0)).sum()),'real',int((v&np.isin(g,(1,2))).sum()),'->',int((vc&np.isin(g,(1,2))).sum()),'of',int(n),'| water',int((w&(g==0)).sum()),'real',int((w&np.isin(g,(1,2))).sum()))
    k=np.nonzero(((vc|w)&(g==0)&~np.isin(d['row'],list(KEEP2)))|np.isin(d['row'],list(EXTRA)))[0]; assert (g[k]==0).all(); k=k[np.argsort(d['row'][k])]; h=np.zeros(len(k),[('row','u4'),('kind','u1'),('area','f4'),('h','f4'),('x','f4'),('y','f4')]); h['kind']=np.where(w[k],2,1)
    for f in('row','area','h','x','y'): h[f]=d[f][k]
    np.save(O+'hide_small.npy',h); np.save(O+'hide_small_i.npy',k); print('list',len(h),np.bincount(h['kind']))
if cmd=='apply':
    """apply LIST.npy [measured.json|-] [tag] : bld_items.npy.new beside data/derived and data/staging_edge (hidden rows h = h0 = 0; measured rows get the measured h), old values in fld/hidden_h[tag].npy and fld/measured_h[tag].npy; nothing is swapped"""
    import shutil,json
    L=np.unique(np.load(sys.argv[2])['row']).astype(int); assert not np.isin([1537859,1181599,895560,851844],L).any(); D=np.load(O+'tab.npy'); assert (D['g'][np.isin(D['row'],L)]==0).all()
    K={int(k):float(v) for k,v in json.load(open(sys.argv[3])).items() if k!='_'} if len(sys.argv)>3 and sys.argv[3]!='-' else {}; tag=sys.argv[4] if len(sys.argv)>4 else ''; assert not set(K)&set(L.tolist())
    for b in(A+'data/derived/',S):
        p=b+'bld_items.npy'; I=np.load(p,mmap_mode='r'); l=L[L<len(I)]; r=np.r_[l,sorted(K)].astype(int); val=np.r_[np.zeros(len(l)),[K[k] for k in sorted(K)]].astype('f4'); assert (I['lm'][r]==0).all() and (I['nring'][r]>0).all() and (I['h'][l]>0).all()
        oh,o0,sz,off=I.dtype.fields['h'][1],I.dtype.fields['h0'][1],I.dtype.itemsize,I.offset; assert (I['h0'][r[len(l):]]==0).all()
        old=np.zeros(len(r),[('row','u4'),('h','f4'),('h0','f4')]); old['row'],old['h'],old['h0']=r,I['h'][r],I['h0'][r]
        shutil.copyfile(p,p+'.new')
        with open(p+'.new','r+b') as f:
            for i,v in zip(r.tolist(),val): f.seek(off+i*sz+oh); f.write(v.tobytes()); f.seek(off+i*sz+o0); f.write(b'\0'*4)
        check(p,p+'.new',r,val); 
        if b==S: np.save(O+f'hidden_h{tag}.npy',old[:len(l)]); K and np.save(O+f'measured_h{tag}.npy',old[len(l):])
if cmd=='swap':
    """swap BACKUPDIR [restore] : hides the rows of bld_hidden_2.npy; 'restore' also gives the rows of fld/restore.npy (hidden by the first swap) their old height back"""
    B=A+'data/backup/'+sys.argv[2]+'/'; V=A+'data/derived/'; LN=([q[5:] for q in sys.argv if q.startswith('list=')]+['bld_hidden_2.npy'])[0]; H=np.load(V+LN); H0=np.load(V+'bld_hidden.npy'); assert not np.isin(H['row'],H0['row']).any(); assert len(np.unique(H['row']))==len(H) and (H['h_new']==0).all(); os.makedirs(B,exist_ok=LN!='bld_hidden_2.npy')
    Rs=np.load(O+'restore.npy') if 'restore' in sys.argv else H0[:0]; assert np.isin(Rs['row'],H0['row']).all() and (Rs['h_new']==0).all(); J=[A+f'data/{n}/bld_items.npy' for n in('derived','staging_edge')]
    for p in J:
        a=np.load(p); h=H[H['row']<len(a)]; q=Rs[Rs['row']<len(a)]; r,s=h['row'].astype(int),q['row'].astype(int); assert (a['h'][r]==h['h_old']).all() and (a['h0'][r]==h['h0_old']).all() and (a['h'][s]==0).all() and (a['lm'][r]==0).all(); b=a.copy(); b['h'][r]=0; b['h0'][r]=0; b['h'][s]=q['h_old']; b['h0'][s]=q['h0_old']; np.save(open(p+'.new','wb'),b)
        b=np.load(p+'.new'); d=np.sort(np.r_[r,s]); assert all(np.array_equal(np.nonzero(a[f]!=b[f])[0],d) if f=='h' else np.isin(np.nonzero(a[f]!=b[f])[0],d).all() if f=='h0' else np.array_equal(a[f],b[f]) for f in a.dtype.names); print(p,'hidden',len(r),'restored',len(s),'checked: only h, h0 of these rows differ',flush=True)
    N=np.sort(np.concatenate([H0[~np.isin(H0['row'],Rs['row'])],H]),order='row'); np.save(B+('6_' if LN!='bld_hidden_2.npy' else '')+LN,H); LN=='bld_hidden_2.npy' and np.save(B+'restored.npy',Rs); np.save(B+'bld_hidden_before.npy',H0); np.save(V+'bld_hidden.tmp.npy',N)
    for p in J: os.replace(p+'.new',p); print(time.strftime('%H:%M:%S',time.gmtime()),'UTC replaced',p)
    os.replace(V+'bld_hidden.tmp.npy',V+'bld_hidden.npy'); print('bld_hidden.npy now',len(N),'rows')
