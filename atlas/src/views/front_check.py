"""front_check.py <view> <scene dir>: does every light front lie on a wall? Rays from the camera through the lit parts of each front (src/lumen/fronts.json); share of them that
meets no building within 30 m behind the front (= light standing in the air), and the usual gap between front and wall."""
import sys,os,json,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path[:0]=[H,H+'../common',H+'../lumen']; import front_table as F,fronts,mood
from proj import ll2xy
def main(N,S):
    J=json.load(open(S+'/scene.json')); c=J['cam']; o=np.array(c['p'],float); V=mood.cam(N); x,y=map(float,ll2xy(V['lon'],V['lat'])); O=np.array([x-o[0],y-o[1]])
    T=np.fromfile(S+'/tri.bin','f4').reshape(-1,3,3).astype('f8'); K=np.fromfile(S+'/tinfo.bin','u4'); P=[]; own=[]; R=[]; rn=np.random.default_rng(1)
    for q in json.load(open(H+'../lumen/fronts.json')):
        if 'lamps' in q or q.get('flat') or q.get('box') or N in q.get('not',()) or 'views' in q and N not in q['views']: continue
        v=np.array([q['c'][0]-O[0],q['c'][1]-O[1],q['c'][2]])-o; z_=v@np.array(c['f']); 
        if z_<20 or z_>14000 or abs(v@np.array(c['r']))>z_*c['t']*1.05: continue
        im,_=fronts.image(q,min(4.,1500/max(q['w'],q['h']))); hh,ww=im.shape; j,i=np.nonzero(im>90)
        if not len(j): j,i=np.mgrid[0:hh,0:ww]; j,i=j.ravel(),i.ravel()
        k=rn.integers(0,len(j),160); a,b=((i[k]+.5)/ww-.5)*q['w'],(.5-(j[k]+.5)/hh)*q['h']; P.append(np.c_[q['c'][0]-O[0]-q['n'][1]*a,q['c'][1]-O[1]+q['n'][0]*a,q['c'][2]+b]); own+=[len(R)]*160; R.append(q)
    P=np.concatenate(P)-o; t=np.linalg.norm(P,axis=1); D=P/t[:,None]; best=np.full(len(D),1e9); idx=np.full(len(D),-1,'i8'); F.cast(T,K,o,D,best,idx); own=np.array(own); g=best-t; n=0
    for i,q in enumerate(R):
        m=own==i; air=float((g[m]>30).mean()); hid=float((g[m]<-1).mean())
        if air>.02: n+=1; print('%-22s in the air %3.0f %%  behind others %3.0f %%  gap %5.1f m  w %.0f h %.0f z %.0f'%(q['id'],air*100,hid*100,np.median(g[m]),q['w'],q['h'],q['c'][2]))
    print(len(R),'fronts,',n,'with parts in the air')
if __name__=='__main__': main(*sys.argv[1:3])
