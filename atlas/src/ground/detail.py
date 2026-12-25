"""1:5000 detail: parallel attribute files for lines and areas, extra street-level points.
 ln_attr.npy (parallel to ln_items), ar_attr.npy (parallel to ar_items), pt_items.npy + pt_attr.npy (parallel) + pt_names.parquet, entrances.parquet
usage: detail.py <osm.pbf>   (run after build.py areas lines points)"""
import sys,os,json,re,subprocess,osmium,shapely,numpy as np,pyarrow as pa,pyarrow.parquet as pq
from scipy.spatial import cKDTree
A='/home/user/prd-atlas'; sys.path[:0]=[A+'/src/common',A+'/src/ground']; from build import save,num,PT,R,D,say; from classes import *; from proj import ll2xy
SRC=sys.argv[1]; TMP=R+'detail.osm.pbf'
def mk(s): return {k:i+1 for i,k in enumerate(s)}
SURF={**{k:1 for k in('asphalt','paved','chipseal','tartan','acrylic','rubber','artificial_turf')},**{k:2 for k in('concrete','concrete:plates','concrete:lanes','cement')},**{k:3 for k in('paving_stones','sett','cobblestone','bricks','brick','tiles','unhewn_cobblestone','granite','stone','metal_grid')},**{k:4 for k in('gravel','fine_gravel','compacted','dirt','ground','earth','unpaved','sand','mud','rock','pebblestone','grass','clay')},'wood':5,'metal':6}
PSURF={'grass':1,'artificial_turf':2,'asphalt':3,'concrete':4,'tartan':5,'acrylic':6,'clay':7,'sand':8,'rubber':5,'hard':4,'paved':4,'plastic':6,'wood':9,'dirt':7,'earth':7}
SPORT=mk(['basketball','soccer','tennis','badminton','running','volleyball','athletics','multi','table_tennis','futsal','golf','skateboard','baseball','bowls','gateball','cycling','roller_skating','equestrian','horse_racing','handball','shooting','archery','beachvolleyball','softball','pickleball','field_hockey','cricket','five-a-side','rugby','swimming','padel','climbing','fitness','other'])
SPORT.update(football=2,rugby_union=29,rugby_sevens=29,hockey=26,lawn_bowls=14,skating=17,karting=16,shot_put=7)
BAR=mk(['wall','fence','hedge','retaining_wall','city_wall','jersey_barrier'])
def lanes(t,ow,c):
    n=num(t.get('lanes'),0); f=num(t.get('lanes:forward'),0); b=num(t.get('lanes:backward'),0); src=1
    if n<1 and f+b>0: n=f+b
    if n<1: src=0; n={1:3,2:3,3:3,4:2,5:1,6:1,7:1,14:1,15:1,16:1,17:1}.get(c,0) if ow else {1:6,2:4,3:4,4:2,5:2,6:2,7:1,14:2,15:2,16:2,17:2}.get(c,0)
    n=min(n,16)
    if ow: return int(n),0,src
    if f<1 and b<1: f=np.ceil(n/2); b=n-f
    elif f<1: f=max(n-b,0)
    elif b<1: b=max(n-f,0)
    return int(min(f,15)),int(min(b,15)),src
def turn(s):
    """turn:lanes, left to right in driving direction, 4 bit per lane: bit0 left, bit1 through, bit2 right, bit3 merge/reverse"""
    v=0
    for i,l in enumerate((s or '').split('|')[:8]): v|=((1 if 'left' in l and 'merge' not in l else 0)|(2 if 'through' in l else 0)|(4 if 'right' in l and 'merge' not in l else 0)|(8 if 'merge' in l or 'reverse' in l else 0))<<(4*i)
    return v
LAT=np.dtype([('oneway','i1'),('lanes_f','u1'),('lanes_b','u1'),('lanes_src','u1'),('turn_f','u4'),('turn_b','u4'),('sidewalk','u1'),('surface','u1'),('covered','u1'),('conveying','i1'),('steps','u2'),('sub','u1'),('drive_left','u1'),('lit','u1')])
CROSS={'unmarked':1,'informal':1,'marked':2,'uncontrolled':2,'zebra':3,'traffic_signals':4,'pedestrian_signals':4}
def cross(t):
    c=CROSS.get(t.get('crossing'),0); m=t.get('crossing:markings') or ''; r=t.get('crossing_ref') or ''
    if m in('no',) : return 1 if c!=4 else 4
    if 'zebra' in m or r=='zebra': return 5 if c==4 else 3
    return c
