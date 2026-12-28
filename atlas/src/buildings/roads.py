"""Footprints of the satellite building data that are really pieces of road or viaduct. Changes no other bld_* table; writes the list bld_hide.npy.
roads.py scan            -> fld/roads.npy   every footprint with >=40 % on a main or secondary road (measures below)
roads.py groups          -> counts and row numbers of the groups that have to be looked at
roads.py sheet OUT ROW.. -> picture sheet: Sentinel-2 Q2 2026 (short shadows), Q1 2026, Q1 with OSM centrelines (yellow main, orange secondary, white other) and footprints (red = the row)
roads.py list            -> data/derived/bld_hide.npy (int32 rows, sorted) and bld_hide.parquet (needs scan and roads_check.json)
cA, gA: share of the footprint on motorway, trunk, primary and their links, plain and with gaps up to 12 m closed; cB, gB: the same with secondary roads and all links; reason in bld_hide.parquet: 1 main road runs through it, 2 four rows in Foshan by hand, 3 secondary road on a city sheet, looked at, 4 wall only, >=60 % on a bridge or viaduct; on_road = gB; key after a rebuild: oid, for GlobalBuildingAtlas rows (no oid) x, y and area.
gR: as gB, bridges and viaducts only; lA, lB: length of centreline inside the footprint (2 m in from the edge). Tunnels are left out."""
import sys,os,json,re,numpy as np,shapely,pyarrow as pa,pyarrow.parquet as pq,pyarrow.compute as pc,glob
A='/home/user/prd-atlas/'; D=A+'data/derived/'; F=A+'data/raw/buildings/fld/'; sys.path[:0]=[A+'src/common',A+'src/terrain']; cmd=sys.argv[1]; HERE=os.path.dirname(os.path.abspath(__file__))
op=lambda n:np.load(D+n+'.npy',mmap_mode='r')
def poly(I,R,V,i):
    h=int(I['ring0'][i]); g=[np.asarray(V[int(R[e][0]):int(R[e][0])+int(R[e][1])]).astype(float) for e in range(h,h+int(I['nring'][i]))]; p=shapely.Polygon(g[0],[z for z in g[1:] if len(z)>2]); return p if p.is_valid else shapely.make_valid(p)
