"""after a repair of the terrain outside Hong Kong without a full rebuild: ground column of rail_verts / rail_phys, and the height of surface tracks that rested on the old ground.
Rule of zsolve.py: a railway at grade follows the mean ground over 700 m of track. Old and new height therefore differ by the mean of the ground change over the same 700 m, fading to nothing
within 300 m of a tunnel, viaduct or bridge, and at stations. Tunnels, viaducts, bridges and everything in Hong Kong keep their heights. Trams and light rail lie on the ground itself (mean over 60 m).
Usage: reground_main.py <in dir> <out dir>; reads data/raw/terrain/hkfix/change_main_10m.tif (new minus old ground); report -> data/raw/rail/reground_main.json, all changed points -> reground_main_points.tsv"""
import sys,json,math,datetime,collections
import numpy as np, rasterio, shapely
import scipy.sparse as sp
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree
import zsolve as Z
D='/home/user/prd-atlas/data/derived/'; R='/home/user/prd-atlas/data/raw/rail/'; CH='/home/user/prd-atlas/data/raw/terrain/hkfix/change_main_10m.tif'; F=('rail_verts.npy','rail_vattr.npy','rail_phys.npy','rail_phys_attr.npy')
class Blocks:
    """cell values of a large raster, read block by block and kept; same call as zsolve.Raster"""
    def __init__(s,f,B=1024): s.d=rasterio.open(f); s.t=s.d.transform; s.nd=s.d.nodata; s.B=B; s.c={}; s.a=np.empty(s.d.shape+(0,))      # a: only its shape is asked for
    def __call__(s,x,y,dx=0,dy=0):
        x=np.asarray(x,float)+dx; y=np.asarray(y,float)+dy; c=np.clip(((x-s.t.c)/s.t.a).astype(int),0,s.d.width-1); r=np.clip(((y-s.t.f)/s.t.e).astype(int),0,s.d.height-1); k=(r//s.B)*100000+c//s.B; o=np.empty(x.shape,s.d.dtypes[0])
        for q in np.unique(k):
            if q not in s.c: s.c[q]=s.d.read(1,window=rasterio.windows.Window(int(q%100000)*s.B,int(q//100000)*s.B,min(s.B,s.d.width-int(q%100000)*s.B),min(s.B,s.d.height-int(q//100000)*s.B)))
            i=k==q; o[i]=s.c[q][r[i]%s.B,c[i]%s.B]
        return o
hongkong=lambda x,y:(x>12000)&(x<72000)&(y<-42500)&(y>-90000)&(y+42500<(x-39000)*.28+1500)          # as in zsolve.py
def strokes(PH,PV):
    """physical tracks joined at their ends to through-running chains: [[(object, reversed)...]...]"""
    E=collections.defaultdict(list); d={}
    for i,o in enumerate(PH):
        P=PV[o['v0']:o['v0']+o['nv'],:2].astype(float)
        for e,(a,b) in enumerate(((P[0],P[min(3,len(P)-1)]),(P[-1],P[max(len(P)-4,0)]))): v=b-a; d[i,e]=v/max(np.hypot(*v),1e-9); E[o['ends'][e]].append((i,e))
    J={}
    for n,L in E.items():
        for c,p,q in sorted((float(d[p]@d[q]),p,q) for k,p in enumerate(L) for q in L[k+1:]):
            if c<-.94 and p not in J and q not in J: J[p]=q; J[q]=p
    seen=set(); out=[]
    for i in range(len(PH)):
        if i in seen: continue
        a=(i,0); k=0
        while a in J and k<9999 and J[a][0]!=i: a=(J[a][0],1-J[a][1]); k+=1
        c=[]; at=a
        while at[0] not in seen:
            seen.add(at[0]); c.append((at[0],at[1]==1)); e=(at[0],1-at[1])
            if e not in J: break
            at=J[e]
        out.append(c)
    return out
def main(I,O):
    J=json.load(open(I+'/rail.json')); V,A,PV,PA=[np.load(I+'/'+f) for f in F]; PV0=PV.copy(); V0=V.copy(); PH=[dict(o,ends=o.get('ends') or [f'{i}a',f'{i}b']) for i,o in enumerate(J['phys'])]; chg0=Blocks(CH); chg=lambda x,y:np.where((np.asarray(x)>=-150000)&(np.asarray(x)<135000)&(np.asarray(y)>-120000)&(np.asarray(y)<=120000),chg0(x,y),0.); dem,lc=Blocks(D+'dem_30.tif'),Blocks(D+'landcover_10.tif'); Z._HK['hk']=Blocks(D+'dem_hk5.tif'); d10=Blocks(D+'dem_10.tif'); rep={}
    x,y=PV[:,0].astype(float),PV[:,1].astype(float); off=[(0,0)]+[(7*math.cos(a),7*math.sin(a)) for a in np.arange(8)*math.pi/4]; hk=hongkong(x,y); dg=np.where(hk,0,chg(x,y)).astype(float); near=np.max([np.abs(np.where(hk,0,chg(x+i,y+j))) for i,j in off],axis=0)
    # ----- height of the tracks at grade
    delta=np.zeros(len(PV)); grade=dict(rail=.022,subway=.034,light_rail=.055,tram=.07)
    for c in strokes(PH,PV):
        ix=np.concatenate([np.arange(PH[i]['v0'],PH[i]['v0']+PH[i]['nv'])[::-1 if r else 1] for i,r in c])
        if not (np.abs(dg[ix])>.05).any(): continue
        P=PV[ix]; st=np.concatenate([np.r_[(q:=PA[PH[i]['v0']:PH[i]['v0']+PH[i]['nv']-1,0][::-1 if r else 1]),q[-1]] for i,r in c]); s=np.r_[0,np.cumsum(np.hypot(*np.diff(P[:,:2].astype(float),axis=0).T))]; kind=PH[c[0][0]]['rail']; W=350. if kind in('rail','subway') else 30.
        u=np.arange(0,s[-1]+5,5.); keep=np.r_[True,np.diff(s)>1e-6]; g=np.interp(u,s[keep],dg[ix][keep]); C=np.r_[0,np.cumsum(g)]; k=int(W/5); lo=np.clip(np.arange(len(u))-k,0,len(u)); hi=np.clip(np.arange(len(u))+k+1,0,len(u)); m=(C[hi]-C[lo])/(hi-lo)
        fix=~np.isin(st,(0,3))|~np.isin(np.r_[st[0],st[:-1]],(0,3)); f=np.ones(len(u))
        if fix.any(): f=np.clip(np.abs(u[:,None]-s[fix][None]).min(1)/300,0,1) if fix.sum()<4000 else np.clip(cKDTree(s[fix][:,None]).query(u[:,None])[0]/300,0,1)
        v=np.interp(s,u,m*f); v[fix]=0; delta[ix]=v
    # one height where chains meet: smoothing over the network (150 m), with nothing at tunnels, viaducts and in Hong Kong
    no=np.arange(len(PV)); first={}
    for o in PH:
        for e,v in zip(o['ends'],(o['v0'],o['v0']+o['nv']-1)): no[v]=first.setdefault(e,v)
    a=np.concatenate([np.arange(o['v0'],o['v0']+o['nv']-1) for o in PH]); l=np.maximum(np.hypot(*(PV[a+1,:2]-PV[a,:2]).astype(float).T),.5); hit=cKDTree(PV[delta!=0,:2]).query(PV[a,:2],distance_upper_bound=1500.)[0]<1500 if (delta!=0).any() else np.zeros(len(a),bool); a,l=a[hit],l[hit]
    u,q=np.unique(np.r_[no[a],no[a+1]],return_inverse=True); i,j=q[:len(a)],q[len(a):]; n=len(u); mass=np.bincount(i,l/2,n)+np.bincount(j,l/2,n); rhs=np.bincount(i,l/2*delta[a],n)+np.bincount(j,l/2*delta[a+1],n); K=150.**2/l
    up=~np.isin(PA[a,0],(0,3)); pin=np.zeros(n); np.add.at(pin,i[up],1e6); np.add.at(pin,j[up],1e6); pin[hongkong(x[u],y[u])]+=1e6
    M=sp.csc_matrix((np.r_[K,K,-K,-K],(np.r_[i,j,i,j],np.r_[i,j,j,i])),shape=(n,n))+sp.diags(mass+pin); r=spsolve(M,rhs); delta[:]=0; delta[a]=r[i]; delta[a+1]=r[j]
    delta[hk]=0; delta[np.abs(delta)<.02]=0; PV[:,2]+=delta.astype('f4')
    # ----- the same on the tracks per line
    ch=np.flatnonzero(delta); vx,vy=V[:,0].astype(float),V[:,1].astype(float); mv=0
    if len(ch):
        seg=[]; val=[]
        for i in np.unique(np.searchsorted([o['v0'] for o in PH],ch,'right')-1):
            o=PH[i]; q=np.arange(o['v0'],o['v0']+o['nv']); seg+=[shapely.LineString(PV[[a,b],:2].astype(float)) for a,b in zip(q,q[1:])]; val+=list(zip(delta[q],delta[q[1:]]))
        T=shapely.STRtree(seg); p=shapely.points(vx,vy); a,b=T.query(p,predicate='dwithin',distance=.6); d=shapely.distance(p[a],np.array(seg)[b]); o=np.lexsort((d,a)); a,b=a[o],b[o]; f=np.r_[True,np.diff(a)>0]; a,b=a[f],b[f]; e=shapely.line_locate_point(np.array(seg)[b],p[a],normalized=True); w=np.array(val)[b]; z=w[:,0]*(1-e)+w[:,1]*e; dq,iq=cKDTree(PV0[:,:3]).query(V[a,:3]); z=np.where(dq<.02,delta[iq],z)      # line tracks use the same points
        same=np.isin(A[a,0],(0,3)); V[a[same],2]+=z[same].astype('f4'); mv=int((np.abs(z[same])>.02).sum())
    # ----- ground column: where the terrain changed at the point, on viaducts also in the surroundings (low_ground of zsolve.py)
    for n,B,S in(('rail_verts',V,A[:,0]),('rail_phys',PV,PA[:,0])):
        x_,y_=B[:,0].astype(float),B[:,1].astype(float); h=hongkong(x_,y_); el=np.isin(S,(2,4))|np.isin(np.r_[S[:1],S[:-1]],(2,4)); m=np.abs(chg(x_,y_))>.05
        for i in(-30,0,30):
            for j in(-30,0,30): m|=np.abs(chg(x_+i,y_+j))>.05
        for i in(-90,0,90):
            for j in(-90,0,90): m|=el&(np.abs(chg(x_+i,y_+j))>.05)
        k=np.flatnonzero(m&~h); g,_,wat=Z.ground(x_[k],y_[k],dem,lc); i=np.flatnonzero(el[k]&~wat); low=Z.low_ground(x_[k][i],y_[k][i],g[i],dem,lc,30.,3); q=g[i]-low>3; g[i[q]]=low[q]; o=B[k,3].copy(); B[k,3]=g; rep[n]=dict(ground_points=len(k),ground_changed=int((np.abs(g-o)>.05).sum()),over_1m=int((np.abs(g-o)>1).sum()))
    # ----- numbers
    g=d10(x,y).astype(float); s=PA[:,0]; at=(near>1); sf=at&np.isin(s,(0,3)); e0,e1=PV0[:,2]-g,PV[:,2]-g; rep['checked']=int(at.sum()); rep['by_structure']={k:int((at&(s==i)).sum()) for i,k in enumerate(('surface','tunnel','viaduct','embankment or cutting','bridge over water'))}
    rep['surface']=dict(at_change=int(sf.sum()),off_by_1_7m=int((sf&(np.abs(e0-.8)>1.7)).sum()),off_after=int((sf&(np.abs(e1-.8)>1.7)).sum()),floating=int((sf&(e0>1.7)).sum()),floating_after=int((sf&(e1>1.7)).sum()),sunk=int((sf&(e0<-.9)).sum()),sunk_after=int((sf&(e1<-.9)).sum()))
    m=delta!=0; rep['height_changed']=dict(points=int(m.sum()),line_points=mv,over_0_5m=int((np.abs(delta)>.5).sum()),over_1m=int((np.abs(delta)>1).sum()),least=round(float(delta.min()),2),most=round(float(delta.max()),2)); w=[]
    for o in PH:
        q=slice(o['v0'],o['v0']+o['nv'])
        if not m[q].any(): continue
        l=np.maximum(np.hypot(*np.diff(PV[q,:2].astype(float),axis=0).T),5.); a,b=np.abs(np.diff(PV0[q,2]))/l,np.abs(np.diff(PV[q,2]))/l; w.append((round(float((b-a).max()),4),round(float(b.max()),4),o['rail'],PV[o['v0'],:2].round().tolist()))
    rep['gradient']=dict(steeper_than_limit=[q for q in w if q[1]>grade.get(q[2],.03)+.001 and q[0]>.0005],largest_increase=max(w)[0] if w else 0)
    assert np.array_equal(PV0[hk],PV[hk]) and np.array_equal(V0[hongkong(vx,vy)],V[hongkong(vx,vy)]); T=cKDTree(PV[ch,:2]) if len(ch) else None
    for q in J['stations']:                                       # stops beside a corrected track
        for l in q['lines']:
            for t in l.get('stops',[])+l.get('leaving',[]):
                p=t.get('xy')
                if p and T is not None and T.query(p)[0]<15: rep.setdefault('stops_to_check',[]).append((q['zh'],l['line']))
    k=np.flatnonzero((PV[:,2]!=PV0[:,2])|(np.abs(PV[:,3]-PV0[:,3])>.05)); np.savetxt(R+'reground_main_points.tsv',np.c_[k,PV0[k][:,[0,1,2]],PV[k,2],PV0[k,3],PV[k,3]],fmt=['%d']+['%.2f']*6,delimiter='\t',header='row of rail_phys, x, y, rail height before, after, ground before, after',comments='# ')
    J['meta']['reground_main']=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ')
    for f,B in zip(F,(V,A,PV,PA)): np.save(O+'/'+f,B)
    json.dump(J,open(O+'/rail.json','w'),ensure_ascii=False,separators=(',',':')); json.dump(rep,open(R+'reground_main.json','w'),indent=1,ensure_ascii=False); print(json.dumps(rep,indent=1,ensure_ascii=False)); return delta
if __name__=='__main__': main(*sys.argv[1:3])