def side():
    H=shapely.from_wkb(open(A+'/data/raw/buildings/hkb.wkb','rb').read()); T=pq.read_table(A+'/data/raw/ground/macau.parquet'); M=shapely.from_wkb(T['geom'][0].as_py()).buffer(60); return shapely.union(H,M)
def lines():
    I=np.load(D+'ln_items.npy',mmap_mode='r'); N=pq.read_table(D+'ln_names.parquet',columns=['osm_way_id'])['osm_way_id'].to_numpy(); O=np.zeros(len(I),LAT); od=np.argsort(N,kind='stable'); sn=N[od]
    f=pq.ParquetFile(R+'lines.parquet'); cls=np.asarray(I['cls'])
    for b in f.iter_batches(batch_size=100000,columns=['id','tags']):
        ids=b['id'].to_numpy(); p=np.searchsorted(sn,ids); p=np.minimum(p,len(sn)-1); ok=sn[p]==ids
        for z,s in zip(np.nonzero(ok)[0],b['tags'].filter(pa.array(ok)).to_pylist()):
            i=od[p[z]]; c=cls[i]; t=json.loads(s); g=t.get; o=O[i]
            if c<=8 or 14<=c<=18:
                w=g('oneway'); ow=w in('yes','1','true') or (c in(1,14) and w!='no') or g('junction') in('roundabout','circular'); o['oneway']=-1 if w=='-1' else int(ow)
                if c!=8: o['lanes_f'],o['lanes_b'],o['lanes_src']=lanes(t,ow or w=='-1',c); o['turn_f']=turn(g('turn:lanes:forward') or (g('turn:lanes') if ow or w=='-1' else None)); o['turn_b']=turn(g('turn:lanes:backward'))
                w=g('sidewalk') or ('both' if g('sidewalk:both') in('yes','separate') else None); a,b_=g('sidewalk:left') in('yes','separate'),g('sidewalk:right') in('yes','separate'); o['sidewalk']=dict(no=1,none=1,left=2,right=3,both=4,yes=4,separate=5).get(w,4 if a and b_ else 2 if a else 3 if b_ else 0)
            if c in(10,11,12,13):
                if g('footway') in('crossing',) or g('cycleway')=='crossing' or g('path')=='crossing': o['sub']=10+cross(t)
                elif g('footway')=='traffic_island': o['sub']=20
                elif g('footway')=='sidewalk': o['sub']=21
            if c in(40,41): o['sub']=BAR.get(g('barrier'),0)
            if c==46: o['sub']=2 if g('attraction')=='water_slide' else 1
            w=g('conveying'); o['conveying']=dict(forward=1,yes=1,backward=-1,reversible=2).get(w,0) if w else 0
            o['steps']=int(min(num(g('step_count'),0),60000)); o['surface']=SURF.get(g('surface'),0); o['covered']=int(g('covered') in('yes','roof','arcade','colonnade') or g('tunnel')=='building_passage'); o['lit']=dict(yes=1,no=2).get(g('lit'),1 if g('lit') else 0)
    dup=np.nonzero(sn[1:]==sn[:-1])[0]+1   # parts of one way (hkmerge.py): same attributes
    for z in dup: O[od[z]]=O[od[z-1]]
    if os.path.exists(R+'hk_ln_extra.npy') and (N<0).any():
        e=np.load(R+'hk_ln_extra.npy'); k=N<0; assert len(e)==len(O)
        for q in e.dtype.names: O[q][k]=e[q][k]
    S=side(); shapely.prepare(S); O['drive_left']=shapely.contains_xy(S,(I['x0']+I['x1'])/2.,(I['y0']+I['y1'])/2.); save('ln_attr.npy',O); r=(cls<=7)|((cls>=14)&(cls<=17)); say('ln_attr',len(O),'roads',int(r.sum()),'lanes tagged',int((O['lanes_src'][r]==1).sum()),'turn lanes',int((O['turn_f']>0).sum()),'drive left',int((O['drive_left'][r]>0).sum()),'covered foot',int((O['covered']&(cls==10)).sum()),'crossing ways',int(((O['sub']>=10)&(O['sub']<20)).sum()),'escalator/walkway',int((O['conveying']!=0).sum()))
