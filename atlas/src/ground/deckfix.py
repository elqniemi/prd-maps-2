"""Bridge corrections used by build.py lines: straight decks (bridge_overrides.json), shared decks, and equal height of parallel carriageways."""
import json,numpy as np,shapely
from scipy.spatial import cKDTree; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import dijkstra
A='/home/user/prd-atlas'
def overrides(): return json.load(open(A+'/src/ground/bridge_overrides.json'))
def straighten(X,ids,ll2xy):
    for o in overrides()['straight']:
        a,b=np.column_stack(ll2xy(*np.array(o['line'],float).T)); L=np.hypot(*(b-a)); d=(b-a)/L; n=np.array([-d[1],d[0]]); B=o['blend']
        for w in o['ways']:
            for i in np.nonzero(ids==w)[0]:
                g=shapely.segmentize(X[i],10.); c=shapely.get_coordinates(g); t=(c-a)@d; s=(c-a)@n; k=(t>=0)&(t<=L); o0=np.interp(0,t[np.argsort(t)],s[np.argsort(t)]); o1=np.interp(L,t[np.argsort(t)],s[np.argsort(t)]); f=np.where(k,s,np.where(t<0,o0*np.clip(1+t/B,0,1),o1*np.clip(1-(t-L)/B,0,1))); c=c-f[:,None]*n; X[i]=shapely.LineString(c); print('   straightened',o['bridge'],w,'max shift m',round(float(np.abs(f).max()),1))
def official(p,cls,ll2xy,r=26.):
    """height on the surveyed decks of official_decks.json at plan points p; motorway = upper deck, other roads and rail = lower deck inside the girder where lower_drop is given; nan elsewhere"""
    z=np.full(len(p),np.nan)
    for o in json.load(open(A+'/src/ground/official_decks.json')):
        dr=0. if cls==1 else o['lower_drop'] if cls in(5,6,7,20,21,22,23,24,25) else None
        if dr is None: continue
        q=np.array(o['profile'],float); a=np.column_stack(ll2xy(q[:,0],q[:,1])); l=shapely.LineString(a); pt=shapely.points(p); t=shapely.line_locate_point(l,pt); k=(shapely.distance(l,pt)<r)&(t>0)&(t<l.length); z[k]=np.interp(t[k],np.r_[0,np.cumsum(np.hypot(*np.diff(a,axis=0).T))],q[:,2])-dr
    return z
def lay(X,Z,ids,ll2xy,say):
    """last corrections of single bridges: 'lay' = given height along an axis (ways) with stairs down to their own lower end; 'lower_deck' = ways inside a double-deck girder, fixed distance below the ways above"""
    O=overrides(); at=lambda w:[i for q in w for i in np.nonzero(ids==q)[0] if Z.get(i) is not None]
    for o in O.get('lay',[]):
        a=np.column_stack(ll2xy(*np.array(o['axis'],float).T)); l=shapely.LineString(a); s=np.r_[0,np.cumsum(np.hypot(*np.diff(a,axis=0).T))]; f=lambda c:np.interp(shapely.line_locate_point(l,shapely.points(c)),s,o['deck_z'])
        for i in at(o['ways']): Z[i]=f(shapely.get_coordinates(X[i]))
        for i in at(o['stairs']):
            c=shapely.get_coordinates(X[i]); t=np.r_[0,np.cumsum(np.hypot(*np.diff(c,axis=0).T))]; t/=t[-1]; d=shapely.distance(l,shapely.points(c[[0,-1]])); e=0 if d[0]<d[1] else 1; top=f(c[[0,-1]])[e]; lo=min(Z[i][0],Z[i][-1]); Z[i]=top+(lo-top)*(t if e==0 else 1-t)
        say('   laid',o['bridge'],len(at(o['ways'])))
    for o in O.get('lower_deck',[]):
        S=[]
        for i in at(o['above']): c=np.column_stack([shapely.get_coordinates(X[i]),Z[i]]); S.append(np.concatenate([c[:-1]+(c[1:]-c[:-1])*t for t in np.arange(0,1,.1)]))
        if not S: continue      # structure outside this part of the region
        S=np.concatenate(S); t=cKDTree(S[:,:2])
        for i in at(o['ways']):
            c=shapely.get_coordinates(X[i]); d,j=t.query(c); s=np.r_[0,np.cumsum(np.hypot(*np.diff(c,axis=0).T))]; w=np.clip(np.minimum(s,s[-1]-s)/150,0,1)*(d<30); Z[i]=Z[i]*(1-w)+np.maximum(S[j,2]-o['drop'],2.)*w
        say('   lower deck',o['bridge'],len(at(o['ways'])))
