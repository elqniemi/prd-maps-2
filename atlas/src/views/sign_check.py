"""sign_check.py <scene dir> [least size in pixels]: does every sign and board in the picture have a hold? From nine points of each sign: a wall within 3 m behind (either side for upright boards),
or a surface at most 7 m below its lower edge. A second test looks at the lettering in the atlas: names that touch the rim of their field or the tube of light inside it are printed as well.
Prints those with neither: number, picture place, size, height, share of points with a wall."""
import sys,json,numpy as np
from scipy.spatial import cKDTree
dt=np.dtype([('c','f4',3),('u','f4',3),('v','f4',3),('n','f4',3),('r','f4',4),('be','f4',3),('fe','f4',3),('bc','f4',3),('fc','f4',3),('fl','u4'),('k','u4')])
def main(S,mn=14.):
    mn=float(mn); J=json.load(open(S+'/scene.json')); c=J['cam']; o,r,u,f=(np.array(c[k],float) for k in 'pruf'); W,H,t=c['w'],c['h'],c['t']; s=np.fromfile(S+'/signs.bin',dt); C=s['c'].astype(float); d=C-o; z=d@f; zz=np.where(z>1,z,1); q=W/(2*t)/zz
    X=W*c['cx']+(d@r)*q; Y=H*c['cy']-(d@u)*q; w=np.linalg.norm(s['u'],axis=1)*2; h=np.linalg.norm(s['v'],axis=1)*2; on=(z>1)&(X>-50)&(X<W+50)&(Y>-50)&(Y<H+50)&(np.maximum(w,h)*q>mn)&(s['fl']&256==0)&(np.maximum(s['fe'],s['be']).max(1)>0)
    T=np.memmap(S+'/tri.bin','f4','r').reshape(-1,3,3); K=np.fromfile(S+'/tinfo.bin','u4')>>28; ti=np.nonzero((K!=5)&(K!=7))[0]; I=np.nonzero(on)[0]
    # triangles near the signs only: marked in a 20 m grid by their box
    g=lambda a: np.floor(a/20.).astype(np.int64); B=set(); 
    for i in I: x,y=g(C[i][0]),g(C[i][1]); B|={(int(x+a),int(y+b)) for a in(-3,-2,-1,0,1,2,3) for b in(-3,-2,-1,0,1,2,3)}
    B=np.array(sorted(B)); lo,hi=B.min(0),B.max(0); M=np.zeros(hi-lo+1,bool); M[tuple((B-lo).T)]=True; keep=[]
    for a in range(0,len(ti),1000000):
        m=np.asarray(T[ti[a:a+1000000],:,:2]); ce=g((m.min(1)+m.max(1))/2)-lo; big=np.ptp(m,axis=1).max(1)>50; ok=((ce>=0)&(ce<=hi-lo)).all(1); v=big.copy(); v[ok]|=M[tuple(ce[ok].T)]; keep.append(ti[a:a+1000000][v])
    P=np.asarray(T[np.concatenate(keep)],'f8'); ce=(P.min(1)+P.max(1))/2; ra=np.linalg.norm(np.ptp(P,axis=1),axis=1)/2; big=ra>30; tr=cKDTree(ce[~big]); ism=np.nonzero(~big)[0]; ibg=np.nonzero(big)[0]; blo,bhi=P[ibg].min(1)[:,:2],P[ibg].max(1)[:,:2]; n=0
    def cast(t,p,d): e1,e2=t[:,1]-t[:,0],t[:,2]-t[:,0]; hh=np.cross(d,e2); D=(e1*hh).sum(1); D=np.where(abs(D)<1e-12,1e-12,D); s_=p-t[:,0]; A=(s_*hh).sum(1)/D; q_=np.cross(s_,e1); b=q_@d/D; l=(e2*q_).sum(1)/D; m=(A>=0)&(b>=0)&(A+b<=1)&(l>0); return l[m].min() if m.any() else 1e9
    for i in I:
        e_=max(w[i],h[i])/2+8; t=P[np.r_[ism[tr.query_ball_point(C[i],e_+30)],ibg[((blo<C[i][:2]+e_)&(bhi>C[i][:2]-e_)).all(1)]]]; N=s['n'][i].astype(float); hit=dn=0
        for a in(-.8,0,.8):
            for b in(-.8,0,.8):
                p=C[i]+a*s['u'][i]+b*s['v'][i]; hit+=min(cast(t,p+N*1.5,-N),cast(t,p-N*1.5,N) if s['fl'][i]&1 else 1e9)<4.5 or (s['fl'][i]&1 and min(cast(t,p,np.array(s['u'][i])/w[i]*2),cast(t,p,-np.array(s['u'][i])/w[i]*2))<w[i]+1.5)
            dn+=cast(t,C[i]+a*s['u'][i]-s['v'][i]-N*.4+[0,0,.3],np.array([0,0,-1.]))<7.3
        if hit<5 and dn<3: n+=1; print('%5d  at %5d %5d  %5.1f x %4.1f m  z %5.1f  dist %5.0f  wall %d/9  below %d/3  kind %d flags %d  light %.2f'%(i,X[i],Y[i],w[i],h[i],C[i][2],z[i],hit,dn,s['k'][i],s['fl'][i],max(s['fe'][i].max(),s['be'][i].max())))
    A=np.memmap(S+'/atlas.bin','u1','r').reshape(J['atlas']['h'],J['atlas']['w'],-1)[...,0]; bad=0
    for i in I:
        x,y,ww,hh=(int(v) for v in s['r'][i])
        if ww<12 or hh<8: continue
        m=np.asarray(A[y:y+hh,x:x+ww])>127; why=[]
        if m[0].any() or m[-1].any() or m[:,0].any() or m[:,-1].any(): why.append('rim')
        ro=np.nonzero(m.mean(1)>.62)[0]; co=np.nonzero(m.mean(0)>.62)[0]
        if len(ro)>1 and len(co)>1 and ro[0]<hh*.25 and ro[-1]>hh*.75 and co[0]<ww*.25 and co[-1]>ww*.75:   # a tube on all four sides: first free line inside it
            a=next((k for k in range(ro[0],hh) if k not in ro),0); b=next((k for k in range(ro[-1],0,-1) if k not in ro),0); c=next((k for k in range(co[0],ww) if k not in co),0); d_=next((k for k in range(co[-1],0,-1) if k not in co),0)
            if b>a and d_>c and (m[a,c:d_+1].any() or m[b,c:d_+1].any() or m[a:b+1,c].any() or m[a:b+1,d_].any()): why.append('tube')
        if why: bad+=1; print('%5d  at %5d %5d  %5.1f x %4.1f m  dist %5.0f  lettering outside its field: %s'%(i,X[i],Y[i],w[i],h[i],z[i],' '.join(why)))
    print(bad,'signs with lettering outside their field')
    print(len(I),'signs of',mn,'pixels or more;',n,'without a hold')
if __name__=='__main__': main(*sys.argv[1:3])
