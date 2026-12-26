"""front_gap.py <view> <scene dir> [limit m]: distance of every light front (src/lumen/fronts.json) from the wall behind it, measured straight across the front, not along the view.
Prints the fronts whose lit parts stand more than the limit (5 m) in front of any wall, and the part of the height and width that has a wall."""
import sys,os,json,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path[:0]=[H,H+'../common',H+'../lumen']; import fronts,mood
from proj import ll2xy
def gaps(T,p,n,near=8.,far=80.):
    """first wall from `near` m in front of the points to `far` m behind them: gap, positive = wall behind the front"""
    o=p+n*near; d=-n; e1=T[:,1]-T[:,0]; e2=T[:,2]-T[:,0]; h=np.cross(d,e2); a=(e1*h).sum(1); ok=abs(a)>1e-9; T,e1,e2,h,a=T[ok],e1[ok],e2[ok],h[ok],a[ok]; g=np.full(len(p),np.inf)
    for i,q in enumerate(o):
        s=q-T[:,0]; u=(s*h).sum(1)/a; c=np.cross(s,e1); v=(c@d)/a; t=(c*e2).sum(1)/a; m=(u>=0)&(v>=0)&(u+v<=1)&(t>0)&(t<near+far)
        if m.any(): t=t[m]-near; k=t[t>-3]; g[i]=k.min() if len(k) else t.max()   # a thing in front of the wall counts only when no wall follows
    return g
def main(N,S,lim=5.):
    J=json.load(open(S+'/scene.json')); o=np.array(J['cam']['p'],float); V=mood.cam(N); x,y=map(float,ll2xy(V['lon'],V['lat'])); O=np.array([x-o[0],y-o[1],0]); K=np.fromfile(S+'/tinfo.bin','u4')>>28
    T=np.fromfile(S+'/tri.bin','f4').reshape(-1,3,3); k=~np.isin(K,(3,5,7)); T=T[k]; C=T.mean(1); rn=np.random.default_rng(1); n=b=0
    for q in json.load(open(H+'../lumen/fronts.json')):
        if 'lamps' in q or q.get('flat') or q.get('box'): continue
        c=np.array(q['c'])-O; R=max(q['w'],q['h'])*.75+60; m=(abs(C-c)<R).all(1)
        if m.sum()<4: continue
        im,_=fronts.image(q,min(4.,1500/max(q['w'],q['h']))); hh,ww=im.shape; j,i=np.nonzero(im>40); full=not len(j)
        if full: j,i=np.mgrid[0:hh,0:ww]; j,i=j.ravel(),i.ravel()
        z=rn.integers(0,len(j),220); a,e=((i[z]+.5)/ww-.5)*q['w'],(.5-(j[z]+.5)/hh)*q['h']; nn=np.array([*q['n'][:2],0.]); nn/=np.linalg.norm(nn)
        g=gaps(T[m].astype('f8'),c+np.c_[-nn[1]*a,nn[0]*a,e],nn); f=g>lim; n+=1
        if f.mean()>.05:
            b+=1; w=~f; print('%-22s beyond %3.0f %%  none %3.0f %%  median %5.1f  w %.0f h %.0f z %.0f  wall x %s z %s  %s'%(q['id'],f.mean()*100,np.isinf(g).mean()*100,np.median(g[np.isfinite(g)]) if np.isfinite(g).any() else -1,q['w'],q['h'],q['c'][2],*[('%.0f..%.0f'%tuple(np.percentile(r[w],[2,98])) if w.sum()>3 else '-') for r in(a,q['c'][2]+e)],'/'.join(q.get('views',[]))[:60]),flush=True)
    print(n,'fronts measured,',b,'with more than 5 % of their light further than',lim,'m from a wall')
if __name__=='__main__': main(sys.argv[1],sys.argv[2],*map(float,sys.argv[3:4]))
