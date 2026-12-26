"""Jiangmen-Zhanjiang line beyond x = -150 km, down to x = -158.7 km (south-west edge of the rotated sheets): new tracks appended, heights of the
part already mapped beyond the old edge solved again on real terrain (before: clamped edge values). Everything else in the arrays stays.
NOT in the pipeline and not used: tried on the old terrain only (course fine, heights not valid); needs a terrain model that reaches x = -158.7 km.
Usage: edgerail.py <in dir> <out dir> <dem.tif> <landcover.tif>"""
import sys,os,json,math,pickle,collections,datetime
import numpy as np, shapely
from scipy.interpolate import CubicSpline
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
sys.path.insert(0,'/home/user/prd-atlas/src/common'); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from proj import ll2xy
from zsolve import Raster,ground
R='/home/user/prd-atlas/data/raw/rail/'; F=('rail_verts.npy','rail_vattr.npy','rail_phys.npy','rail_phys_attr.npy'); XE=-158700.
cum=lambda X:np.r_[0,np.cumsum(np.hypot(*np.diff(X[:,:2],axis=0).T))]
def chain(W,G,start,first):
    """OSM ways westwards from a node: points, node ids, structure per segment"""
    cur=first; P=[];ID=[];K=[]; seen=set(); at=start
    while cur and cur not in seen:
        seen.add(cur); nd,t=W[cur]; k=[q[0] for q in nd].index(at) if at in [q[0] for q in nd] else 0; X=[np.array(ll2xy(a,b),float) for _,a,b in nd]; o=range(k,len(nd)) if X[-1][0]<X[0][0] else range(k,-1,-1); o=list(o); st=1 if t.get('tunnel') else 2 if t.get('bridge') else 0
        for j in o:
            if P and ID[-1]==nd[j][0]: continue
            P.append(X[j]); ID.append(nd[j][0]); K.append(st)
        at=ID[-1]
        if P[-1][0]<XE: break
        n=[w for w in G[at] if w not in seen]; cur=n[0] if n else None
    return np.array(P),ID,np.array(K[1:])
def ease(q,Y,c,N):
    """smooth course through sparse mapped points: least change of curvature, points held within a metre or two; start and its direction stay"""
    from scipy.sparse import csr_matrix,diags; from scipy.sparse.linalg import spsolve
    n=len(q); h=15.; D=diags([-1.,3.,-3.,1.],[0,1,2,3],shape=(n-3,n)); sel=[i for i in range(len(c)) if c[i]>=c[4]]; r=[];k=[];v=[]
    for m,i in enumerate(sel): j=min(int(np.searchsorted(q,c[i],side='right')-1),n-2); f=(c[i]-q[j])/(q[j+1]-q[j]); r+=[m,m]; k+=[j,j+1]; v+=[1-f,f]
    B=csr_matrix((v,(r,k)),shape=(len(sel),n)); fix=csr_matrix((np.ones(3),([0,1,2],[0,1,2])),shape=(3,n)); fy=Y[:3]
    for lam in(3e4,6e4,1e5,2e5,3e5,5e5,7e5,1e6,1.5e6,2e6,3e6,1e7):
        M=lam*(D.T@D)+B.T@B+1e6*fix.T@fix; Z=np.column_stack([spsolve(M.tocsc(),B.T@N[sel][:,a]+1e6*fix.T@fy[:,a]) for a in(0,1)]); u=np.gradient(Z,axis=0); a=np.unwrap(np.arctan2(u[:,1],u[:,0])); rad=1/np.abs(np.gradient(a,q))[3:-3].max(); off=np.hypot(*(B@Z-N[sel]).T).max()
        if rad>2000: break
    print('  smoothing',lam,'smallest radius %.0f m, mapped points moved by at most %.1f m'%(rad,off)); return Z