if cmd=='scan':
    L=np.load(D+'ln_items.npy'); LV=op('ln_verts'); w=pq.read_table(D+'ln_names.parquet',columns=['osm_way_id'])['osm_way_id'].to_numpy(); prim=set()
    for b in pq.ParquetFile(A+'data/raw/ground/lines.parquet').iter_batches(columns=['id','tags']): prim|={i for i,t in zip(b['id'].to_pylist(),b['tags'].to_pylist()) if '"highway": "primary_link"' in t}
    c=L['cls']; r=np.nonzero(np.isin(c,(1,2,3,4,14,15,16))&(L['flags']&2==0))[0]; M=np.isin(c[r],(1,2,3,14,15))|np.array([int(w[i]) in prim for i in r])&(c[r]==16); BR=(L['flags'][r]&(1|16)>0)&(L['flags'][r]&(64|128)==0); TW=(L['flags'][r]&4)==0
    ln=np.array([shapely.LineString(np.asarray(LV[L['v0'][i]:L['v0'][i]+L['nv'][i],:2]).astype(float)) for i in r],object); G=shapely.buffer(ln,L['width'][r]/2,quad_segs=2); T=shapely.STRtree(G); I,R,V=op('bld_items'),op('bld_rings'),op('bld_verts'); out=[]; closed=lambda g:shapely.union_all(shapely.buffer(g,6,quad_segs=2)).buffer(-6,quad_segs=2)
    for s in range(0,len(I),200000):
        q=np.array(I[s:s+200000]); k=np.nonzero(q['h']>0)[0]; a,b=T.query(shapely.box(q['x0'][k],q['y0'][k],q['x1'][k],q['y1'][k]),predicate='intersects')
        if not len(a): continue
        o=np.argsort(a,kind='stable'); a,b=a[o],b[o]; u,st=np.unique(a,return_index=True); st=np.r_[st,len(a)]
        for n,j in enumerate(u):
            i=s+int(k[j]); p=poly(I,R,V,i); e=b[st[n]:st[n+1]]; ar=p.area
            if ar<=0: continue
            iv=np.array([p.intersection(G[x]).area for x in e]); sm=iv.sum()/ar
            if sm<.25 or sm<.3 and len(e)<2: continue
            nr=T.query(p.buffer(25),predicate='intersects'); f=lambda z,c: 0. if not len(z) else p.intersection(closed(G[z]) if c else shapely.union_all(G[z])).area/ar
            gA,gB=f(nr[M[nr]],1),f(nr,1)
            if max(gA,gB)<.4: continue
            core=p.buffer(-2); li=np.array([ln[x].intersection(core).length for x in e]); m=e[int(np.argmax(iv))]; cp=p.centroid
            out.append((i,f(e[M[e]],0),f(e,0),gA,gB,f(nr[BR[nr]],1),li[M[e]].sum(),li.sum(),ar,cp.x,cp.y,I['h'][i],I['lm'][i],r[m],(iv*((L['flags'][r[e]]&1)>0)).sum()/iv.sum(),TW[e][iv>0].all()))
    DT=[('row','u4')]+[(n,'f4') for n in('cA','cB','gA','gB','gR','lA','lB','area')]+[('x','f8'),('y','f8'),('h','f4'),('lm','u2'),('road','u4'),('br','f4'),('two','?'),('src','u1'),('expl','u1')]; O=np.zeros(len(out),DT)
    for n,v in zip([d[0] for d in DT],zip(*out)): O[n]=v
    # source of the outline: 1 GlobalBuildingAtlas, 2 East Asian Buildings, 3 OSM, 4 official
    f=pq.ParquetFile(D+'bld_ids.parquet'); off=0; S=[]; rw=O['row'].astype(int)
    for g in range(f.metadata.num_row_groups):
        m=f.metadata.row_group(g).num_rows; k=rw[(rw>=off)&(rw<off+m)]-off; off+=m
        if len(k): S+=f.read_row_group(g,columns=['oid','csuid','h_source']).take(pa.array(k)).to_pylist()
    want=pa.array([s['oid'] for s in S if s['oid']]); osm={}
    for p in glob.glob(A+'data/raw/buildings/blk/ov_*.parquet'): t=pq.read_table(p,columns=['oid','osm']); t=t.filter(pc.is_in(t['oid'],want)); osm.update(zip(t['oid'].to_pylist(),t['osm'].to_pylist()))
    O['src']=[4 if s['csuid'] or s['h_source']=='landsd official' else 1 if s['oid'] is None and s['h_source']=='gba footprint+height' else 2 if osm.get(s['oid'])==0 else 3 for s in S]
    # mapped things that explain a structure on the road: toll booth within 30 m, border post within 60 m, service area, station or footbridge touching it
    X={}; add=lambda d,g:X.setdefault(d,[]).append(g); P=op('pt_items'); q=P[P['cls']==31]; [add(30,shapely.Point(a,b)) for a,b in zip(q['x'].astype(float),q['y'].astype(float))]
    for n in('points','areas','lines'):
        for b in pq.ParquetFile(A+f'data/raw/ground/{n}.parquet').iter_batches():
            for t,g in zip(b['tags'].to_pylist(),b['geom'].to_pylist()):
                if not any(z in t for z in('toll','services','rest_area','border_control','station','platform','footway','pedestrian','weigh','steps','cycleway')): continue
                t=json.loads(t); h=t.get('highway'); y=lambda k,*v:t.get(k) in v
                if h=='toll_gantry' or y('barrier','toll_booth') or 'toll' in str(t.get('building','')) or h and re.search('收費|收费|[Tt]oll (Plaza|Station)',t.get('name:en','')+t.get('name:zh','')): add(30,shapely.from_wkb(g))
                elif y('barrier','border_control') or y('amenity','border_control'): add(60,shapely.from_wkb(g))
                elif h in('services','rest_area') or y('amenity','weighbridge') or y('railway','station','platform','halt') or y('public_transport','station','platform') or h in('footway','pedestrian','steps','cycleway') and t.get('bridge') not in(None,'no'): add(0,shapely.from_wkb(g))
    B=np.array([poly(I,R,V,int(i)) for i in rw],object)
    for d,v in X.items(): O['expl'][np.unique(shapely.STRtree(v).query(B,predicate='dwithin',distance=d)[0])]=1
    np.save(F+'roads.npy',O); print(len(O),np.bincount(O['src']))
