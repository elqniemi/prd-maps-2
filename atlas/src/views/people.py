"""pedestrians for close views: 24 figures (walking, standing, with bag, backpack, phone, skirt), about 700 triangles each. x = walking direction, z 0 = ground.
people(pm) -> [(triangles [n,3,3], pm index)], same form as lumen/meshes.py. Clothing colours per instance: material seed 3 (upper) and 4 (lower)."""
import numpy as np
def _hx(h): c=np.array([h>>16&255,h>>8&255,h&255])/255.; return tuple(np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4))
def tube(P,rx,ry,n=10,caps=True,up=(1,0,0)):
    """closed tube through the points P; ry = half width across the walking direction, rx along it"""
    P=np.asarray(P,float); m=len(P); rx,ry=np.broadcast_to(rx,m).astype(float),np.broadcast_to(ry,m).astype(float); t=np.gradient(P,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; y=np.cross(t,np.broadcast_to(up,(m,3)).astype(float)); y/=np.maximum(np.linalg.norm(y,axis=1),1e-6)[:,None]; x=np.cross(y,t); a=np.arange(n)/n*2*np.pi; R=P[:,None]+x[:,None]*np.cos(a)[None,:,None]*rx[:,None,None]+y[:,None]*np.sin(a)[None,:,None]*ry[:,None,None]; Q=np.roll(R,-1,1); o=[np.stack([R[:-1],Q[:-1],Q[1:]],2).reshape(-1,3,3),np.stack([R[:-1],Q[1:],R[1:]],2).reshape(-1,3,3)]
    if caps:
        for e,s in((0,1),(-1,-1)): c=np.broadcast_to(P[e],(n,3)); o.append(np.stack([c,Q[e],R[e]] if s>0 else [c,R[e],Q[e]],1))
    return np.concatenate(o)
def ball(c,r,n=10,k=6,cut=None):
    f=np.linspace(-np.pi/2,np.pi/2,k+1); f[0]+=.05; f[-1]-=.05; P=np.c_[np.zeros(k+1),np.zeros(k+1),np.sin(f)*r[2]]+c; return tube(P,np.cos(f)*r[0],np.cos(f)*r[1],n)
def figure(pm,stride=.2,lean=.02,skirt=False,hair='short',bag=None,phone=False,wide=1.,sleeve=.45,shorts=False,skin=0xc49a7c,size=1.,haircol=0x1d1815,shoe=None,bagcol=0x33373c,tilt=0.):
    top,low,sk,hr,sh=pm((.4,.4,.4),seed=3),pm((.1,.1,.12),seed=4),pm(_hx(skin)),pm(_hx(haircol)),pm(_hx(0x2b2a2a)); wh=pm(_hx(0xdedcd6)); bg=pm(_hx(bagcol)); L=[]; add=lambda t,m: L.append((t,np.full(len(t),m))); w=wide
    for s in(-1,1):
        a=s*stride; hip,kn,an=np.array([0,s*.085*w,.88]),np.array([a*.55+.05,s*.080*w,.48]),np.array([a*1.15-(.05 if a<0 else 0),s*.075*w,.09+(.07 if a<-.05 else 0)]); c=(kn+an)/2+[-.02,0,.03]; lm=sk if skirt or shorts else low
        if shorts: mid=hip+(kn-hip)*.8; add(tube([hip,(hip+mid)/2,mid],[.092*w,.088*w,.085],[.085*w,.082*w,.078]),low); add(tube([mid,kn,c,an+[0,0,-.05]],[.056,.052,.055,.034],[.054,.050,.050,.032],8),sk)
        else: add(tube([hip,(hip+kn)/2,kn,c,an+[0,0,-.045]],[.090*w,.078*w,.058,.058,.045] if not skirt else [.07,.066,.05,.053,.034],[.085*w,.075*w,.056,.054,.042] if not skirt else [.07,.066,.05,.05,.032]),lm)
        t=.35 if a<-.05 else 0; d=np.array([np.cos(t),0,-np.sin(t)]); u=an*[1,1,0]+[0,0,an[2]-.05]; add(tube([u-d*.07,u,u+d*.10,u+d*.17],[.028,.045,.036,.018],[.034,.040,.046,.028],8,up=(0,0,1)),wh if (bag=='pack' or shorts) else sh)
    b=lambda z: np.array([lean*(z-.9)/.5,0,z]); W=.93 if skirt else 1.
    if skirt: add(tube([b(.98),b(.84),b(.66),b(.52)],[.095,.13,.165,.185],[.125,.165,.18,.185],12),low)
    add(tube([b(.86),b(.96),b(1.10),b(1.24),b(1.36),b(1.43),b(1.47)],np.array([.105,.098,.100,.115,.105,.075,.050])*w,np.array([.156,.146,.144,.164,.180,.140,.062])*w*W,12),top)
    add(tube([b(1.44),b(1.54)],[.050,.048],[.050,.046],8),sk); hd=b(1.63)+[.02,0,0]; add(ball(hd,(.092,.074,.115),10,6),sk); add(ball(hd+[.094,0,-.012],(.016,.012,.018),6,3),sk)
    add(ball(hd+[-.018,0,.030],(.096,.084,.100),10,6),hr)
    if hair=='long': add(tube([hd+[-.055,0,.03],hd+[-.085,0,-.08],hd+[-.085,0,-.22],hd+[-.075,0,-.30]],[.05,.045,.035,.015],[.08,.088,.085,.05],10),hr)
    if hair=='bun': add(ball(hd+[-.10,0,.075],(.04,.045,.04),8,4),hr)
    if hair=='cap': add(ball(hd+[-.005,0,.055],(.100,.088,.075),10,5),bg); add(tube([hd+[.07,0,.055],hd+[.15,0,.04]],[.012,.008],[.075,.055],8,up=(0,0,1)),bg)
    for s in(-1,1):
        a=-s*stride*.85; S=b(1.40)+[0,s*.175*w*W,0]; E=S+[a*.35-.02,s*.055,-.27]; H=E+[a*.55+.07,-s*.015,-.225]
        if phone and s>0: E=S+[.05,.06,-.26]; H=E+[.21,-.07,.10]
        m=S+(E-S)*(sleeve/.5 if sleeve<.5 else 1); add(tube([S+[0,-s*.03,.02],S+[0,0,-.03],m],[.042,.049,.047],[.040,.047,.046],8),top)
        if sleeve<.5: add(tube([m,E,H],[.040,.036,.026],[.040,.036,.026],8),sk)
        else: add(tube([E,H],[.048,.036],[.048,.036],8),top)
        add(ball(H+(H-E)*.18,(.036,.022,.050),7,4),sk)
        if phone and s>0: q=H+[.05,-.01,.05]; add(tube([q+[-.03,0,-.05],q+[.02,0,.06]],[.006,.006],[.036,.036],6),pm((.02,.02,.025),(.9,1.0,1.15)))
        if bag=='tote' and s<0: h=H+(H-E)*.3; add(tube([h+[0,0,-.02],h+[0,-.01,-.20]],[.004,.004],[.05,.06],6),bg); add(tube([h+[0,-.01,-.20],h+[0,-.01,-.30],h+[0,-.01,-.50]],[.15,.17,.16],[.045,.055,.05],8),wh)
    if bag=='pack': add(tube([b(1.40)+[-.13,0,0],b(1.32)+[-.17,0,0],b(1.12)+[-.18,0,0],b(.98)+[-.15,0,0]],[.05,.075,.085,.05],[.09,.13,.14,.11],10),bg)
    if bag=='sling': add(tube([b(1.02)+[.03,.20,0],b(.93)+[.03,.21,0],b(.82)+[.03,.20,0]],[.11,.12,.10],[.035,.045,.035],8),bg)
    t=np.concatenate([a for a,_ in L])*[size,size,size]
    if size<.85: k=t[...,2]>1.40*size; t[k]=(t[k]-[0,0,1.40*size])*1.18+[0,0,1.40*size]   # children: larger head
    if tilt: k=np.clip((t[...,2]-1.45*size)/(.1*size),0,1); t[...,0]+=k*tilt*(t[...,2]-1.45*size); t[...,2]-=k*abs(tilt)*.02   # head bent forward
    return t,np.concatenate([m for _,m in L])
SET=[dict(stride=.20),dict(stride=.24,bag='pack',hair='short'),dict(stride=.11,skirt=True,hair='long',bag='sling',wide=.9,skin=0xd0a88a,size=.94),dict(stride=.03,phone=True,tilt=.25),dict(stride=.18,hair='long',bag='tote',wide=.88,sleeve=.5,skin=0xd2ab8e,size=.93),dict(stride=.02,hair='cap',shorts=True,wide=1.06),dict(stride=.22,phone=True,hair='bun',wide=.9,skin=0xcfa686,size=.95),dict(stride=.21,sleeve=.5,bag='tote',wide=1.08),dict(stride=.19,shorts=True,bag='sling',skin=0xb98a69),dict(stride=.04,skirt=True,hair='bun',bag='tote',wide=.92,size=.94),
    dict(stride=.13,wide=1.12,haircol=0x9a958e,size=.95,lean=.05,bag='tote',bagcol=0x8a2f2a),dict(stride=.12,hair='bun',haircol=0xb5b0a8,wide=1.02,size=.89,lean=.06,sleeve=.5),dict(stride=.17,size=.70,shorts=True,bag='pack',bagcol=0x2f5f9a,skin=0xcfa686),dict(stride=.15,size=.62,hair='long',wide=.95,skin=0xd2ab8e),dict(stride=.27,sleeve=.5,wide=1.02,hair='short',bag='sling',bagcol=0x5a4632),dict(stride=.23,hair='long',haircol=0x4a3222,wide=.86,shorts=True,skin=0xd6b196,size=.95),dict(stride=.21,hair='cap',bag='pack',bagcol=0x77806a,shorts=True,wide=1.04,size=1.03),dict(stride=.10,skirt=True,hair='bun',wide=.88,sleeve=.5,bag='tote',bagcol=0xb8a888,size=.96),
    dict(stride=.25,wide=.94,hair='short',haircol=0x3a2a20,phone=True,tilt=.3,size=1.02),dict(stride=.20,wide=1.16,sleeve=.45,bag=None,size=.98,skin=0xb98a69),dict(stride=.03,sleeve=.5,wide=1.1,hair='short',haircol=0x8d8880,size=.97),dict(stride=.05,hair='long',phone=True,tilt=.25,wide=.87,bag='sling',size=.94),dict(stride=.02,shorts=True,bag='pack',bagcol=0x9a3f35,hair='short',size=1.01),dict(stride=.04,skirt=True,hair='long',haircol=0x4a3222,wide=.86,size=.95)]
STAND=[3,5,9,20,21,22,23]; WALK=[i for i in range(len(SET)) if i not in STAND]; RARE=[12,13]   # RARE: children, one in twelve at most
def people(pm): return [figure(pm,**k) for k in SET]
NAMES=['walker%d'%i for i in range(len(SET))]
if __name__=='__main__':                                             # picture of all figures: people.py out.png
    import sys; from PIL import Image; pal=[]
    def pm(c,e=(0,0,0),m=0,seed=0): pal.append({3:[(.75,.74,.7),(.3,.4,.6),(.4,.08,.08),(.05,.06,.08)][len(pal)//5%4],4:(.05,.07,.12)}.get(seed,c)); return len(pal)-1
    W,H=1800,700; im=np.full((H,W,3),.62); zb=np.full((H,W),-9.); s=330.
    for i,(t,m) in enumerate(people(pm)):
        a=np.radians(35 if i%2 else -40); R=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]]); v=t@R.T; n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]); n/=np.linalg.norm(n,axis=1)[:,None]+1e-9; k=(i%2)*.0; px=np.stack([90+i*178+v[...,1]*s,H-60-v[...,2]*s],-1)
        for q,z,nn,c in zip(px,v[...,0],n,m):
            x0,y0=np.floor(q.min(0)).astype(int); x1,y1=np.ceil(q.max(0)).astype(int); X,Y=np.meshgrid(np.arange(max(x0,0),min(x1+1,W)),np.arange(max(y0,0),min(y1+1,H))); d=(q[1,0]-q[0,0])*(q[2,1]-q[0,1])-(q[2,0]-q[0,0])*(q[1,1]-q[0,1])
            if abs(d)<1e-6 or not X.size: continue
            b=((X-q[0,0])*(q[2,1]-q[0,1])-(q[2,0]-q[0,0])*(Y-q[0,1]))/d; g=((q[1,0]-q[0,0])*(Y-q[0,1])-(X-q[0,0])*(q[1,1]-q[0,1]))/d; k=(b>=0)&(g>=0)&(b+g<=1); zz=z[0]+b*(z[1]-z[0])+g*(z[2]-z[0]); sub=zb[Y[0,0]:Y[-1,0]+1,X[0,0]:X[0,-1]+1]; k&=zz>sub; sub[k]=zz[k]; im[Y[k],X[k]]=np.clip((np.array(pal[c]))*(.45+.75*max(0,nn@np.array([.6,-.35,.72])))+.0,0,1)**(1/2.2)
    print([len(t) for t,_ in people(pm)]); Image.fromarray((im*255).astype('u1')).save(sys.argv[1])
