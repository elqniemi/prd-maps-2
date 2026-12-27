"""board_check.py <view> <scene dir>: do the framed boards of src/lumen/fronts.json stand on something? For every board with posts (box 2) the surface under each post:
gap from the lower edge down to it, spread of the heights, share of posts over a flat surface; for every board with a case (box 1) the gap to the wall behind it. Result: keep / drop."""
import sys,os,json,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path[:0]=[H,H+'../common',H+'../lumen']; import front_table as F,mood
from proj import ll2xy
def main(N,S):
    J=json.load(open(S+'/scene.json')); o=np.array(J['cam']['p'],float); V=mood.cam(N); x,y=map(float,ll2xy(V['lon'],V['lat'])); O=np.array([x-o[0],y-o[1]])
    T=np.memmap(S+'/tri.bin','f4','r').reshape(-1,3,3); K=np.fromfile(S+'/tinfo.bin','u4')>>28; c=np.asarray(T[:,0]); seen=set()
    for q in json.load(open(H+'../lumen/fronts.json')):
        if not q.get('box') or q['id'] in seen: continue
        seen.add(q['id']); C=np.array([q['c'][0]-O[0],q['c'][1]-O[1],q['c'][2]]); k=(np.hypot(c[:,0]-C[0],c[:,1]-C[1])<160)&(K!=5)&(K!=7)
        if k.sum()<20: print('%-20s outside this scene'%q['id']); continue
        t=np.asarray(T[k],'f8'); n=np.array(q['n']); s=np.array([-n[1],n[0]]); m=max(2,int(q['w']/5)); a=((np.arange(m)+.5)/m-.5)*q['w']; z0=C[2]-q['h']/2
        e1,e2=t[:,1]-t[:,0],t[:,2]-t[:,0]; nz=np.cross(e1,e2); up=nz[:,2]/np.maximum(np.linalg.norm(nz,axis=1),1e-9)
        def down(p):      # highest surface under p
            d=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]; ok=np.abs(d)>1e-6; dd=np.where(ok,d,1); r=p[:2]-t[:,0,:2]; u=(r[:,0]*e2[:,1]-r[:,1]*e2[:,0])/dd; v=(e1[:,0]*r[:,1]-e1[:,1]*r[:,0])/dd; h=t[:,0,2]+u*e1[:,2]+v*e2[:,2]; g=ok&(u>=0)&(v>=0)&(u+v<=1)&(h<p[2]+.5); return (h[g].max(),abs(up[g][h[g].argmax()])) if g.any() else (-99,0)
        def wall(p):      # way back to the wall
            d=np.array([-n[0],-n[1],0.]); h=np.cross(d,e2); D=(e1*h).sum(1); D=np.where(abs(D)<1e-12,1e-12,D); r=p-t[:,0]; A=(r*h).sum(1)/D; g=np.cross(r,e1); b=g@d/D; w=(e2*g).sum(1)/D; f=(A>=0)&(b>=0)&(A+b<=1)&(w>-3); return w[f].min() if f.any() else 999
        best=None
        for b_ in(.45,1.5,3.,5.,8.,-1.5):      # the roof may begin a few metres behind the plane of the board
            P=[np.r_[C[:2]-n*b_+s*i,z0] for i in a]; R=np.array([down(p) for p in P]); g=z0-R[:,0]; f_=((g<12)&(R[:,1]>.95)).mean(); r_=(f_,-np.ptp(R[:,0]))
            if best is None or r_>best[0]: best=(r_,b_,R,g)
        _,b_,R,g=best; W=np.array([wall(np.r_[C[:2]+n*2+s*i*.9,C[2]+j*q['h']]) for i in a for j in(-.35,0,.35)])-2
        flat=(g<6.5)&(R[:,1]>.95); spread=np.ptp(R[:,0]); good=(flat.mean()>.99 and spread<1.5) if q['box']==2 else (np.abs(W)<2.5).mean()>.85
        print('%-20s box %d behind %4.1f  %-4s posts on flat roof %3.0f %%  gap %6.1f..%6.1f m  spread %5.1f  wall behind within 2.5 m %3.0f %%  size %.0f x %.0f  z %.0f'%(q['id'],q['box'],b_,'keep' if good else 'DROP',flat.mean()*100,g.min(),g.max(),spread,(np.abs(W)<2.5).mean()*100,q['w'],q['h'],q['c'][2]))
if __name__=='__main__': main(*sys.argv[1:3])