def windows(x,y):
    """picture of each sheet (sheets.json, see src/carto/sheet.py)"""
    import rasterio; C=json.load(open(A+'src/carto/products/sheets.json')); z=np.nan_to_num([float(q[0]) for q in rasterio.open(D+'dem_30.tif').sample(np.c_[x,y])]); c,s=np.cos(np.radians(12)),np.sin(np.radians(12)); u=x*c-y*s; v=(x*s+y*c)*np.sin(np.radians(55))+np.maximum(z,0)*np.cos(np.radians(55)); w={}
    for k,q in C.items():
        if k in('overview','proof'): continue
        l,t,r,b=q.get('margins',[40,40,40,152]); W=(q['panels'][0]*q['paper'][0]-l-r)*q['S']/2; H=(q['panels'][1]*q['paper'][1]-t-b)*q['S']/2; w[k]=(np.abs(u-q['centre'][0]*1000)<W)&(np.abs(v-q['centre'][1]*1000)<H)
    return w
def groups():
    """A: the road runs right through; B: extra hits on secondary roads or with the gaps closed"""
    O=np.load(F+'roads.npy'); s=(O['src']<3)&(O['lm']==0)&(O['expl']==0); a=s&(O['cA']>=.6)&(O['lA']>=5); b=s&~a&(O['gB']>=.6)&(O['cB']>=.5)&(O['lB']>=5); w=windows(O['x'],O['y']); city=np.any([v for k,v in w.items() if k!='wall'],0); ar=city|w['wall']; return O,a&ar,b&ar,city,a&ar&O['two']&(O['br']<.01)