AAT=np.dtype([('sport','u1'),('surface','u1'),('rot','f4'),('L','f4'),('W','f4'),('hoops','u1'),('lit','u1')])
def mrr(g):
    m=shapely.minimum_rotated_rectangle(g); o=[]
    for q in m:
        c=shapely.get_coordinates(q)
        if len(c)<4: o.append((0,0,0)); continue
        a,b=c[1]-c[0],c[2]-c[1]; la,lb=np.hypot(*a),np.hypot(*b); 
        if lb>la: a,la,lb=b,lb,la
        o.append((np.degrees(np.arctan2(a[1],a[0]))%180,la,lb))
    return np.array(o).reshape(-1,3)
def areas():
    I=np.load(D+'ar_items.npy',mmap_mode='r'); O=np.zeros(len(I),AAT); sd=np.asarray(I['seed']).astype('u8'); C=np.asarray(I['cls']); Rg=np.load(D+'ar_rings.npy',mmap_mode='r'); V=np.load(D+'ar_verts.npy',mmap_mode='r'); f=pq.ParquetFile(R+'areas.parquet'); M={}
    for b in f.iter_batches(batch_size=60000,columns=['id','tags']):
        for i,s in zip(b['id'].to_pylist(),b['tags'].to_pylist()):
            if '"pitch"' in s or '"track"' in s or '"playground"' in s or '"helipad"' in s or '"swimming_pool"' in s: M[(i*2654435761)&0xffffffff]=json.loads(s)
    k=np.nonzero(np.isin(C,(5,6,7,8,17,30,48,51,9)))[0]; k=k[np.isin(C[k],(5,6,7,8,17,48))]; g=np.array([shapely.Polygon(V[Rg[I['ring0'][i]][0]:Rg[I['ring0'][i]][0]+Rg[I['ring0'][i]][1]]) for i in k],object); r=mrr(g); O['rot'][k],O['L'][k],O['W'][k]=r.T
    for i in k:
        t=M.get(int(sd[i]))
        if not t: continue
        s=(t.get('sport') or '').split(';')[0].strip(); O['sport'][i]=SPORT.get(s,34 if s else 0); O['surface'][i]=PSURF.get(t.get('surface'),0); O['hoops'][i]=int(min(num(t.get('hoops'),0),20)); O['lit'][i]=t.get('lit')=='yes'
    save('ar_attr.npy',O); u,c=np.unique(O['sport'],return_counts=True); inv={v:k for k,v in reversed(list(SPORT.items()))}; say('ar_attr',len(O),{inv.get(int(a),'-'):int(b) for a,b in zip(u,c)})
