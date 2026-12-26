"""front_snap.py <view> <scene dir> [write [id,id]]: puts light fronts that stand off their wall onto it. Rays from the camera a front was measured from go through the front to the wall of our own building;
a vertical plane through most of these points gives the new place and direction. The front keeps its place in that picture. Without `write` it only lists the changes."""
import sys,os,json,numpy as np
import copy
H=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path[:0]=[H,H+'../common',H+'../lumen']; import front_table as F,mood
from proj import ll2xy
SKIP=('crown','mast','wheel','tip','roof','letters','name','flood','cross','plate')          # stand free or above the wall on purpose
def main(N,S,wr='',only=''):
    o_=np.array(json.load(open(S+'/scene.json'))['cam']['p'],float); V=mood.cam(N); x,y=map(float,ll2xy(V['lon'],V['lat'])); O=np.array([x-o_[0],y-o_[1],0]); K0=np.fromfile(S+'/tinfo.bin','u4'); T0=np.fromfile(S+'/tri.bin','f4').reshape(-1,3,3); k=~np.isin(K0>>28,(3,5,7)); T=T0[k].astype('f8'); K=K0[k]; del T0
    P='/home/user/prd-atlas/src/lumen/fronts.json'; L=json.load(open(P)); ch=[]; done={}
    for i,q in enumerate(L):
        if only and q['id'] not in only.split(',') or 'lamps' in q or q.get('flat') or q.get('box') or any(s in q['id'] for s in SKIP): continue
        key=(q['cam'],*q['c'],q['w'],q['h'])
        if key in done:                                                  # variants of one front for other evenings
            if done[key]: q.update(copy.deepcopy(done[key])); ch.append(i)
            continue
        done[key]=None; rn=np.random.default_rng(2); v=mood.cam(q['cam']); a,b=map(float,ll2xy(v['lon'],v['lat'])); o=np.array([a,b,v['z']])-O; zs=o_[2] if q['cam']==N else None
        if zs: o=o_.copy()
        c=np.array(q['c'])-O; n=np.array([*q['n'][:2],0.]); n/=np.linalg.norm(n); u=np.array([-n[1],n[0],0]); g=(np.arange(16)+.5)/16-.5; A,B=np.meshgrid(g*q['w'],g*q['h']); X=c+A.ravel()[:,None]*u+B.ravel()[:,None]*[0,0,1.]; D=X-o; t=np.linalg.norm(D,axis=1); D/=t[:,None]
        best=np.full(len(D),1e9); idx=np.full(len(D),-1,'i8'); F.cast(T,K,o,D,best,idx); d=best-t; ok=(d>-12)&(d<45); off=(ok&(np.abs(d)>5)).mean()
        if off<.10 or ok.mean()<.45: continue
        Q=(o+D*best[:,None])[ok][:,:2]; bi=None
        for _ in range(400):
            a,b=Q[rn.integers(0,len(Q),2)]; e=b-a; l=np.hypot(*e)
            if l<min(4.,q['w']*.3): continue
            m=np.array([e[1],-e[0]])/l; m*=-np.sign(m@(a-o[:2])); r=np.abs((Q-a)@m)<.8; s=r.sum()
            if bi is None or s>bi[0]: bi=(s,m,a,r)
        if bi is None or bi[0]/len(D)<.45: print('%-22s off %3.0f %%  no single wall (%.0f %%)'%(q['id'],off*100,0 if bi is None else bi[0]/len(D)*100)); continue
        r=bi[3]; z=Q[r].mean(0); w_,v_=np.linalg.eigh(np.cov((Q[r]-z).T)); m=v_[:,0]; m*=-np.sign(m@(z-o[:2])); p0=z+m*.6; hit=lambda X_: (lambda e: o+e*((p0-o[:2])@m/(e[:2]@m)))(X_-o)
        if -m@((z-o[:2])/np.linalg.norm(z-o[:2]))<.12: print('%-22s wall seen too flat'%q['id']); continue
        l,e,t_,b_=hit(c-u*q['w']/2),hit(c+u*q['w']/2),hit(c+[0,0,q['h']/2]),hit(c-[0,0,q['h']/2]); ce=(l+e)/2; ce[2]=(t_[2]+b_[2])/2
        nw=float(np.hypot(*(e-l)[:2])); nh=float(t_[2]-b_[2]); ch.append(i); print('%-22s off %3.0f %%  wall %3.0f %%  turn %4.0f deg  move %5.1f m  w %.0f > %.0f  h %.0f > %.0f  %s'%(q['id'],off*100,bi[0]/len(D)*100,np.degrees(np.arccos(np.clip(m@n[:2],-1,1))),np.linalg.norm(ce-c),q['w'],nw,q['h'],nh,q['cam'][3:]))
        done[key]=dict(c=[round(float(s),2) for s in ce+O],n=[round(float(s),4) for s in m],w=round(nw,2),h=round(nh,2)); q.update(copy.deepcopy(done[key]))
    print(len(ch),'fronts moved')
    if wr=='write': json.dump(L,open(P+'.tmp','w'),ensure_ascii=False,indent=0); os.replace(P+'.tmp',P)
if __name__=='__main__': main(*sys.argv[1:5])
