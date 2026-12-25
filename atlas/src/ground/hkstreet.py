"""Hong Kong street layer from the official surveys packed in the user's project (docs/hktwin.md, docs/ground.md):
 hks_ar_* polygons, hks_ln_* lines, hks_pt_* points (same formats as ar_/ln_/pt_), hks_rp_* = points that replace OSM ones (hkmerge.py), hks_piers.npy.  usage: hkstreet.py"""
import sys,os,numpy as np,shapely,pyarrow as pa,pyarrow.parquet as pq
A='/home/user/prd-atlas'; sys.path[:0]=[A+'/src/ground',A+'/src/common']; import build; from build import AIT,LIT,D,say; from detail_types import PIT,PAT; from hktwin_dec import *; from pyproj import Transformer; from proj import ll2xy
_t=Transformer.from_crs(2326,4326,always_xy=True); PI=np.pi; nan=np.nan
def xy(p):
    """game plan metres (x east, z south) -> PRDTM"""
    p=np.asarray(p,float).reshape(-1,2); return np.column_stack(ll2xy(*_t.transform(p[:,0]+835000,820000-p[:,1])))
def turnxy(p,a):
    """direction a (radians, counter-clockwise from grid east) at p -> degrees in PRDTM"""
    p=np.asarray(p,float).reshape(-1,2); d=xy(p+10*np.column_stack([np.cos(a),-np.sin(a)]))-xy(p); return np.degrees(np.arctan2(d[:,1],d[:,0]))%360
def seedof(p): q=np.round(np.asarray(p)*4).astype('i8'); return (((q[:,0]*73856093)^(q[:,1]*19349663))&0xffffffff).astype('u4')
YEL={40,41,43}; DUAL={1,2,3,12,13,14,15,40}
def pw(c):
    w=.205 if c in(11,12,13,14,15) else .22 if 35<=c<=37 else .08 if c==178 else .11; return w*2.8 if c in DUAL else w
def write_polygons(PG,PC,PL):
    n0=len(PG); cnt=np.array([len(p) for p,_ in PG]); C=np.concatenate([p for p,_ in PG]); E=np.concatenate([e for _,e in PG]); X=xy(C); own=np.repeat(np.arange(n0),cnt)
    ends=np.nonzero(E)[0]; st=np.r_[0,ends[:-1]+1]; rc=ends-st+1; nx=np.arange(len(C))+1; nx[ends]=st; on=lambda v:np.abs(v/160-np.round(v/160))<1e-4
    seam=(on(C[:,0])&(np.abs(C[:,0]-C[nx,0])<1e-3))|(on(C[:,1])&(np.abs(C[:,1]-C[nx,1])<1e-3))
    ro=own[st]; r0=np.r_[0,np.cumsum(np.bincount(ro,minlength=n0))]; Y=X-X[st][np.repeat(np.arange(len(st)),rc)]; x,y=Y.T; ra=np.add.reduceat(x*y[nx]-x[nx]*y,st)/2; first=np.zeros(len(st),bool); first[r0[:-1]]=True
    fl=(first&(ra<0))|(~first&(ra>0)); area=np.bincount(ro,np.where(first,np.abs(ra),-np.abs(ra)),n0)
    if fl.any():   # contract: outer ring counter-clockwise, holes clockwise
        ix=np.arange(len(X))
        for r in np.nonzero(fl)[0]: a,b=st[r],ends[r]+1; ix[a:b]=ix[a:b][::-1]; q=seam[a:b][::-1].copy(); seam[a:b]=np.r_[q[1:],q[:1]]
        X=X[ix]
    I=np.zeros(n0,AIT); a=np.r_[0,np.cumsum(cnt)[:-1]]; I['x0']=np.minimum.reduceat(X[:,0],a);I['x1']=np.maximum.reduceat(X[:,0],a);I['y0']=np.minimum.reduceat(X[:,1],a);I['y1']=np.maximum.reduceat(X[:,1],a)
    I['ring0']=r0[:-1]; I['nring']=np.diff(r0); I['cls']=PC; I['pr']=np.select([PC==111,PC==112,PC==107],[92,93,91],90); I['area']=area; I['layer']=PL; I['seed']=seedof(X[a]); I['q']=np.where(PC==113,1,0)
    build.save('hks_ar_verts.npy',X.astype('f4')); build.save('hks_ar_rings.npy',np.column_stack([st,rc]).astype('u4')); build.save('hks_ar_items.npy',I); build.save('hks_ar_seam.npy',seam.astype('u1')); build.tileindex(I,'hks_ar'); say('polygons',n0,'rings turned',int(fl.sum()),'verts',len(X),'seam edges',int(seam.sum()),'km2',{int(c):round(float(area[PC==c].sum()/1e6),3) for c in np.unique(PC)},'negative',int((area<=0).sum()))