def key(c): q=np.round(c*4).astype('i8'); return (q[:,0]+10**7)*(2*10**8)+q[:,1]+10**7
def equalize(X,Z,ix,grp,lay,fixed,say,tol=1.,reach=40.,layers=True):
    """parallel carriageways of one bridge get the same deck height. X lines, Z heights per line, ix lines used, grp name id per line (<0 none), fixed = keys of nodes that stand on the ground"""
    co,own=shapely.get_coordinates(X[ix],return_index=True); zz=np.concatenate([Z[i] for i in ix]).astype(float); u,fi,inv=np.unique(key(co),return_index=True,return_inverse=True); m=len(u); P=co[fi]; z0=np.bincount(inv,zz,m)/np.bincount(inv,minlength=m); ab=np.isin(u,fixed)
    sm=own[1:]==own[:-1]; a,b=inv[:-1][sm],inv[1:][sm]; L=np.maximum(np.hypot(*(co[1:]-co[:-1])[sm].T),.05); W=coo_matrix((L,(a,b)),(m,m)).tocsr(); W=W.maximum(W.T); N=(W>0).astype(float); dg=np.maximum(np.asarray(N.sum(1)).ravel(),1)
    e=np.nonzero(ab)[0]; W2=coo_matrix((np.r_[W.tocoo().data,np.full(len(e),1e-3)],(np.r_[W.tocoo().row,np.full(len(e),m)],np.r_[W.tocoo().col,e])),(m+1,m+1)).tocsr(); dist=np.minimum(dijkstra(W2,True,m)[:m],1e6)
    # samples every 5 m on named bridges
    so=own[:-1][sm]; G=grp[ix]; Y=lay[ix]; k=np.nonzero(G[so]>=0)[0]; n=np.maximum(np.ceil(L[k]/5).astype(int),1); r=np.repeat(k,n); f=(np.arange(n.sum())-np.repeat(np.cumsum(n)-n,n)+.5)/np.repeat(n,n); S=P[a[r]]*(1-f)[:,None]+P[b[r]]*f[:,None]; dr=(P[b]-P[a])/L[:,None]; sg,sy=G[so[r]],Y[so[r]]
    nd=np.unique(np.r_[a[k],b[k]]); no=np.zeros(m,int); no[a[k]]=k; no[b[k]]=k; t=cKDTree(S); dd,j=t.query(P[nd],k=32,distance_upper_bound=reach); ok=np.isfinite(dd); j=np.where(ok,j,0); v=S[j]-P[nd][:,None]; dn=dr[no[nd]]; al=np.abs((v*dn[:,None]).sum(2)); pe=np.abs(v[:,:,0]*dn[:,None,1]-v[:,:,1]*dn[:,None,0]); pc=np.abs((dr[r[j]]*dn[:,None]).sum(2)); ok&=(sg[j]==G[so[no[nd]]][:,None])&(pe>4.5)&(al<4)&(pc>.94)
    if layers: ok&=sy[j]==Y[so[no[nd]]][:,None]
    # nearest sample on each side of the way
    sd=np.sign(v[:,:,0]*dn[:,None,1]-v[:,:,1]*dn[:,None,0]); pr=[]
    for s in(1,-1): q=ok&(sd==s); h=q.any(1); c=np.where(q,dd,1e9).argmin(1); pr.append((nd[h],j[h,c[h]]))
    I=np.concatenate([p[0] for p in pr]); J=np.concatenate([p[1] for p in pr]); A1,B1,F1=a[r[J]],b[r[J]],f[J]; w=np.bincount(I,minlength=m)
    dz=lambda z:np.abs(z[I]-(z[A1]*(1-F1)+z[B1]*F1)); gi=G[so[no[I]]]; d0=dz(z0); z=z0.copy(); lim=np.where(ab,0,.035*np.maximum(dist-5,0)); pd=w>0
    for _ in range(25):
        zp=z[A1]*(1-F1)+z[B1]*F1; tg=np.where(pd,(z+np.bincount(I,zp,m))/(1+w),z); d=tg-z0
        for _ in range(6): d=np.where(pd,d,np.where(ab,0,(N@d)/dg))
        d=np.where(pd,.7*d+.3*(N@d)/dg,d); z=z0+np.clip(d,-lim,lim)
    d1=dz(z); zi=z[inv]; s=np.r_[0,np.cumsum(np.bincount(own,minlength=len(ix)))]
    for q,i in enumerate(ix): Z[i]=zi[s[q]:s[q+1]]
    mid=dist[I]>120; g=lambda d:{int(x):float(y) for x,y in zip(np.unique(gi[(d>tol)&mid]),[d[(gi==x)&mid].max() for x in np.unique(gi[(d>tol)&mid])])}; say('parallel decks: node pairs',len(I),'over',tol,'m before/after',int((d0>tol).sum()),int((d1>tol).sum()),'away from abutments',int(((d0>tol)&mid).sum()),int(((d1>tol)&mid).sum())); return g(d0),g(d1)