def main(I,O,dem,lc):
    J=json.load(open(I+'/rail.json')); V,A,PV,PA=[np.load(I+'/'+f) for f in F]; T=J['tracks']; PH=J['phys']; ST={s['id']:s for s in J['stations']}; dem,lc=Raster(os.path.abspath(dem)),Raster(os.path.abspath(lc))
    OW,_,_=pickle.load(open(R+'osm.pkl','rb')); W={w:v for w,v in OW.items() if v[1].get('name')=='深湛线' and v[1].get('railway')=='rail' and not v[1].get('service') and len(v[0])>1}; G=collections.defaultdict(list)
    for w,(nd,t) in W.items(): G[nd[0][0]].append(w); G[nd[-1][0]].append(w)
    pi=next(i for i,p in enumerate(J['paths']) if p['line']=='JZH'); end=[np.asarray(V[T[i]['v0']:T[i]['v0']+T[i]['nv']],float) for i in(J['paths'][pi]['dirs'][0]['tracks'][-1][0],J['paths'][pi]['dirs'][1]['tracks'][0][0])]; end[1]=end[1][::-1]      # both seen westwards
    out=[]
    for d in(0,1):
        e=end[d][-1]; i=next(i for i,o in enumerate(PH) if o['name']=='深湛线' and o['kind']=='main' and any(math.dist(PV[o['v0']+(o['nv']-1)*k,:2],e[:2])<1 for k in(0,1)) and PV[o['v0']:o['v0']+o['nv'],0].min()<-153000 and PV[o['v0']:o['v0']+o['nv'],0].max()<-149990); o=PH[i]; fwd=math.dist(PV[o['v0'],:2],e[:2])<1; X=np.asarray(PV[o['v0']:o['v0']+o['nv']],float)[::1 if fwd else -1]; Q=np.asarray(PA[o['v0']:o['v0']+o['nv']])[::1 if fwd else -1]; node=o['ends'][1 if fwd else 0]
        w0=next(w for w in G if w==node) if node in G else None; first=[w for w,(nd,t) in W.items() if node in [q[0] for q in nd]]; first=min(first,key=lambda w:min(ll2xy(q[1],q[2])[0] for q in W[w][0])); P,ID,K=chain(W,G,node,first)
        s=cum(X); back=np.column_stack([np.interp(s[-1]-np.array([400.,300.,200.,100.]),s,X[:,k]) for k in(0,1)]); N=np.vstack([back,X[-1:,:2],P[1:]]); c=np.r_[0,np.cumsum(np.hypot(*np.diff(N,axis=0).T))]; sp=CubicSpline(c,N,bc_type='natural'); q=np.arange(c[4],c[-1],15.); q=np.r_[q,c[-1]] if c[-1]-q[-1]>1 else q; Y=ease(q,sp(q),c,N); k=np.clip(np.searchsorted(c[4:],q,side='right')-1,0,len(K)-1); dv=shapely.distance(shapely.points(Y),shapely.LineString(N)); u=np.gradient(Y,axis=0); h=np.unwrap(np.arctan2(u[:,1],u[:,0])); r=1/np.maximum(np.abs(np.gradient(h,q)),1e-9); print('direction',d,'physical track',i,'new %.0f m'%(c[-1]-c[4]),'end',Y[-1].round(),'curve against mapped points: max %.1f m, smallest radius %.0f m'%(dv.max(),r[2:-2].min()))
        out.append(dict(i=i,fwd=fwd,old=X,oq=Q,new=Y,k=K[k],node=ID[-1],start=node))
    # one height profile for both tracks, along the first
    o=out[0]; C=np.vstack([o['old'][:,:2],o['new'][1:]]); kc=np.r_[np.where(o['oq'][:,0]==2,2,0),o['k'][1:]]; sc=cum(C); s=np.arange(0,sc[-1],20.); X=np.column_stack([np.interp(s,sc,C[:,k]) for k in(0,1)]); st=kc[np.minimum(np.searchsorted(sc,s),len(kc)-1)]; g=ground(X[:,0],X[:,1],dem,lc)[0]
    E=end[0]; se=cum(E); z0=E[-1,2]; m0=(E[-1,2]-np.interp(se[-1]-200,se,E[:,2]))/200; n=len(s); mid=np.array([st[max(0,j-2):j+3].min()==1 if st[j]==1 else False for j in range(n)]); L=[];b=[]
    # unknowns z, u (distance from target), v (missing clearance), w (change of gradient)
    rows=[];cols=[];val=[]; m=0
    def le(ix,co,rhs):
        nonlocal m
        for a,c_ in zip(ix,co): rows.append(m);cols.append(a);val.append(c_)
        b.append(rhs); m+=1
    sta=(np.abs(X[:,0]+150643)<220)&(np.abs(X[:,1]+89417)<330)                                                   # Dahuai station: nearly level
    for j in range(n):
        t=g[j]+(1. if st[j]==0 else 9. if st[j]==2 else -15.); le((j,n+j),(1,-1),t); le((j,n+j),(-1,-1),-t)
        if st[j]==2: le((j,2*n+j),(-1,-1),-(g[j]+6.))
        if mid[j]: le((j,2*n+j),(1,-1),g[j]-9.)
        if j: a=(.0025 if sta[j] else .018)*20; le((j,j-1),(1,-1),a); le((j-1,j),(1,-1),a)
        if 0<j<n-1: c_=20.*20/12000; le((j-1,j,j+1),(1,-2,1),c_); le((j-1,j,j+1),(-1,2,-1),c_); le((j-1,j,j+1,3*n+j),(1,-2,1,-1),0.); le((j-1,j,j+1,3*n+j),(-1,2,-1,-1),0.)
    cost=np.r_[np.zeros(n),np.where(st==0,1.,np.where(st==2,.15,.02)),np.full(n,8.),np.full(n,60.)]; eq=coo_matrix(([1,1,-1],([0,1,1],[0,1,0])),shape=(2,4*n)); r=linprog(cost,A_ub=coo_matrix((val,(rows,cols)),shape=(m,4*n)),b_ub=b,A_eq=eq,b_eq=[z0,m0*20],bounds=[(None,None)]*n+[(0,None)]*(3*n),method='highs'); assert r.status==0,r.message
    z=r.x[:n]; print('height profile: gradient max %.2f %%, on the ground |z-ground| median %.1f p95 %.1f max %.1f, viaduct above ground %.1f..%.1f, tunnel deepest %.1f, start gradient %.2f %%'%(np.abs(np.diff(z)).max()/20*100,*np.percentile(np.abs(z-g)[st==0],[50,95,100]),(z-g)[st==2].min(),(z-g)[st==2].max(),(z-g)[st==1].min() if (st==1).any() else 0,m0*100)); print('  every 500 m, track / ground',[(round(float(a),1),round(float(c_),1)) for a,c_ in zip(z[::25],g[::25])])
    line=shapely.LineString(C); Zat=lambda P:np.interp(shapely.line_locate_point(line,shapely.points(P[:,:2])),sc,np.interp(sc,s,z)); gr=lambda P:ground(P[:,0],P[:,1],dem,lc)[0]
    def struct(k,z_,g_): return np.where(k==0,np.where(np.abs(z_-g_)>2.5,3,0),k)
    nV=[];nA=[];nP=[];nQ=[]; v0=[len(V),len(PV)]
    for d in(0,1):
        o=out[d]; h=PH[o['i']]; old=o['old']; keep=old[0,2]; old[:,2]=Zat(old); old[0,2]=end[d][-1,2]; old[:,3]=gr(old); old[0,3]=end[d][-1,3]; oq=o['oq'].copy(); oq[:,0]=struct(np.where(oq[:,0]==2,2,0),old[:,2],old[:,3]); f=1 if o['fwd'] else -1; PV[h['v0']:h['v0']+h['nv']]=old[::f].astype(PV.dtype); PA[h['v0']:h['v0']+h['nv']]=oq[::f]; h['lines']=['JZH']
        Y=o['new']; zy=Zat(Y); gy=gr(Y); N=np.c_[Y,zy,gy]; N[0,:4]=old[-1,:4]; q=np.c_[struct(o['k'],zy,gy),np.ones(len(Y)),np.full(len(Y),2)]; dk=np.median(old[:,4:6],axis=0); PP=np.c_[N,np.tile(dk,(len(N),1))]; QQ=np.c_[q,np.full(len(N),2)]
        PH.append({**{k:v for k,v in h.items()},'v0':v0[1],'nv':len(N),'len':round(float(cum(N)[-1]),1),'ends':[o['start'],o['node']] if o['fwd'] else [o['node'],o['start']]}); nP.append(PP[::f]); nQ.append(QQ[::f]); v0[1]+=len(N)
        Lx=np.vstack([old[:,:4],N[1:]]); La=np.vstack([oq[:,:3],q[1:]]); 
        if d==1: Lx,La=Lx[::-1],La[::-1]
        i=len(T); n_=float(cum(Lx)[-1]); T.append(dict(line='JZH',status='O',len=round(n_,1),runs=[[pi,d]],id=i,v0=v0[0],nv=len(Lx),dir=d)); nV.append(Lx); nA.append(La); v0[0]+=len(Lx); D=J['paths'][pi]['dirs'][d]; D['len']=round(D['len']+n_,1); LI=next(l for l in J['lines'] if l['id']=='JZH'); LI['tracks'].append(i); LI['track_km']['O']=round(LI['track_km']['O']+n_/1000,2)
        if d==0: D['tracks'].append([i,0])
        else:
            D['tracks'].insert(0,[i,0]); D['s']={a:round(b_+n_,1) for a,b_ in D['s'].items()}
            for s_ in J['stations']:
                for l in s_['lines']:
                    for t in l['stops']:
                        if l['line']=='JZH' and t['dir']==1: t['s']=round(t['s']+n_,1)
    c=0
    for i,o in enumerate(PH):                                                                                  # sidings and crossovers of Dahuai station: level of the main tracks beside them
        X=PV[o['v0']:o['v0']+o['nv']] if o['v0']+o['nv']<=len(PV) else None
        if X is None or o['kind']=='main' or X[:,0].max()>-150000 or X[:,1].max()>-80000 or X[:,1].min()<-93000 or line.distance(shapely.LineString(X[:,:2]))>60: continue
        Y=X.astype(float); X[:,2]=Zat(Y); X[:,3]=gr(Y); c+=1
    print('sidings and crossovers set to the level of the main tracks',c); J['meta']['generated']=datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S'); os.makedirs(O,exist_ok=True)
    for f,a in zip(F,(np.vstack([V]+nV).astype(V.dtype),np.vstack([A]+nA).astype(A.dtype),np.vstack([PV]+nP).astype(PV.dtype),np.vstack([PA]+nQ).astype(PA.dtype))):
        with open(O+'/'+f+'.tmp','wb') as h_: np.save(h_,a)
    json.dump(J,open(O+'/rail.json.tmp','w'),ensure_ascii=False,separators=(',',':')); [os.replace(O+'/'+f+'.tmp',O+'/'+f) for f in(*F,'rail.json')]
if __name__=='__main__': main(*sys.argv[1:5])