def write_lines(R):
    """rows (cls, width, code, phase or height, xz, z or None, q)"""
    n=len(R); cnt=np.array([len(r[4]) for r in R]); X=xy(np.concatenate([r[4] for r in R])); V=np.full((len(X),3),np.nan,'f4'); V[:,:2]=X; s=np.r_[0,np.cumsum(cnt)]
    for i,r in enumerate(R):
        if r[5] is not None: V[s[i]:s[i+1],2]=r[5]
    a=s[:-1]; I=np.zeros(n,LIT); I['x0']=np.minimum.reduceat(X[:,0],a);I['x1']=np.maximum.reduceat(X[:,0],a);I['y0']=np.minimum.reduceat(X[:,1],a);I['y1']=np.maximum.reduceat(X[:,1],a)
    for k,j in(('cls',0),('width',1),('lanes',2),('h',3)): I[k]=[r[j] for r in R]
    I['v0']=a; I['nv']=cnt; I['seed']=seedof(X[a]); build.save('hks_ln_verts.npy',V); build.save('hks_ln_items.npy',I); build.save('hks_ln_q.npy',np.array([r[6] for r in R],'u1')); build.tileindex(I,'hks_ln'); u,c=np.unique(I['cls'],return_counts=True); L=np.hypot(*np.diff(X,axis=0).T); L[s[1:-1]-1]=0; km=np.add.reduceat(np.r_[L,0],a)/1000; say('lines',n,'verts',len(V),{int(k):(int(m),round(float(km[I['cls']==k].sum()),1)) for k,m in zip(u,c)})
def write_points(rows,N,pre):
    """rows: x z cls h dir(rad ccw from grid east or nan) len wid sub q"""
    P=np.array(rows,float); X=xy(P[:,:2]); I=np.zeros(len(P),PIT); T=np.zeros(len(P),PAT); I['x'],I['y']=X.T; I['cls']=P[:,2]; I['h']=P[:,3]; I['seed']=seedof(X); T['dir']=nan; m=np.isfinite(P[:,4]); T['dir'][m]=turnxy(P[m,:2],P[m,4])
    for k,j in(('len',5),('wid',6),('sub',7),('q',8)): T[k]=P[:,j]
    build.save(pre+'_items.npy',I); build.save(pre+'_attr.npy',T); k=sorted(N); pq.write_table(pa.table(dict(i=pa.array(k,pa.uint32()),**{n:pa.array([N[z][j] for z in k],pa.string()) for j,n in enumerate(('name','name_en','species','ref'))})),D+pre+'_names.parquet',compression='zstd')
    u,c=np.unique(I['cls'],return_counts=True); say(pre,len(I),dict(zip(u.tolist(),c.tolist())),'names',len(N))