PIT=np.dtype([('x','f4'),('y','f4'),('cls','u1'),('h','f4'),('seed','u4')]); PAT=np.dtype([('dir','f4'),('len','f4'),('wid','f4'),('sub','u1'),('q','u1')])
def points():
    os.path.exists(TMP) or subprocess.run(['osmium','tags-filter',SRC,'n/highway=crossing,traffic_signals,bus_stop,elevator,street_lamp','n/railway=subway_entrance,train_station_entrance','n/traffic_calming=island','n/playground','n/leisure=playground,picnic_table','n/barrier=bollard,gate,lift_gate,toll_booth','n/amenity=bench,ferry_terminal,shelter,post_box,telephone','n/aeroway=helipad','n/advertising','n/emergency=fire_hydrant','w/man_made=crane','w/aeroway=jet_bridge','w/amenity=shelter','w/playground','n/railway=station','n/public_transport=station','-o',TMP,'--overwrite'],check=True)
    I=np.load(D+'pt_items.npy'); NM=pq.read_table(D+'pt_names.parquet').to_pylist(); base=I[I['cls']<21]; NM={r['i']:r for r in NM if r['i']<len(base)}
    P=[];T=[];Wy=[];E=[];ST=[]; add=lambda o,c,t,**k:(P.append((o.location.lon,o.location.lat,c,num(t.get('height'),0.),(o.id*2654435761)&0xffffffff)),T.append((t,k)))
    for o in osmium.FileProcessor(TMP).with_locations():
        t={a.k:a.v for a in o.tags}; g=t.get
        if o.is_way():
            c=[(n.lon,n.lat) for n in o.nodes if n.location.valid()]
            if len(c)>1 and (g('man_made')=='crane' or g('aeroway')=='jet_bridge' or g('amenity')=='shelter' or g('playground')) : Wy.append((o.id,t,np.column_stack(ll2xy(*np.array(c).T))))
            continue
        if not o.is_node(): continue
        if g('railway') in('subway_entrance','train_station_entrance'): add(o,25 if g('railway')=='subway_entrance' else 26,t,sub=(1 if g('wheelchair')=='yes' else 0)|(2 if g('conveying') else 0))
        elif g('highway')=='crossing': add(o,21,t,sub=cross(t)|(16 if g('crossing:island') in('yes','both','right','left','lane','separate') or g('traffic_calming')=='island' else 0))
        elif g('traffic_calming')=='island': add(o,23,t)
        elif g('highway')=='traffic_signals': add(o,24,t)
        elif g('highway')=='bus_stop': add(o,28,t,sub=int(g('shelter')=='yes'))
        elif g('highway')=='elevator': add(o,27,t)
        elif g('amenity')=='ferry_terminal': add(o,29,t)
        elif g('barrier')=='bollard': add(o,30,t)
        elif g('barrier')=='toll_booth': add(o,31,t)
        elif g('barrier') in('gate','lift_gate'): add(o,32,t,sub=int(g('barrier')=='lift_gate'))
        elif g('aeroway')=='helipad': add(o,33,t)
        elif g('leisure')=='playground' or g('playground'): add(o,34,t,sub=PLAY.get(g('playground'),0))
        elif g('amenity')=='bench' or g('leisure')=='picnic_table': add(o,35,t,sub=int(g('leisure')=='picnic_table'))
        elif g('amenity')=='shelter': add(o,36,t)
        elif g('advertising'): add(o,37,t,sub=dict(billboard=1,board=2,totem=3,screen=4,sign=5).get(g('advertising'),0))
        elif g('emergency')=='fire_hydrant': add(o,38,t)
        elif g('amenity') in('post_box','telephone'): add(o,39,t,sub=int(g('amenity')=='telephone'))
        elif (g('railway')=='station' or g('public_transport')=='station') and (g('subway')=='yes' or g('station')=='subway' or g('light_rail')=='yes' or g('train')=='yes'): ST.append((o.location.lon,o.location.lat,g('name'),g('name:en')))
    X=np.zeros(len(P),PIT); a=np.array([p[:2] for p in P]); x,y=ll2xy(*a.T); X['x'],X['y']=x,y; X['cls']=[p[2] for p in P]; X['h']=[p[3] for p in P]; X['seed']=[p[4] for p in P]
    At=np.zeros(len(X),PAT); At['dir']=np.nan; At['q']=1; At['sub']=[k.get('sub',0) for _,k in T]; dr=np.array([num(t.get('direction')) for t,_ in T]); m=np.isfinite(dr); At['dir'][m]=(90-dr[m])%360
    # roads: direction and width at the node
    L=np.load(D+'ln_items.npy',mmap_mode='r'); V=np.load(D+'ln_verts.npy',mmap_mode='r'); Q=np.load(D+'ln_attr.npy',mmap_mode='r'); c=np.asarray(L['cls'])
    def verts(sel):
        s,n=L['v0'][sel].astype('i8'),L['nv'][sel].astype('i8'); k=np.repeat(s-np.r_[0,np.cumsum(n)[:-1]],n)+np.arange(n.sum()); w=np.repeat(sel,n); first=np.zeros(len(k),bool); first[np.r_[0,np.cumsum(n)[:-1]]]=True; last=np.zeros(len(k),bool); last[np.cumsum(n)-1]=True; p=np.asarray(V[k,:2],float); a=np.where(first[:,None],p,np.roll(p,1,0)); b=np.where(last[:,None],p,np.roll(p,-1,0)); d=b-a; return p,w,np.degrees(np.arctan2(d[:,1],d[:,0])),first,last
    rd=np.nonzero(((c<=8)|((c>=14)&(c<=17)))&((L['flags']&2)==0))[0]; rp,rw,ra,_,_=verts(rd); tr=cKDTree(rp); cr=np.nonzero(np.isin(X['cls'],(21,23,24,31,32)))[0]; d,j=tr.query(np.column_stack([X['x'],X['y']])[cr].astype(float),k=4,distance_upper_bound=0.8)
    for z,i in enumerate(cr):
        q=j[z][np.isfinite(d[z])]
        if len(q): b=q[np.argmax(L['width'][rw[q]])]; At['dir'][i]=ra[b]%180 if X['cls'][i]!=24 or not Q['oneway'][rw[b]] else ra[b]%360; At['len'][i]=L['width'][rw[b]]
    k=X['cls']==21; At['wid'][k]=4.0; At['wid'][k&((At['sub']&15)==4)]=3.6
    # bus stops: along the nearest road
    k=np.nonzero(np.isin(X['cls'],(28,36,37)))[0]; d,j=tr.query(np.column_stack([X['x'],X['y']])[k].astype(float),distance_upper_bound=40); o=np.isfinite(d)&~np.isfinite(At['dir'][k]); At['dir'][k[o]]=ra[j[o]]%180
    # crossing ways without a crossing node: intersection with roads
    cw=np.nonzero((c==10)&(Q['sub']>11)&(Q['sub']<20)&((L['flags']&3)==0))[0]; ln=lambda sel:np.array([shapely.LineString(np.asarray(V[L['v0'][i]:L['v0'][i]+L['nv'][i],:2],float)) for i in sel],object)
    g=ln(cw); near=rd[(c[rd]!=8)]; rt=ln(near); a_,b_=shapely.STRtree(rt).query(g,predicate='intersects'); ex=[]
    if len(a_):
        ip=shapely.get_point(shapely.points(shapely.get_coordinates(shapely.centroid(shapely.intersection(g[a_],rt[b_])))),0) if 0 else shapely.centroid(shapely.intersection(g[a_],rt[b_])); pc=shapely.get_coordinates(ip); kt=cKDTree(np.column_stack([X['x'],X['y']])[X['cls']==21].astype(float)); d,_=kt.query(pc); seen=[]
        for z in np.nonzero(d>7)[0]:
            r=rt[b_[z]]; s=shapely.line_locate_point(r,ip[z]); u=shapely.get_coordinates(shapely.line_interpolate_point(r,[max(s-1,0),min(s+1,r.length)])); an=np.degrees(np.arctan2(*(u[1]-u[0])[::-1]))%180; li=near[b_[z]]
            ex.append((pc[z][0],pc[z][1],21,0.,int(L['seed'][cw[a_[z]]]),an,float(L['width'][li]),4.0 if Q['sub'][cw[a_[z]]]!=14 else 3.6,int(Q['sub'][cw[a_[z]]]-10),1))
    # entrances: way in (from the node along the mapped stair / passage), station name
    k=np.nonzero(np.isin(X['cls'],(25,26)))[0]; ft=np.nonzero(np.isin(c,(10,12)))[0]; fp,fw,fa,f1,f2=verts(ft); j=cKDTree(fp).query_ball_point(np.column_stack([X['x'],X['y']])[k].astype(float),0.6); nd=0
    for i,q in zip(k,j):
        w=[((2 if L['flags'][fw[b]]&2 else 0)+(1 if c[fw[b]]==12 else 0),(fa[b]+(180 if f2[b] else 0))%360,float(Q['conveying'][fw[b]]!=0)) for b in q if f1[b] or f2[b]]
        if w and max(w)[0]>0: At['dir'][i]=max(w)[1]; At['sub'][i]|=4; nd+=1
    st=np.array([ll2xy(s[0],s[1]) for s in ST]); d,j=cKDTree(st).query(np.column_stack([X['x'],X['y']])[k].astype(float)); 
    ent=dict(i=k+len(base),x=X['x'][k],y=X['y'][k],kind=['metro' if q==25 else 'rail' for q in X['cls'][k]],ref=[T[i][0].get('ref') for i in k],name=[T[i][0].get('name') for i in k],name_en=[T[i][0].get('name:en') for i in k],station_near=[ST[a][2] if b<700 else None for a,b in zip(j,d)],station_near_en=[ST[a][3] if b<700 else None for a,b in zip(j,d)],station_dist=d.astype('f4'),dir_in=At['dir'][k],level=[T[i][0].get('level') for i in k],osm_name_tag_station=[T[i][0].get('station') for i in k])
    # polygons / lines: cranes, jet bridges, bus shelters
    if Wy:
        pg=np.array([shapely.convex_hull(shapely.LineString(w[2])) for w in Wy],object); r=mrr(np.array([shapely.buffer(p,.3) for p in pg],object)); ce=shapely.get_coordinates(shapely.centroid(pg))
        for (i,t,_),(an,l,w),(cx,cy) in zip(Wy,r,ce): ex.append((cx,cy,40 if t.get('man_made')=='crane' else 41 if t.get('aeroway')=='jet_bridge' else 36 if t.get('amenity')=='shelter' else 34,num(t.get('height'),0.),(i*2654435761)&0xffffffff,an,l,w,CRN.get(t.get('crane:type'),0) if t.get('man_made')=='crane' else PLAY.get(t.get('playground'),0),1))
    # tree rows: one tree every ~7 m along the mapped row
    tl=np.nonzero(c==43)[0]; tg=ln(tl)
    for i,q in zip(tl,tg):
        n=max(2,int(round(q.length/7))+1); u=shapely.get_coordinates(shapely.line_interpolate_point(q,np.linspace(0,q.length,n)))
        ex+=[(a,b,22,float(L['h'][i]),(int(L['seed'][i])+z*7919)&0xffffffff,np.nan,0.,0.,0,2) for z,(a,b) in enumerate(u)]
    Y=np.zeros(len(ex),PIT); Z=np.zeros(len(ex),PAT); e=np.array(ex,dtype=object)
    for n,z in(('x',0),('y',1),('cls',2),('h',3),('seed',4)): Y[n]=e[:,z]
    for n,z in(('dir',5),('len',6),('wid',7),('sub',8),('q',9)): Z[n]=e[:,z]
    B=np.zeros(len(base),PAT); B['dir']=np.nan; B['q']=1; F=np.concatenate([base,X,Y]); save('pt_attr.npy',np.concatenate([B,At,Z])); save('pt_items.npy',F)
    for z,(t,_) in enumerate(T):
        if any(t.get(n) for n in('name','name:en','ref')): NM[len(base)+z]=dict(i=len(base)+z,name=t.get('name'),name_en=t.get('name:en'),species=None,species_en=None,ref=t.get('ref'))
    k=sorted(NM); pq.write_table(pa.table(dict(i=pa.array(k,pa.uint32()),**{n:pa.array([NM[z].get(n) for z in k],pa.string()) for n in('name','name_en','species','species_en','ref')})),D+'pt_names.parquet.tmp',compression='zstd'); os.replace(D+'pt_names.parquet.tmp',D+'pt_names.parquet'); pq.write_table(pa.table(ent),D+'entrances.parquet.tmp'); os.replace(D+'entrances.parquet.tmp',D+'entrances.parquet')
    u,n=np.unique(F['cls'],return_counts=True); say('points',{PT[int(a)]:int(b) for a,b in zip(u,n)}); z=F['cls']==21; s=np.concatenate([B,At,Z])[z]; say('crossings sub',dict(zip(*[v.tolist() for v in np.unique(s['sub']&15,return_counts=True)])),'with road dir',int(np.isfinite(s['dir']).sum()),'refuge',int((s['sub']>=16).sum()),'entrances',len(k) and len(ent['i']),'with direction',nd,'ref',sum(r is not None for r in ent['ref']))
PLAY=mk(['slide','swing','structure','sandpit','climbingframe','springy','seesaw','roundabout','basketswing','zipwire','playhouse']); CRN=mk(['portal_crane','gantry_crane','floor-mounted_crane','tower_crane','travel_lift','ship_to_shore'])
if __name__=='__main__':
    for a in(sys.argv[2:] or ['lines','areas','points']): globals()[a]()
