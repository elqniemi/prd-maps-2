"""small instanced meshes: tree crowns, vehicles, vessels. Every mesh: list of (tri [n,3,3], pm index array)"""
import sys; sys.path.append('/home/user/prd-atlas/src/views'); import people,vehicles
import numpy as np
class PM:
    """table of plain materials: colour rgb linear, emission rgb, kind, seed"""
    def __init__(s): s.d={}; s.l=[]
    def __call__(s,c,e=(0,0,0),m=0,seed=0):
        k=(*np.round(np.array(c,float),4),*np.round(np.array(e,float),4),int(m),int(seed))
        if k not in s.d: s.d[k]=len(s.l); s.l.append(k)
        return s.d[k]
    def many(s,c,e,m,seed=0):
        c=np.array(c,float); a=np.c_[np.where(c<.1,np.round(c,3),np.round(c/.02)*.02),np.where(np.max(e,1,keepdims=True)<.12,np.round(np.round(np.asarray(e,float)/.002)*.002,3),np.round(e,2)),m,np.full(len(m),seed)]; u,i=np.unique(a,axis=0,return_inverse=True); j=np.array([s(q[:3],q[3:6],q[6],q[7]) for q in u]); return j[i.ravel()]
    def save(s,p): a=np.zeros(len(s.l),dtype=[('c','f4',3),('e','f4',3),('m','u4'),('s','u4')]); z=np.array(s.l,float); a['c']=z[:,:3]; a['e']=z[:,3:6]; a['m']=z[:,6]; a['s']=z[:,7]; a.tofile(p)