def main():
    PG=[];PC=[];PL=[];LN={};P={};last={}
    for key,L,s,p,ex in streetscape():
        if L<=3: PC.append(100+s if L==1 else 111 if L==2 else 112); PL.append(0); PG.append((p,ex)); L==1 and last.setdefault(key,[]).append(len(PG)-1)
        elif L==38:
            j=last[key][ex[0]]; assert PC[j]==110; PL[j]=s
        elif L in(16,17,18,21,22): LN.setdefault(L,[]).append((s,p,ex))
        else: P.setdefault(L,[]).append((s,p[0],ex))
    say('decoded'); R=[(121 if s in YEL else 120,pw(s),s,ph/50.,p,None,0) for s,p,ph in LN[16]]
    R+=[(122,.11,0,0.,p,None,0) for s,p,_ in LN[17]]+[(124 if s==2 else 123,.12 if s==2 else .06,s,.7 if s==2 else 1.1,p,None,0) for s,p,_ in LN[18]]+[(125,.3,0,.65,p,None,0) for s,p,_ in LN[21]]+[(126,.3,0,0.,p,None,0) for s,p,_ in LN[22]]
    for key,k,s,f,i,a,b,nm,p,ex in features('estates'):
        if s in(1,2,3) and len(p)>1: R.append((128+s,.2 if s==1 else .08,0,0.,p[:,[0,2]],None,1))
    Q=[(k,p) for key,k,s,f,i,a,b,nm,p,ex in features('quays') if k in(86,87,88)]
    for k0,cl,w,h in((86,127,.6,0.),(88,128,.06,1.1)):   # join the 5 m pieces of each sea wall
        g=[np.round(p.astype(float),2) for k,p in Q if k==k0]; nz={(x,z):y for p in g for x,y,z in p.tolist()}; m=shapely.get_parts(shapely.line_merge(shapely.multilinestrings([shapely.LineString(p[:,[0,2]]) for p in g if np.ptp(p[:,[0,2]],0).max()>0])))
        for l in m: c=shapely.get_coordinates(l); R.append((cl,w,0,h,c,np.array([nz.get(tuple(t),nan) for t in c.tolist()])+HKPD,1))
        say('sea walls' if k0==86 else 'boardwalk railings',len(g),'->',len(m),'km',round(sum(l.length for l in m)/1000,1))
    T3=np.concatenate([p for k,p in Q if k==87]).reshape(-1,3,3).astype(float); u=shapely.union_all(shapely.polygons(T3[:,:,[0,2]]),grid_size=.01)
    for g in shapely.get_parts(u):
        if g.area<3: continue
        g=shapely.simplify(g,.1); rr=[np.array(r.coords)[:-1] for r in [g.exterior,*g.interiors]]; PG.append((np.concatenate(rr),np.concatenate([np.r_[np.zeros(len(r)-1,bool),True] for r in rr]))); PC.append(113); PL.append(0)
    write_polygons(PG,np.array(PC,'u1'),np.array(PL,'i1')); write_lines(R); del PG,R,LN
    rows=[];N={}
    for s,p,a in P[32]: rows.append((*p,50,0,a*2*PI/65536,0,0,s,0))
    for s,p,nm in P[35]: z=nm.split('|'); N[len(rows)]=(z[0] if len(z)>1 else None,z[-1],None,None); rows.append((*p,51,0,-s*2*PI/256,2.5,0,0,1))
    rows+=[(*p,53 if s else 52,0,nan,0,0,0,0) for s,p,_ in P[36]]; write_points(rows,N,'hks_pt')
    rows=[(*p,3,s*.25,nan,sp*.25,tr*.006,kd,0) for s,p,(sp,tr,kd) in P[37]];N={}
    for key,k,s,f,i,a,b,nm,p,ex in features('parks'):
        if k==70: N[len(rows)]=(None,None,nm or None,None); rows.append((p[0,0],p[0,2],3,a,nan,b,f/1000.,s,2))
    lim={(x,z):h for x,z,h in struct.iter_unpack('<iif',dict(pages('highways'))[1000,1])}; pp,yaw,mod,rch,lev,lab=luminaires(); arm=[1.63,1.08,.61,0.]
    def serial(q):
        s=''
        while q>0: q-=1; s='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'[q%37]+s; q//=37
        return s
    for j in range(len(pp)): N[len(rows)]=(None,None,None,serial(int(lab[j]))); ok=lev[j]<5; rows.append((*pp[j],10,lim.get((round(pp[j,0]*100),round(pp[j,1]*100)),0.),PI/2-yaw[j]*2*PI/256 if ok else nan,arm[rch[j]] if ok else 0.,0,int(mod[j]),0))
    for s,p,a in P[33]: rows.append((*p,24,0,a*2*PI/65536,0,0,s,0))
    for key,k,s,f,i,a,b,nm,p,ex in features('stops'): N[len(rows)]=(None,None,None,nm[:240] or None); rows.append((p[0,0],p[0,2],28,0,nan,0,0,(f&7)|(s<<3),1))
    write_points(rows,N,'hks_rp')
    d=dict(pages('grade'))[1000,0]; o=0; Q=[]
    while o<len(d):
        i,ph,kd,n=struct.unpack_from('<IfHH',d,o); o+=12
        for _ in range(n): Q.append((i,ph,kd,*struct.unpack_from('<3f3h5H',d,o))); o+=28
    Q=np.array(Q,float); an=Q[:,6]*1e-4; post=Q[:,[3,5]]+np.column_stack([np.cos(an),np.sin(an)])*(Q[:,8]*.001)[:,None]
    I=np.zeros(len(Q),[('x','f4'),('y','f4'),('z_top','f4'),('dir','f4'),('width','f4'),('depth','f4'),('span','f4'),('kind','u1'),('osm_id32','u4'),('q','u1')]); I['x'],I['y']=xy(post).T; I['z_top']=Q[:,4]-Q[:,13]*.001+HKPD; I['dir']=turnxy(Q[:,[3,5]],-an)
    for k,j in(('width',9),('depth',10),('span',11)): I[k]=Q[:,j]*.001
    I['kind']=Q[:,2]; I['osm_id32']=Q[:,0]; I['q']=2; build.save('hks_piers.npy',I); say('piers road/walkway/metro/light rail/station',np.bincount(I['kind']).tolist(),'width',np.percentile(I['width'],[5,50,95]).round(2),'z_top',np.percentile(I['z_top'],[1,50,99]).round(1))
if __name__=='__main__': main()
