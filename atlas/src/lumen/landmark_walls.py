"""landmark_walls.py: near walls of single landmarks whose official photograph is too coarse beside the camera, drawn as solid parts. Sizes (module, storeys, zones) are read from the official model and its picture.
Row: slug, walls [normal, offset, s0, s1], module across, zones: ("plates", z0, z1) = metal plates with a round embossed field, ("bands", z0, first lower edge, height, pitch, number) = window bands between plates,
("shaft", s0, s1, z0, z1) = glazed shaft. s runs along the wall to the right of the normal, z is above the zero of the model."""
import numpy as np
W={'hk_sogo':dict(walls=[((.04,-1.),17.9,-33.3,39.9),((1.,.05),43.3,-14.5,3.33)],mod=1.5,plates=(29.65,39.75),bands=(39.75,41.45,1.72,3.5,12,87.0),shaft={0:(-6.9,.75,39.9,81.65)})}
NAMES={'hk_sogo':[dict(text='SOGO',n=(.04,-1.),off=16.34,s=45.3,z=12.55,w=7.9,h=7.2,bg=(232,236,240),fg=(32,104,184),lb=.75,lf=.55),dict(text='SOGO',n=(.04,-1.),off=17.74,s=10.2,z=5.9,w=8.6,h=2.0,bg=(226,230,234),fg=(32,104,184),lb=.45,lf=.55)]}   # lettering in the picture of the model
SHOPS={'hk_sogo':[((.04,-1.),16.45,-44.,37.,.05,3.46),((.13,-.99),19.75,37.4,47.9,.05,3.46),((.95,.32),45.15,-23.5,4.6,.05,2.95)]}   # ground floor with display windows; the picture of the model shows windows and doors there, their size is by rule (q 3)
def shops(slug,x,y,zb,ro,pm,add):
    """plain panes with the shop front of facade.rs just before the ground floor walls"""
    R=np.array([[np.cos(ro),-np.sin(ro)],[np.sin(ro),np.cos(ro)]]); T=[]
    for N,of,s0,s1,z0,z1 in SHOPS.get(slug,()):
        N=np.array(N)/np.hypot(*N); D=np.array([-N[1],N[0]]); a,b=((*(R@(D*s+N*of)+[x,y]),) for s in(s0,s1)); c=[[*a,zb+z0],[*b,zb+z0],[*b,zb+z1],[*a,zb+z1]]; T+=[[c[0],c[1],c[2]],[c[0],c[2],c[3]]]
    if T: add(np.array(T,float),6,np.full(len(T),pm((.55,.54,.52),m=6|int(round((zb+50)*2))<<8,seed=11)))
    return len(T)
def draw(slug,x,y,zb,ro,obox,pm,seed=5):
    w=W[slug]; R=np.array([[np.cos(ro),-np.sin(ro)],[np.sin(ro),np.cos(ro)]]); O=[]; rn=np.random.default_rng(seed); M=w['mod']
    pl=[pm((.34*k,.355*k,.37*k),tuple(np.array([.0125,.0115,.0100])*k)) for k in(.92,1.,1.07)]; em=[pm((.40*k,.415*k,.43*k),tuple(np.array([.0150,.0140,.0122])*k)) for k in(.95,1.05)]; gl=pm((.16,.19,.21),m=1); fr=pm((.42,.43,.43),(.006,.0055,.005)); lit=[pm((.3,.3,.3),tuple(np.array(c)*k)) for c in((1.,.80,.55),(.92,.95,1.)) for k in(.10,.18)]
    for iw,(N,of,s0,s1) in enumerate(w['walls']):
        N=np.array(N)/np.hypot(*N); D=np.array([-N[1],N[0]]); N2,D2=R@N,R@D; sh=w['shaft'].get(iw)
        def put(s,o,z,hs,ho,hz,m): p=R@(D*s+N*(of+o)); O.append((p[0]+x,p[1]+y,z+zb,hs,ho,hz,D2[0],D2[1],m))
        n=max(1,int(round((s1-s0)/M))); m_=(s1-s0)/n; z0,z1=w['plates']; nz=max(1,int(round((z1-z0)/M))); mz=(z1-z0)/nz; b0,f0,bh,bp,nb,top=w['bands']; ins=lambda s,z: sh and sh[0]-.1<s<sh[1]+.1 and z<sh[3]+.1
        for i in range(n):
            s=s0+(i+.5)*m_
            for k in range(nz):       # plates with a round embossed field
                z=z0+(k+.5)*mz; put(s,.05,z,m_/2-.018,.05,mz/2-.018,pl[rn.integers(3)]); r=.40*min(m_,mz)*2/2; e=em[(i+k)%2]
                for q in (np.arange(27)-13)/13.5: put(s,.125,z+q*r,r*np.sqrt(1-q*q),.028,r/27+.0005,e)
            if ins(s,f0): continue
            e0=b0
            for k in range(nb+1):     # plate strip below each band, last strip up to the parapet
                a=f0+k*bp if k<nb else top; put(s,.05,(e0+a)/2,m_/2-.012,.05,(a-e0)/2-.012,pl[rn.integers(3)])
                if k==nb: break
                put(s,.012,a+bh/2,m_/2-.035,.012,bh/2-.03,lit[rn.integers(4)] if rn.random()<.10 else gl); put(s-m_/2,.04,a+bh/2,.032,.04,bh/2,fr); e0=a+bh
        if sh:
            k=max(1,int(round((sh[1]-sh[0])/M))); q=(sh[1]-sh[0])/k; h=max(1,int(round((sh[3]-sh[2])/1.75))); r=(sh[3]-sh[2])/h
            for i in range(k):
                for j in range(h): put(sh[0]+(i+.5)*q,.012,sh[2]+(j+.5)*r,q/2-.03,.012,r/2-.03,lit[rn.integers(4)] if rn.random()<.05 else gl)
            for i in range(k+1): put(sh[0]+i*q,.045,(sh[2]+sh[3])/2,.032,.045,(sh[3]-sh[2])/2,fr)
            for j in range(h+1): put((sh[0]+sh[1])/2,.045,sh[2]+j*r,(sh[1]-sh[0])/2,.045,.032,fr)
    q=np.array(O,float); obox(q[:,:3],q[:,3:6],q[:,6],q[:,7],q[:,8].astype(int)); return len(q)