if cmd=='sheet':
    os.environ.update(ATLAS_BOX='-158520,-135540,135000,120000',ATLAS_DIR=F[:-1],GDAL_CACHEMAX='96',GDAL_HTTP_MAX_RETRY='4',GDAL_HTTP_RETRY_DELAY='2')
    from s3_s2 import Quarter; from concurrent.futures import ThreadPoolExecutor; from PIL import Image,ImageDraw,ImageFont; from proj import xy2ll
    L,LV,I,R,V=map(op,('ln_items','ln_verts','bld_items','bld_rings','bld_verts')); O=np.load(F+'roads.npy'); at={int(q['row']):q for q in O}; Lb=[np.asarray(L[c]) for c in('x0','y0','x1','y1')]; Bb=[np.asarray(I[c]) for c in('x0','y0','x1','y1')]; lc=np.asarray(L['cls']); hh=np.asarray(I['h']); ex=ThreadPoolExecutor(6); fo=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',12); Q=list(ex.map(lambda t:Quarter(t[0],10,(t[1],)),[(q,b) for q in('2026/Q2','2026/Q1') for b in('B04','B03','B02')])); s=250; ims=[]
    for i in map(int,sys.argv[3:]):
        g=poly(I,R,V,i); cx,cy=g.centroid.x,g.centroid.y; b=g.bounds; n=int(np.clip(max(b[2]-b[0],b[3]-b[1])/20*1.5+4,8,30)); r,c=int((120000-cy)//10),int((cx+158520)//10); a=np.stack(list(ex.map(lambda q:np.squeeze(q.read(r-n,r+n,c-n,c+n),0),Q))); w=20*n; X,Y=-158520+(c-n)*10,120000-(r-n)*10; f=s/w; pt=lambda p:[((x-X)*f,(Y-y)*f) for x,y in p]
        im=[Image.fromarray((np.nan_to_num(np.clip((np.moveaxis(z,0,2)-200)/(np.nanpercentile(z,97)*1.1-200),0,1)**.65)*255).astype('u1')).resize((s,s),Image.BICUBIC) for z in(a[:3],a[3:])]; m=im[1].copy(); d=ImageDraw.Draw(m); hit=lambda b:(b[2]>X)&(b[0]<X+w)&(b[3]>Y-w)&(b[1]<Y)
        for k in np.nonzero(hit(Lb)&((lc<8)|np.isin(lc,(14,15,16))))[0]: d.line(pt(np.asarray(LV[L['v0'][k]:L['v0'][k]+L['nv'][k],:2]).astype(float)),fill=(255,240,0) if lc[k] in(1,2,3,14,15) else (255,150,0) if lc[k] in(4,16) else (235,235,235),width=1)
        for k in np.nonzero(hit(Bb)&(hh>0))[0]: j,e=(int(q) for q in R[I['ring0'][k]]); p=pt(np.asarray(V[j:j+e])); d.line(p+[p[0]],fill=(255,30,30) if k==i else (0,230,255),width=2 if k==i else 1)
        o=Image.new('RGB',(3*s+10,s+34),'white'); [o.paste(z,(j*(s+2),0)) for j,z in enumerate((im[0],im[1],m))]; d=ImageDraw.Draw(o); q=at.get(i); lo,la=xy2ll(cx,cy); d.text((2,s+2),f'{i}  {g.area:.0f} m2  h {hh[i]:.1f}  {w} m wide  {float(lo):.5f} {float(la):.5f}',fill='black',font=fo); q is not None and d.text((2,s+17),f"main {q['cA']:.2f}  all {q['cB']:.2f}  closed {q['gB']:.2f}  bridge {q['gR']:.2f}  centreline {q['lB']:.0f} m",fill=(80,80,80),font=fo); ims.append(o)
    c=3; W_,H_=ims[0].size; o=Image.new('RGB',(c*W_,-(-len(ims)//c)*H_),'white'); [o.paste(z,((j%c)*W_,j//c*H_)) for j,z in enumerate(ims)]; o.save(sys.argv[2])
if cmd=='groups':
    O,a,b,city,g=groups(); w=b&~city&(O['gR']>=.6); print('A',a.sum(),'B city',(b&city).sum(),'B wall',(b&~city).sum(),'of these >=60 % on bridges',w.sum(),'%.0f m2'%O['area'][w].sum()); print('ground two-way',g.sum(),*O['row'][g]); print('B city',*O['row'][b&city])
if cmd=='list':
    from proj import xy2ll
    O,a,b,city,_=groups(); J=json.load(open(HERE+'/roads_check.json')); rw=O['row'].astype(int); why={}; keep=set(J['A_keep_ground'])|{int(k) for k in J['A_keep_other']}; miss=set(J['B_city_hide']+J['B_city_keep'])^(set(rw[b&city].tolist())-set(J['foshan_hide']))
    if miss: sys.exit(f'roads_check.json does not fit the scan, look again: {sorted(miss)}')
    why.update({i:1 for i in rw[a].tolist() if i not in keep}); why.update({i:3 for i in J['B_city_hide']}); why.update({i:4 for i in rw[b&~city&(O['gR']>=.6)].tolist() if i not in J['B_wall_keep']}); why.update({i:2 for i in J['foshan_hide']})
    r=np.array(sorted(why),'i4'); I,R,V=op('bld_items'),op('bld_rings'),op('bld_verts'); q=I[r]; P=[poly(I,R,V,int(i)) for i in r]; x,y=(np.array([getattr(p.centroid,c) for p in P]) for c in 'xy'); lo,la=xy2ll(x,y); at={int(o['row']):o for o in O}; f=pq.ParquetFile(D+'bld_ids.parquet'); off=0; S=[]
    for g in range(f.metadata.num_row_groups):
        m=f.metadata.row_group(g).num_rows; k=r[(r>=off)&(r<off+m)]-off; off+=m
        if len(k): S+=f.read_row_group(g).take(pa.array(k)).to_pylist()
    assert [s['i'] for s in S]==r.tolist() and (q['h']>0).all() and (q['lm']==0).all() and not any(s['csuid'] for s in S) and not np.isin(r,np.load(D+'bld_hidden.npy')['row']).any()
    sr=[int(at[i]['src']) if i in at else 1 if s['oid'] is None else 2 for i,s in zip(r.tolist(),S)]; sh=[float(at[i]['gB']) if i in at else None for i in r.tolist()]
    T=pa.table(dict(row=r,oid=pa.array([s['oid'] for s in S],pa.string()),source=[{1:'GlobalBuildingAtlas',2:'East Asian Buildings'}[z] for z in sr],x=np.round(x,1),y=np.round(y,1),lon=np.round(np.asarray(lo,float),6),lat=np.round(np.asarray(la,float),6),area=np.round([p.area for p in P],1),h=q['h'],reason=np.array([why[i] for i in r.tolist()],'u1'),on_road=pa.array(sh,pa.float32())))
    pq.write_table(T,D+'bld_hide.tmp'); os.replace(D+'bld_hide.tmp',D+'bld_hide.parquet'); np.save(D+'bld_hide.tmp.npy',r); os.replace(D+'bld_hide.tmp.npy',D+'bld_hide.npy')
    c=np.array(T['reason']); ar=np.array(T['area']); print(len(r),'rows %.0f m2'%ar.sum(),{k:(int((c==k).sum()),round(float(ar[c==k].sum()))) for k in(1,2,3,4)},'over 1000 m2',(ar>1000).sum(),'sources',np.bincount(sr))