def hx(h): c=np.array([h>>16&255,h>>8&255,h&255])/255.; return tuple(np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4))
def box(x0,y0,z0,x1,y1,z1,p,tx=0,ty=0):
    """box, top narrowed by tx,ty; without the bottom"""
    a=np.array([[x0,y0,z0],[x1,y0,z0],[x1,y1,z0],[x0,y1,z0],[x0+tx,y0+ty,z1],[x1-tx,y0+ty,z1],[x1-tx,y1-ty,z1],[x0+tx,y1-ty,z1]],float); f=[(4,5,6),(4,6,7),(0,1,5),(0,5,4),(1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]; return a[np.array(f)],np.full(len(f),p)
def quad(a,b,c,d,p): return np.array([[a,b,c],[a,c,d]],float),np.full(2,p)
def join(l): return np.concatenate([a for a,_ in l]),np.concatenate([b for _,b in l])
def crown(rn,kind,pm):
    """unit tree: height 1, crown radius about .33; clumps of leaves as small bent quads on several lobes"""
    L=[]; g=[hx(0x4f7a3a),hx(0x5d8a42),hx(0x3f6a35),hx(0x6c9650)]; bark=pm(hx(0x6b5a48)); w=.018
    if kind=='palm':
        L.append(box(-.012,-.012,0,.012,.012,.80,bark,.004,.004)); p=pm(g[1],m=5)
        for i in range(17):
            a=i*2.399+rn.random()*.3; e=rn.uniform(-.2,1.0); l=rn.uniform(.26,.34); d=np.array([np.cos(a),np.sin(a)]); s=np.array([-d[1],d[0]]); q=[]
            for t in np.linspace(0,1,6): r=l*t; q.append((np.r_[d*r*np.cos(e*.6),.80+r*np.sin(e)-.55*l*t*t*1.6],.035*np.sin(np.pi*min(t*.9+.08,1))))
            for (c0,w0),(c1,w1) in zip(q[:-1],q[1:]): S=np.r_[s,-.35]; T=np.r_[-s,-.35]; L+= [quad(c0,c0+S*w0,c1+S*w1,c1,p),quad(c0,c1,c1+T*w1,c0+T*w0,p)]
        return join(L)
    L.append(box(-w,-w,0,w,w,.45,bark,.004,.004)); lobes=[]
    if kind=='cone': lobes=[(np.array([0,0,z]),.27*(1.05-z)+.02,.10) for z in np.linspace(.2,.93,9)]
    else:
        n={'broad':9,'round':6,'tall':7}[kind]; rr,zc,zh={'broad':(.27,.66,.17),'round':(.17,.62,.20),'tall':(.12,.60,.28)}[kind]
        for i in range(n): a=i*2.399; r=rr*np.sqrt((i+.3)/n); lobes.append((np.array([np.cos(a)*r,np.sin(a)*r,zc+zh*(rn.random()*1.1-.55+.35*(1-r/rr))]),rn.uniform(.13,.19),rn.uniform(.10,.15)))
    T=[];P=[]; pl=[pm(c,m=5) for c in g]
    for c,r,h in lobes:
        n=int(64 if kind!='cone' else 46); u=rn.normal(size=(n,3)); u/=np.linalg.norm(u,axis=1)[:,None]; u=u[u[:,2]>-.75]; n=len(u); C=c+u*np.array([r,r,h])*rn.uniform(.80,1.04,(n,1)); N=u+rn.normal(size=(n,3))*.45; N/=np.linalg.norm(N,axis=1)[:,None]; t=np.cross(N,rn.normal(size=(n,3))); t/=np.linalg.norm(t,axis=1)[:,None]; b=np.cross(N,t); s=rn.uniform(.030,.055,(n,1))*(r/.16); q=[C-t*s-b*s*.6,C+t*s*.9-b*s*.7,C+t*s+b*s*.8,C-t*s*.8+b*s]; mid=C+N*s*.35
        for i in range(4): T.append(np.stack([q[i],q[(i+1)%4],mid],1)); P.append(np.array(pl)[rn.integers(0,4,n)])
    L.append((np.concatenate(T),np.concatenate(P))); return join(L)
def crown_near(rn,kind,pm,bare=None):
    """tree for the first 160 m: limbs, many small sprays of leaves; crown starts at a quarter of the height"""
    L=[]; bark=pm(hx(0x5f5042)); pl=np.array([pm(hx(c),m=5) for c in(0x4b7538,0x587f40,0x3d6432,0x68894c,0x466b3a)]); n,R,zc,zh={'broad':(30,.33,.62,.25),'round':(22,.23,.58,.30),'tall':(20,.15,.56,.36),'cone':(22,.2,.55,.3)}[kind]
    def limb(a,b,r0,r1):
        d=b-a; d/=np.linalg.norm(d); t=np.cross(d,[.3,.9,.1]); t/=np.linalg.norm(t); u=np.cross(d,t); k=6; A=[2*np.pi*i/k for i in range(k+1)]
        for p,q in zip(A[:-1],A[1:]): e=lambda w: t*np.cos(w)+u*np.sin(w); L.append(quad(a+e(p)*r0,a+e(q)*r0,b+e(q)*r1,b+e(p)*r1,bark))
    f=np.array([rn.normal()*.012,rn.normal()*.012,.27]); limb(np.zeros(3),f,.022,.015); lob=[]
    for i in range(n): a=i*2.399+rn.random()*.5; r=R*np.sqrt((i+.4)/n)*rn.uniform(.85,1.1); q=min(r/R,1.); lob.append((np.array([np.cos(a)*r,np.sin(a)*r,zc+zh*((1-q*q)**.5*rn.uniform(.1,1.)-.45*rn.random())]),rn.uniform(.075,.125)))
    if kind=='cone': lob=[(np.array([np.cos(i*2.399)*(1-i/n)*.13,np.sin(i*2.399)*(1-i/n)*.13,.16+.80*i/n]),.035+.085*(1-i/n)) for i in range(n)]
    if kind=='tall': lob=[(c+[0,0,rn.uniform(-.10,.14)],r*.92) for c,r in lob]
    for i in range(0,n,3): c=lob[i][0]; m=f+(c-f)*.5+np.array([0,0,-.03]); limb(f,m,.010,.006); limb(m,c,.006,.002)
    if bare is not None: bare+=lob; return join(L)
    T=[];P=[]
    for c,r in lob:
        k=300; u=rn.normal(size=(k,3)); u/=np.linalg.norm(u,axis=1)[:,None]; u=u[u[:,2]>-.7]; k=len(u); C=c+u*np.array([r,r,r*.72])*(rn.random((k,1))**.35); N=u*.7+rn.normal(size=(k,3))*.6+[0,0,.4]; N/=np.linalg.norm(N,axis=1)[:,None]; t=np.cross(N,rn.normal(size=(k,3))); t/=np.linalg.norm(t,axis=1)[:,None]; b=np.cross(N,t); s=rn.uniform(.0085,.0155,(k,1)); a0=C-b*s*1.3; a1=C+t*s*.62-b*s*.1-N*s*.18; a2=C+b*s*1.3-N*s*.4; a3=C-t*s*.62-b*s*.1-N*s*.18; m=pl[rn.integers(0,5,k)]; T+= [np.stack([a0,a1,a2],1),np.stack([a0,a2,a3],1)]; P+= [m,m]
    L.append((np.concatenate(T),np.concatenate(P))); return join(L)
def crown_fine(rn,kind,pm):
    """tree for the first 250 m of the large pictures: five times as many leaves as crown_near, each half as long, folded along the middle and bent"""
    L=[]; T0,P0=crown_near(rn,kind,pm,L); T=[];P=[]; pl=np.array([pm(hx(c),m=5) for c in(0x4b7538,0x587f40,0x3d6432,0x68894c,0x466b3a,0x5b7c36)])
    for c,r in L:
        k=1700; u=rn.normal(size=(k,3)); u/=np.linalg.norm(u,axis=1)[:,None]; u=u[u[:,2]>-.7]; k=len(u); tw=rn.integers(0,90,k); q=rn.normal(size=(90,3))*.10   # leaves sit in tufts on twigs
        C=c+(u*(rn.random((k,1))**.33)*.93+q[tw])*np.array([r,r,r*.72]); N=u*.7+rn.normal(size=(k,3))*.5+[0,0,.45]; N/=np.linalg.norm(N,axis=1)[:,None]; t=np.cross(N,rn.normal(size=(k,3))); t/=np.linalg.norm(t,axis=1)[:,None]; b=np.cross(N,t); s=rn.uniform(.0040,.0072,(k,1)); a0=C-b*s*1.5; a4=C+b*s*1.5-N*s*.9; mi=C+b*s*.1-N*s*.12; a1=C+t*s*.62+N*s*.16; a3=C-t*s*.62+N*s*.16; m=pl[rn.integers(0,6,k)]
        T+= [np.stack([a0,a1,mi],1),np.stack([a1,a4,mi],1),np.stack([a4,a3,mi],1),np.stack([a3,a0,mi],1)]; P+= [m]*4
    return join([(T0,P0),(np.concatenate(T),np.concatenate(P))])
def crown_open(rn,kind,pm):
    """light crown close to the camera: limbs and twigs that end in feathered sprays of leaflets, open towards the edge, closed towards the middle"""
    L=[]; T0,P0=crown_near(rn,kind,pm,L); T=[];P=[]; pl=np.array([pm(hx(c),m=5) for c in(0x4b7538,0x587f40,0x3d6432,0x68894c)]); bark=pm(hx(0x5f5042)); mid=np.mean([c for c,r in L],0)
    for c,r in L:
        for j in range(int(rn.integers(9,14))):
            e=c+rn.normal(size=3)*np.array([r,r,r*.7])*.62; d=e-mid; d/=np.linalg.norm(d)+1e-9; w=np.cross(e-c,[.2,.3,1.]); w/=np.linalg.norm(w); T.append(np.array([[c-w*.0018,c+w*.0018,e]])); P.append(np.full(1,bark))
            for v in range(6): # sprays: a stem of .3 m, leaflets in pairs, tips hanging
                a=d*.8+rn.normal(size=3)*.75; a/=np.linalg.norm(a); l=rn.uniform(.030,.052); k=8; u=np.linspace(.15,1.,k)[:,None]; S=e+a*l*u-np.array([0,0,1.])*(l*.45*u**2); n=np.cross(a,rn.normal(size=3)); n/=np.linalg.norm(n); m=pl[rn.integers(0,4)]; T.append(np.array([[e-n*.0007,e+n*.0007,S[-1]]])); P.append(np.full(1,bark))
                for g in(-1,1): q=(n*g+a*.75)[None]*np.ones((k,1))+rn.normal(size=(k,3))*.16-[0,0,.18]; q/=np.linalg.norm(q,axis=1)[:,None]; s_=rn.uniform(.011,.016,(k,1))*(1.05-.35*u); f_=np.cross(q,a+rn.normal(size=(k,3))*.5); f_/=np.linalg.norm(f_,axis=1)[:,None]; h_=S+q*s_*.45; tip=S+q*s_; T+=[np.stack([S,h_+f_*s_*.17,tip],1),np.stack([S,tip,h_-f_*s_*.17],1)]; P+=[np.full(k,m)]*2
    return join([(T0,P0),(np.concatenate(T),np.concatenate(P))])
def twig(rn,pm):
    """end of a branch right at the camera: broad leaves in tufts at the tips of a few shoots"""
    T=[];P=[]; pl=np.array([pm(hx(c),m=5) for c in(0x3f5f2e,0x4a6a34,0x35522a)]); bark=pm(hx(0x4a4036)); top=np.array([0,0,.60])
    def rod(a,b,r): d=b-a; w=np.cross(d,[.3,.2,1.]); w/=np.linalg.norm(w); T.append(np.array([[a-w*r,a+w*r,b+w*r*.6],[a-w*r,b+w*r*.6,b-w*r*.6]])); P.append(np.full(2,bark))
    rod(top-np.array([0,0,.16]),top,.012)
    for i in range(84):
        an=i*2.399; e=top+np.array([np.cos(an)*(q_:=.27*np.sqrt(rn.random())),np.sin(an)*q_,rn.uniform(-.24,.24)*(1.15-q_*2.2)]); rod(top-np.array([0,0,.1]),e,.006)
        for j in range(int(rn.integers(6,9))):
            b=j*2.399+rn.random(); d=np.array([np.cos(b),np.sin(b),rn.uniform(-.25,.75)])+(e-top)*1.5; d/=np.linalg.norm(d); l=rn.uniform(.10,.16); s=np.cross(d,[0,0,1.]); s/=np.linalg.norm(s); f=lambda t,q: e+d*l*t-np.array([0,0,1.])*l*.30*t*t+s*q*l*.24*np.sin(np.pi*min(.06+t*.92,1.))**.8
            for t0,t1 in zip(np.linspace(0,1,6)[:-1],np.linspace(0,1,6)[1:]): T.append(np.array([[f(t0,-1),f(t0,1),f(t1,1)],[f(t0,-1),f(t1,1),f(t1,-1)]])); P.append(np.full(2,pl[rn.integers(0,3)]))
    return np.concatenate(T),np.concatenate(P)
def palm_near(rn,pm):
    """palm with feathered fronds: every leaflet is a narrow bent strip"""
    L=[]; bark=pm(hx(0x7a7064)); rib=pm(hx(0x6f8040)); pl=np.array([pm(hx(c),m=5) for c in(0x4d7a34,0x5b8a3e,0x446c30)]); A=np.linspace(0,2*np.pi,8)
    for z0,z1,r0,r1 in((0,.06,.026,.017),(.06,.55,.017,.014),(.55,.74,.014,.013),(.74,.82,.016,.010)):
        for p,q in zip(A[:-1],A[1:]): e=lambda w,r,z: np.array([np.cos(w)*r,np.sin(w)*r,z]); L.append(quad(e(p,r0,z0),e(q,r0,z0),e(q,r1,z1),e(p,r1,z1),bark if z0<.7 else rib))
    T=[];P=[]
    for i in range(24):
        a=i*2.399+rn.random()*.3; e=1.25-1.65*(i/24)+rn.normal()*.08; l=rn.uniform(.30,.38); d=np.array([np.cos(a),np.sin(a),0]); s=np.array([-d[1],d[0],0]); f=lambda t: np.array([0,0,.815])+d*(l*t*np.cos(e*.7))+np.array([0,0,1.])*(l*t*np.sin(e)-.50*l*t*t*1.5); pt=[f(t) for t in np.linspace(0,1,9)]
        for p,q in zip(pt[:-1],pt[1:]): L.append(quad(p-s*.0022,p+s*.0022,q+s*.0016,q-s*.0016,rib))
        for t in np.linspace(.10,.99,46):
            c=f(t); g=f(min(t+.02,1.02))-c; g/=np.linalg.norm(g); w=.105*np.sin(np.pi*min(.16+.80*t,1))**.7+.012
            for sg in(-1,1):
                o=g*.62+s*sg*.80+np.array([0,0,.22]); o/=np.linalg.norm(o); m1=c+o*w*.55; m2=c+o*w+np.array([0,0,-w*.42]); h=g*.0042; k=pl[rn.integers(0,3)]; T+= [np.stack([c-h*.6,c+h*.6,m1+h]),np.stack([c-h*.6,m1+h,m1-h]),np.stack([m1-h,m1+h,m2])]; P+= [k]*3
    L.append((np.array(T),np.array(P))); return join(L)
def vehicle(kind,pm,left,macau=False):
    """x forward, metres. body paint = material with seed 1 (colour chosen per instance)"""
    gl=pm((.03,.035,.04),m=1); ty=pm((.02,.02,.022)); hl=pm((.8,.8,.8),(60,56,48)); tl=pm((.4,.02,.02),(9,.35,.15)); L=[]
    def common(l,w,z):
        for s in(-1,1): L.append(box(l/2-.10,s*(w/2-.33)-.18,z,l/2+.02,s*(w/2-.33)+.18,z+.14,hl)); L.append(box(-l/2-.02,s*(w/2-.27)-.2,z+.12,-l/2+.05,s*(w/2-.27)+.2,z+.26,tl))
    def wheels(xs,w,r):
        for x in xs:
            for s in(-1,1): L.append(box(x-r,s*(w/2-.12)-.12,0,x+r,s*(w/2-.12)+.12,2*r,ty,r*.3,0))
    if kind in('car','taxi'):
        l,w=4.5,1.78; p=pm((.5,.5,.5),seed=1) if kind=='car' else pm(hx(0x121214) if macau else hx(0xb3201f)); L+= [box(-l/2,-w/2,.22,l/2,w/2,.82,p,.10,.06),box(-1.75,-w/2+.07,.82,1.05,w/2-.07,1.38,gl,.55,.16),box(-1.15,-w/2+.23,1.385,.45,w/2-.23,1.43,p if kind=='car' else pm(hx(0xe0d9bf) if macau else hx(0xd9d9d6)))]; common(l,w,.55); wheels((-1.35,1.4),w,.31)
        if kind=='taxi': L.append(box(-.45,-.3,1.43,-.25,.3,1.6,pm((.9,.9,.85),(3,2.7,2.1))))
    elif kind=='van': l,w=5.0,1.9; p=pm((.7,.7,.7),seed=1); L+= [box(-l/2,-w/2,.3,l/2,w/2,1.1,p,.05,.03),box(-l/2+.05,-w/2+.03,1.1,l/2-.5,w/2-.03,1.8,gl,.15,.08),box(-l/2+.2,-w/2+.1,1.8,l/2-.8,w/2-.1,1.98,p,.1,.05)]; common(l,w,.7); wheels((-1.5,1.6),w,.33)
    elif kind in('bus','dbus'):
        l,w=(12.,2.5); kind='bus' if macau else kind; h=3.1 if kind=='bus' else 4.35; p=pm(hx(0xdfe2df) if macau else hx(0xc8302a) if left else hx(0x2f7d6a)); li=pm((.7,.7,.7),(1.5,1.35,1.05)); g2=pm((.05,.05,.05),(.34,.31,.25),m=0); L.append(box(-l/2,-w/2,.3,l/2,w/2,1.15,p)); z=1.15
        for k in range(1 if kind=='bus' else 2): L.append(box(-l/2+.03,-w/2+.03,z,l/2-.03,w/2-.03,z+1.0,g2)); L.append(box(-l/2,-w/2,z+1.0,l/2,w/2,min(z+1.62,h),p,.05,.05)); z+=1.62
        for x in np.arange(-l/2,l/2+.1,1.5):
            for s in(-1,1): L.append(box(x-.05,s*w/2-.02,1.1,x+.05,s*w/2+.02,h-.4,p))
        L.append(quad([l/2+.03,-.9,h-.62],[l/2+.03,.9,h-.62],[l/2+.03,.9,h-.22],[l/2+.03,-.9,h-.22],pm((.1,.08,.02),(4,2.2,.3)))); common(l,w,.6); wheels((-3.4,4.),w,.48)
    else:
        l,w=8.5,2.4; p=pm((.6,.6,.6),seed=1); L+= [box(-l/2,-w/2,.9,l/2-2.1,w/2,3.3,pm(hx(0xdfe0dc))),box(l/2-1.95,-w/2+.05,.5,l/2,w/2-.05,1.4,p),box(l/2-1.9,-w/2+.08,1.4,l/2-.05,w/2-.08,2.4,gl,.2,.08)]; common(l,w,.7); wheels((-2.6,3.),w,.48)
    return join(L)
def ferry(pm,double=True):
    """generic double-ended harbour ferry, 34 x 9 m; hull green, superstructure white, lit saloons"""
    h=pm(hx(0x2f5d46)); wh=pm(hx(0xe9e6da)); win=pm((.05,.05,.05),(1.5,1.2,.75)); dk=pm(hx(0x8c8272)); L=[]; n=9; xs=np.linspace(-17,17,n); hw=lambda x: 4.4*(1-abs(x/17.4)**3.2)
    for a,b in zip(xs[:-1],xs[1:]):
        for s in(-1,1): L.append(quad([a,s*hw(a)*.85,-.6],[b,s*hw(b)*.85,-.6],[b,s*hw(b),1.7],[a,s*hw(a),1.7],h))
        L.append(quad([a,-hw(a),1.6],[b,-hw(b),1.6],[b,hw(b),1.6],[a,hw(a),1.6],dk))
    for z,l,w in((1.7,14.5,3.9),(4.3,13.0,3.6)):
        L.append(box(-l,-w,z,l,w,z+.8,wh)); L.append(box(-l+.3,-w+.15,z+.8,l-.3,w-.15,z+2.0,win)); L.append(box(-l-.6,-w-.3,z+2.0,l+.6,w+.3,z+2.3,wh))
        for x in np.arange(-l,l+.1,2.4):
            for s in(-1,1): L.append(box(x-.12,s*w-.08,z+.8,x+.12,s*w+.08,z+2.0,wh))
    for x in(-9,9): L.append(box(x-1.5,-1.6,6.6,x+1.5,1.6,8.7,wh))
    L.append(box(-1.2,-1.,6.6,1.2,1.,10.2,h,.2,.2)); L.append(box(-.05,-.05,10,.05,.05,14,wh)); L.append(box(-.11,-.11,14,.11,.11,14.2,pm((1,1,1),(26,25,21)))); L.append(box(8.9,-1.9,7.5,9.1,-1.65,7.8,pm((.5,0,0),(60,3,1)))); L.append(box(8.9,1.65,7.5,9.1,1.9,7.8,pm((0,.5,0),(2,50,14)))); return join(L)
def barge(pm):
    d=pm(hx(0x5b4a40)); g=pm(hx(0x7c7f80)); wh=pm(hx(0xdad7cc)); w=pm((.05,.05,.05),(1.,.8,.5)); L=[box(-22,-6.5,-.5,22,6.5,2.2,d,.6,.3),box(-20,-5.5,2.2,10,5.5,2.9,g),box(13,-4,2.2,20,4,5.4,wh),box(13.4,-3.6,5.4,18,3.6,7.6,w),box(13,-4,7.6,18.5,4,7.9,wh),box(8.7,-.5,2.2,9.7,.5,18,pm(hx(0xc09a3a)),.3,.3),box(-6,-.25,16.5,9,.25,17.2,pm(hx(0xc09a3a))),box(15,-.05,7.9,15.1,.05,12,wh),box(14.9,-.15,12,15.2,.15,12.3,pm((1,1,1),(120,115,100)))]; return join(L)
def person(pm,step):
    """1.7 m figure; seed 3 = clothes above, 4 = clothes below, 5 = hair and skin tones per instance"""
    a,b,sk,hr=pm((.4,.4,.4),seed=3),pm((.1,.1,.12),seed=4),pm(hx(0xb98d70)),pm((.02,.016,.014)); s=step; L=[box(-.075+s,.02,0,.075+s,.15,.82,b,.02,.01),box(-.075-s,-.15,0,.075-s,-.02,.82,b,.02,.01),box(-.11,-.19,.80,.11,.19,1.42,a,.02,.03),box(-.06-s*.8,.19,.82,.05-s*.8,.27,1.38,a),box(-.06+s*.8,-.27,.82,.05+s*.8,-.19,1.38,a),box(-.05,-.05,1.42,.05,.05,1.50,sk),box(-.095,-.08,1.48,.095,.08,1.70,sk,.02,.02),box(-.105,-.088,1.58,.06,.088,1.73,hr,.03,.03)]
    if step>.1: L.append(box(-.26,-.14,1.0,-.11,.14,1.36,b))
    return join(L)
def disc(x,y,z,r,p,s=1,n=16):
    """round lens in the plane x, facing x*s"""
    a=np.linspace(0,2*np.pi,n+1)*s; P=np.c_[np.full(n+1,x),y+r*np.cos(a),z+r*np.sin(a)]; return np.stack([np.broadcast_to([x,y,z],(n,3)),P[:-1],P[1:]],1),np.full(n,p)
def visor(x,y,z,r,l,p,s=1,n=10):
    """hood over a lens, open below, seen from both sides"""
    a=np.radians(np.linspace(-20,200,n+1)); o=[]
    for i in range(n): q=lambda k,e:[x+s*e*(1 if .05<k/n<.95 else .5),y+r*np.cos(a[k]),z+r*np.sin(a[k])]; o+=[quad(q(i,0),q(i,l),q(i+1,l),q(i+1,0),p),quad(q(i,0),q(i+1,0),q(i+1,l),q(i,l),p)]
    return join(o)
def signal(pm):
    """vehicle signal with three round lenses, on the back the two lenses for pedestrians; lenses that are off are almost black"""
    p=pm(hx(0x8d9296)); k=pm((.02,.02,.02)); L=[box(-.05,-.05,0,.05,.05,3.6,p),box(-.16,-.17,2.44,.10,.17,3.56,k)]
    for z,c,e in((3.36,(.85,.03,.02),(26,.9,.4)),(3.0,(.055,.035,.006),(0,0,0)),(2.64,(.006,.04,.024),(0,0,0))): L+= [disc(.103,0,z,.105,pm(c,e)),visor(.10,0,z,.125,.17,k)]
    for z,c,e in((3.14,(.05,.008,.006),(0,0,0)),(2.78,(.02,.62,.30),(.5,14,6.5))): L+= [disc(-.163,0,z,.10,pm(c,e),-1),visor(-.16,0,z,.12,.13,k,-1)]
    return join(L)
def shelter(pm,left):
    f=pm(hx(0x6f7679),m=2); r=pm(hx(0xc9ccca)); g=pm((.6,.7,.7),m=1); li=pm((.8,.8,.8),(2.2,2.1,1.9)); ad=pm((.45,.40,.34),(.62,.50,.36)); L=[]
    for x in(-3.4,0,3.4): L.append(box(x-.05,.75,0,x+.05,.85,2.5,f))
    L+= [box(-3.8,-.9,2.5,3.8,1.0,2.62,r),box(-3.3,.78,.5,0,.81,2.2,g),box(.1,.76,.6,3.3,.84,.66,f),box(-2.8,.3,.42,-.5,.7,.48,f),quad([-3.2,-.2,2.495],[-3.2,.0,2.495],[3.2,.0,2.495],[3.2,-.2,2.495],li),box(3.45,-.7,.35,3.6,.7,2.2,ad)]; return join(L)
def stop(pm,left): p=pm(hx(0x9aa0a2)); s=pm((.75,.75,.7),(.25,.25,.23)); return join([box(-.04,-.04,0,.04,.04,2.9,p),box(-.03,-.26,2.2,.03,.26,2.9,pm(hx(0xb5322c) if left else hx(0x2b6aa8),(.5,.08,.06) if left else (.06,.2,.5))),box(-.035,-.24,1.1,.035,.24,2.0,s)])
def entrance(pm):
    """stair head of a metro exit, 6 x 3.2 m, x = way in"""
    st=pm(hx(0xc4c2ba)); g=pm((.6,.72,.72),m=1); li=pm((.85,.85,.82),(2.6,2.5,2.25)); fl=pm((.5,.5,.48),(.5,.48,.42)); f=pm(hx(0x7b8386),m=2); L=[]
    for s in(-1,1): L+= [box(-3,s*1.5-.08,0,3,s*1.5+.08,1.05,st),box(-2.9,s*1.5-.02,1.05,2.9,s*1.5+.02,2.7,g)]+[box(x-.05,s*1.5-.05,1.05,x+.05,s*1.5+.05,2.8,f) for x in(-2.9,0,2.9)]
    L+= [box(-3.5,-1.8,2.8,3.2,1.8,3.0,st),box(2.9,-1.5,0,3.0,1.5,2.8,st),quad([-3.0,-.9,2.79],[-3.0,-.6,2.79],[2.6,-.6,2.79],[2.6,-.9,2.79],li),quad([-3.0,.6,2.79],[-3.0,.9,2.79],[2.6,.9,2.79],[2.6,.6,2.79],li),quad([-2.9,-1.42,.03],[2.8,-1.42,.03],[2.8,1.42,.03],[-2.9,1.42,.03],fl)]; return join(L)
def pylon(pm):
    """lattice tower, unit height 1, square base .18"""
    p=pm(hx(0x9da3a5),m=2); L=[]; w=lambda z: .09*(1-z)**1.25+.012
    def bar(a,b,r=.0035):
        a,b=np.array(a,float),np.array(b,float); d=b-a; d/=np.linalg.norm(d); t=np.cross(d,[.31,.2,.9]); t/=np.linalg.norm(t); u=np.cross(d,t)
        for q in(t,u): L.append(quad(a-q*r,a+q*r,b+q*r,b-q*r,p))
    zs=[0,.16,.31,.45,.57,.68,.78,.88,1.]
    for z0,z1 in zip(zs[:-1],zs[1:]):
        a,b=w(z0),w(z1); A=[(-a,-a,z0),(a,-a,z0),(a,a,z0),(-a,a,z0)]; B=[(-b,-b,z1),(b,-b,z1),(b,b,z1),(-b,b,z1)]
        for i in range(4): bar(A[i],B[i],.0045); bar(A[i],B[(i+1)%4],.0025); bar(A[(i+1)%4],B[i],.0025); bar(B[i],B[(i+1)%4],.0025)
    for z,l in((.70,.20),(.82,.17),(.93,.13)):
        for s in(-1,1): bar((0,0,z+.03),(0,s*l,z)); bar((0,0,z-.015),(0,s*l,z)); bar((0,s*l,z),(0,s*l,z-.04),.002)
    return join(L)
def make(pm,left,macau=False):
    rn=np.random.default_rng(3); M=[crown(rn,k,pm) for k in('broad','broad','broad','round','round','tall','cone','palm')]; names=['broad0','broad1','broad2','round0','round1','tall','cone','palm']
    for k in('car','taxi','van','bus','dbus','truck'): M.append(vehicle(k,pm,left,macau)); names.append(k)
    import vessels; M+= [vessels.ferry(pm),vessels.barge(pm)]; names+= ['ferry','barge']
    for k in('broad','broad','round'): M.append(crown_near(rn,k,pm)); names.append('near_'+k)
    for k,m in(('person0',person(pm,.06)),('person1',person(pm,.17)),('signal',signal(pm)),('shelter',shelter(pm,left)),('stop',stop(pm,left)),('entrance',entrance(pm)),('pylon',pylon(pm))): M.append(m); names.append(k)
    for k,m in zip(people.NAMES,people.people(pm)): M.append(m); names.append(k)   # detailed figures for close views
    for k,m in zip(vehicles.NAMES,vehicles.vehicles(pm,left,macau)): M.append(m); names.append(k)   # vehicles for close views
    for k in('tall','cone'): M.append(crown_near(rn,k,pm)); names.append('near_'+k)
    for i,k in enumerate(('broad','broad','round','tall','cone')): M.append(crown_fine(rn,k,pm)); names.append('fine%d'%i)
    M.append(palm_near(rn,pm)); names.append('near_palm')
    for i,k in enumerate(('broad','round')): M.append(crown_open(np.random.default_rng(21+i),k,pm)); names.append('open%d'%i)
    M.append(twig(np.random.default_rng(31),pm)); names.append('twig')
    import boats
    for k,m in zip(boats.NAMES,boats.boats(pm)): M.append(m); names.append(k)   # moored craft
    return M,names
