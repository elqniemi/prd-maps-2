"""Foreground objects of single views (key "extras" of a camera): harbour railing along a mapped quay edge, red-sailed junks. Called from rail_mesh.py.
{"type":"railing","line":[[lon,lat],…],"in":0.6, "z": level above the sea, else the ground}   {"type":"junk","at":[lon,lat,bearing]}
{"type":"cship","at":[lon,lat,bearing],"size":[length,beam,deck height],"seed":n}"""
import numpy as np, sys
sys.path.insert(0,'/home/user/prd-atlas/src/common'); from proj import ll2xy
from rail_mesh import lin,quads
def junk(pm):
    """three-masted junk, 28 m long, battened red sails; x = bow, water line at z 0"""
    wood,dark,deck,trim,mast,sail,bat=[pm(lin(h),e) for h,e in((0x5a2f22,(0,0,0)),(0x3a211a,(0,0,0)),(0x9a7a58,(0,0,0)),(0xb08a4a,(.05,.035,.015)),(0x6b4a33,(0,0,0)),(0xa8321f,(.10,.016,.008)),(0x54241a,(0,0,0)))]; lamp=pm((.9,.8,.6),(3.,1.9,.9)); T=[];K=[]
    def q(a,b,c,d,m): T.append(quads(*[np.array([p],float) for p in(a,b,c,d)])); K.extend([m,m])
    def bx(x0,y0,z0,x1,y1,z1,m):
        p=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
        for i in((4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)): q(*[p[k] for k in i],m)
    X=np.linspace(-13.5,14,15); s=(X+13.5)/27.5; W=3.9*np.clip(1-np.abs((s-.42)/.62)**2.6,.16,1); W[0]=2.6; W[1]=3.1; Z=1.9+3.0*np.clip((.30-s)/.30,0,1)**1.4+1.7*np.clip((s-.70)/.30,0,1)**1.6
    for i in range(14):
        a,b=i,i+1
        for y in(-1,1):
            q((X[a],y*W[a]*.62,-.8),(X[b],y*W[b]*.62,-.8),(X[b],y*W[b]*.94,Z[b]*.55),(X[a],y*W[a]*.94,Z[a]*.55),dark); q((X[a],y*W[a]*.94,Z[a]*.55),(X[b],y*W[b]*.94,Z[b]*.55),(X[b],y*W[b],Z[b]),(X[a],y*W[a],Z[a]),wood); q((X[a],y*(W[a]+.03),Z[a]-.28),(X[b],y*(W[b]+.03),Z[b]-.28),(X[b],y*(W[b]+.03),Z[b]-.08),(X[a],y*(W[a]+.03),Z[a]-.08),trim); q((X[a],y*W[a],Z[a]),(X[b],y*W[b],Z[b]),(X[b],y*W[b],Z[b]+.75),(X[a],y*W[a],Z[a]+.75),wood)
        q((X[a],-W[a],Z[a]),(X[b],-W[b],Z[b]),(X[b],W[b],Z[b]),(X[a],W[a],Z[a]),deck)
    q((X[0],-W[0],Z[0]+.75),(X[0],W[0],Z[0]+.75),(X[0],W[0]*.6,-.8),(X[0],-W[0]*.6,-.8),wood); q((X[-1],-W[-1],Z[-1]+.75),(X[-1],W[-1],Z[-1]+.75),(X[-1],W[-1]*.6,-.8),(X[-1],-W[-1]*.6,-.8),wood)
    bx(-10.8,-2.2,4.0,-6.2,2.2,6.3,wood); bx(-11.1,-2.5,6.3,-5.9,2.5,6.5,trim); bx(-10.2,-2.23,4.9,-6.8,2.23,5.7,lamp); bx(-5.4,-2.5,4.1,4.5,2.5,4.22,deck)
    for x in np.arange(-5,4.6,2.3):
        for y in(-2.35,2.35): bx(x-.05,y-.05,1.9,x+.05,y+.05,4.1,mast)
    for mx,H,B,z0 in((9.2,14.5,5.6,4.6),(1.2,20.,8.4,4.9),(-8.6,12.5,4.6,7.0)):         # mast, sail with battens, belly to leeward
        bx(mx-.17,-.17,1.5,mx+.17,.17,H,mast); n=8; t=np.linspace(0,1,n+1); zl=z0+(H-1.2-z0)*t; zt=z0+.2+(H+.4-z0)*(t*.95+.05*t*t); lead=mx+B*.20*(1-.35*t); tr=mx-B*(.86-.10*t-.42*t**3); c=np.linspace(0,1,7)
        P=np.stack([np.stack([lead[k]+(tr[k]-lead[k])*c,.55+1.0*np.sin(np.pi*c**.8)*(1-.3*t[k]),zl[k]+(zt[k]-zl[k])*c],1) for k in range(n+1)])
        for k in range(n):
            for j in range(6): q(P[k,j],P[k,j+1],P[k+1,j+1],P[k+1,j],sail)
        for k in range(n+1):
            for j in range(6): a,b=P[k,j]+[0,.05,0],P[k,j+1]+[0,.05,0]; q(a-[0,0,.07],b-[0,0,.07],b+[0,0,.07],a+[0,0,.07],bat); a,b=a-[0,.1,0],b-[0,.1,0]; q(a-[0,0,.07],b-[0,0,.07],b+[0,0,.07],a+[0,0,.07],bat)
    return np.concatenate(T),np.array(K)
def cship(pm,L=300.,B=43.,D=13.,seed=0):
    """container ship; x = bow, water line z 0. returns triangles, materials and the boxes on deck (centre, half size, material)"""
    hull,red,deck,wh,win,met,fun=[pm(lin(h),e,**k) for h,e,k in(((0x2c4a6e,0x23282c,0x6b2430)[seed%3],(0,0,0),{}),(0x7c2f28,(0,0,0),{}),(0x7a4a3c,(0,0,0),{}),(0xe6e7e3,(.02,.02,.018),{}),(0x1a2024,(.7,.6,.42),{}),(0x9aa0a2,(0,0,0),{}),((0xd8d8d2,0xc8702c,0x2f5d8a)[seed%3],(0,0,0),{}))]; mast=pm((1,1,1),(60,56,48)); T=[];K=[]; h=L/2
    def q(a,b,c,d,m): T.append(quads(*[np.array([p],float) for p in(a,b,c,d)])); K.extend([m,m])
    def bx(x0,y0,z0,x1,y1,z1,m):
        p=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
        for i in((4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)): q(*[p[k] for k in i],m)
    X=np.r_[-h,-h+8,-h+25,np.linspace(-h+45,h-70,6),h-50,h-34,h-20,h-10,h-3,h+3]; u=np.clip((X-(h-75))/78,0,1); v=np.clip((-h+30-X)/30,0,1); Wt=B/2*(1-.98*u**2.4)*(1-.10*v); Wb=B/2*(1-np.clip(u*1.12,0,1)**1.7)*(1-.45*v); Zt=D+4.5*np.clip((X-(h-32))/35,0,1)
    for i in range(len(X)-1):
        a,b=i,i+1; ka,kb=[Wb[j]+(Wt[j]-Wb[j])*.18 for j in(a,b)]
        for y in(-1,1): q((X[a],y*Wb[a],-1.5),(X[b],y*Wb[b],-1.5),(X[b],y*kb,1.6),(X[a],y*ka,1.6),red); q((X[a],y*ka,1.6),(X[b],y*kb,1.6),(X[b],y*Wt[b],Zt[b]),(X[a],y*Wt[a],Zt[a]),hull)
        q((X[a],-Wt[a],Zt[a]-1),(X[b],-Wt[b],Zt[b]-1),(X[b],Wt[b],Zt[b]-1),(X[a],Wt[a],Zt[a]-1),deck)
    q((-h,-Wt[0],Zt[0]),(-h,Wt[0],Zt[0]),(-h,Wb[0],-1.5),(-h,-Wb[0],-1.5),hull)
    ex0=-h*.52; br=h*.36; bx(br-7,-B*.40,D-1,br+7,B*.40,D+27,wh); bx(br-8,-B/2,D+27,br+7.5,B/2,D+28,wh); bx(br-5,-B*.42,D+28,br+6,B*.42,D+31.2,wh); bx(br-1,-1,D+31,br+1,1,D+40,met); bx(br-.3,-.3,D+40,br+.3,.3,D+40.5,mast)
    fl=pm((1,1,.95),(75,68,54)); rd,gn=pm((.6,.02,.02),(5,.15,.07)),pm((.02,.6,.2),(.15,4,1.2)); dk=pm(lin(0x1a2024),(.02,.018,.014))   # side lights mark the side, they do not flood the wall; the wheelhouse is dark under way
    bx(br+5.9,-B*.41,D+29,br+6.1,B*.41,D+30.6,dk)
    for y in(-B*.40,-B*.14,B*.14,B*.40): bx(br+7.6,y-.35,D+26.4,br+7.9,y+.35,D+26.7,fl); bx(br-8.4,y-.35,D+26.4,br-8.1,y+.35,D+26.7,fl)
    for y in(-B*.34,B*.34): bx(ex0+6.4,y*.4-.3,D+20.5,ex0+6.7,y*.4+.3,D+20.8,fl)
    bx(br+2,B/2,D+28.3,br+2.6,B/2+.3,D+28.8,rd); bx(br+2,-B/2-.3,D+28.3,br+2.6,-B/2,D+28.8,gn)
    for k in range(8):
        for j in np.linspace(-B*.36,B*.36,12): bx(br+6.95,j-.45,D+2+k*3.05,br+7.05,j+.45,D+3.1+k*3.05,win)
    ex=-h*.52; bx(ex-6,-7,D-1,ex+6,7,D+22,wh); bx(ex-5,-5,D+22,ex+4,5,D+30,fun); bx(h-14,-.6,D+3,h-13,.6,D+17,met)
    rn=np.random.default_rng(seed); mt=[pm(lin(c)) for c in CC]; own=int(rn.integers(10)); c=[];hs=[];m=[]; x=-h+12
    while x<h-26:
        if min(abs(x-br),abs(x-ex))<14.2: x+=1.; continue
        w=float(np.interp(x+6,X,Wt)); n=int(2*(w-.6)/2.5); t0=int(rn.integers(4,7)) if x>br else int(rn.integers(5,8))
        if x>h-60: t0=min(t0,5)
        bx(x-1.1,-w*.97,D-1,x-.5,w*.97,D+t0*1.5,met)
        for j in range(n):
            t=t0-int(rn.random()<.25)-int(rn.random()<.12); base=own if rn.random()<.5 else int(rn.integers(10))
            for g in range(t): c.append((x+6.1,(j-(n-1)/2)*2.5,D+1.+1.3+g*2.6)); hs.append((6.05,1.21,1.28)); m.append(mt[base if rn.random()<.55 else int(rn.integers(10))])
        x+=14.6
    return np.concatenate(T),np.array(K),np.array(c),np.array(hs),np.array(m)
def extras(X):
    O,zat,pm,add,obox=X['O'],X['zat'],X['pm'],X['add'],X['obox']; n=0; J=None
    if X['view'].get('led_lamps'):                                              # lamps near the camera are warm white LED (promenades), not sodium
        for a in X['lights']: q=(np.hypot(a['p'][:,0]-X['C'][0],a['p'][:,1]-X['C'][1])<X['view']['led_lamps'])&(a['k']==0)&(a['e'][:,0]>1.7*a['e'][:,1]); w=np.array([1,.72,.44]); a['e'][q]=w*(a['e'][q]@np.array([.2126,.7152,.0722]))[:,None]/(w@np.array([.2126,.7152,.0722]))
    for e in X['view'].get('extras',[]):
        n+=1
        if e['type']=='junk':
            import vessels
            if not J:
                dk={vessels.hx(a_):vessels.hx(b_) for a_,b_ in((0xa8321f,0x7d2019),(0xa02d1c,0x751c17),(0xb03a25,0x86251c))}; J=vessels.junk(lambda c_,*a_,**k_: pm(dk.get(tuple(c_),c_),*a_,**k_))      # sails in a calm dark red
            x,y=map(float,ll2xy(*e['at'][:2])); b=np.radians(90-e['at'][2]); t=J[0]; c,s=np.cos(b),np.sin(b); add(np.stack([t[...,0]*c-t[...,1]*s+x-O[0],t[...,0]*s+t[...,1]*c+y-O[1],t[...,2]+.35],-1),0,J[1]); L=vessels.lamps('junk'); q=np.zeros(len(L),X['ldtype']); q['p']=np.c_[L[:,0]*c-L[:,1]*s+x-O[0],L[:,0]*s+L[:,1]*c+y-O[1],L[:,2]+.35]; q['e']=L[:,3:6]; q['n']=np.c_[L[:,6]*c-L[:,7]*s,L[:,6]*s+L[:,7]*c,L[:,8]]; q['k']=L[:,9]; q['r']=L[:,10]; X['lights'].append(q)
        elif e['type']=='cship':
            t,k,c,h,m=cship(pm,*e.get('size',[300,43,13]),seed=e.get('seed',0)); x,y=map(float,ll2xy(*e['at'][:2])); b=np.radians(90-e['at'][2]); cs,sn=np.cos(b),np.sin(b); f=lambda p: np.stack([p[...,0]*cs-p[...,1]*sn+x-O[0],p[...,0]*sn+p[...,1]*cs+y-O[1],p[...,2]+.35],-1); add(f(t),0,k); obox(f(c),h,np.full(len(c),cs),np.full(len(c),sn),m)
        elif e['type']=='railing':
            p=np.array([ll2xy(*q) for q in e['line']],float)-O; d=np.diff(p,axis=0); l=np.hypot(*d.T); s=np.r_[0,np.cumsum(l)]; u=np.arange(.5,s[-1],1.5); j=np.clip(np.searchsorted(s,u)-1,0,len(l)-1); t=d[j]/l[j][:,None]; c=np.stack([np.interp(u,s,p[:,k]) for k in(0,1)],1)+np.stack([-t[:,1],t[:,0]],1)*e.get('in',.6); z=np.asarray(zat(*(c+np.stack([-t[:,1],t[:,0]],1)*8).T)); z=np.full(len(z),float(e.get('z',np.median(z)))); m=len(u); st=pm(lin(0xa9aeb0),m=2); wd=pm(lin(0x7a5a40)); gr=pm(lin(0xb3aea6)); f=lambda *a: np.tile(a,(m,1)).astype(float)
            obox(np.c_[c,z+.55],f(.025,.05,.55),t[:,0],t[:,1],st); obox(np.c_[c,z+1.12],f(.76,.055,.035),t[:,0],t[:,1],wd); obox(np.c_[c,z-.9],f(.76,.45,.98),t[:,0],t[:,1],gr)
            for h in(.18,.34,.50,.66,.82,.98): obox(np.c_[c,z+h],f(.76,.010,.010),t[:,0],t[:,1],st)
        elif e['type']=='led':                                              # lit wall screen: quad between two points seen from the street, content is an invented abstract picture without text
            a,b=[np.array(ll2xy(*q),float)-O for q in e['line']]; l=np.hypot(*(b-a)); t=(b-a)/l; o=np.array([t[1],-t[0]])*e.get('out',.5); z0,z1=e['z']; c=e.get('cell',.33); nx,nz=int(l/c),int((z1-z0)/c); u,v=np.meshgrid((np.arange(nx)+.5)/nx*l/(z1-z0),(np.arange(nz)+.5)/nz); A=l/(z1-z0); mix=lambda p,q,k: p*(1-k[...,None])+q*k[...,None]; H=lambda *q: np.array(q,float); sm=lambda d: np.clip(d*nz*.8+.5,0,1); I=mix(H(.90,.20,.10),H(1.,.62,.20),np.clip(u/A*1.3,0,1)); I=mix(I,H(.98,.93,.82),np.clip(1-np.hypot((u-A*.70)/1.5,(v-.5)/.75),0,1)**.7)
            for cx,cz,r,col in((A*.70,.50,.36,H(.93,.16,.12)),(A*.70,.50,.27,H(1.,.90,.70)),(A*.70+.09,.55,.15,H(.96,.42,.10)),(A*.40,.42,.17,H(.12,.36,.62)),(A*.40-.03,.46,.09,H(.80,.90,.98)),(A*.13,.60,.13,H(1.,.85,.35))): I=mix(I,col,sm(r-np.hypot(u-cx,v-cz)))
            I=mix(I,H(.10,.20,.42),sm(.13+.05*np.sin(u*4.2)-v)); w_=np.sin(u*.9+1.7*np.sin(v*2.1+u*.35))*.5+.5; I=(H(.50,.56,.62)*(1-w_[...,None]*.35)+H(.62,.55,.47)*(w_[...,None]*.35))*(.62+.30*v[...,None]) if e.get('calm',1) else I      # what the real screen shows is not known: a quiet even glow
            if e.get('calm',1): # one surface with the mean light; the moving colours on it are drawn by bigscreen() in surf.rs (by rule, q 3)
                w3=(np.clip(I,0,1)**2.2*e.get('e',1.8)).reshape(-1,3).mean(0); P=[np.r_[a+o,z0],np.r_[b+o,z0],np.r_[b+o,z1],np.r_[a+o,z1]]; add(np.array([[P[0],P[1],P[2]],[P[0],P[2],P[3]]]),0,np.full(2,pm((.03,.03,.035),tuple(w3),seed=10))); continue
            I=np.round(np.clip(I,0,1)*40)/40; e0=e.get('e',1.8); ids={}; k=np.zeros((nz,nx),int)
            for i in np.ndindex(nz,nx): q=tuple(I[i]); k[i]=ids[q] if q in ids else ids.setdefault(q,pm((.03,.03,.035),tuple(np.array(q)**2.2*e0)))
            i,j=[g.ravel() for g in np.meshgrid(np.arange(nz),np.arange(nx),indexing='ij')]; P=lambda jj,ii: np.c_[a+o+t*(jj/nx*l)[:,None],z0+ii/nz*(z1-z0)]; p,q,r,w=P(j,i),P(j+1,i),P(j+1,i+1),P(j,i+1); add(np.concatenate([np.stack([p,q,r],1),np.stack([p,r,w],1)]),0,np.tile(k.ravel(),2))
    return n
CC=(0xb0604a,0x4a748f,0x6a8a74,0xc6ab66,0xd8d5ce,0x8a5a58,0x4f7590,0x7fa0b0,0xaab2b4,0xc3c6c4)          # colours, block size and hash as in src/renderer (container blocks of the map)
def h1(x): x&=0xffffffff; x^=x>>16; x=x*0x7feb352d&0xffffffff; x^=x>>15; x=x*0x846ca68b&0xffffffff; return x^(x>>16)
def h2(x,y,s): return h1(((x&0xffffffff)*0x9E3779B1&0xffffffff)^h1(((y&0xffffffff)*0x85EBCA77&0xffffffff)^(s*0xC2B2AE3D&0xffffffff)))
f01=lambda h: (h>>8)/16777216.
def containers(X):
    """stacks on mapped container yards larger than 1.5 ha: blocks of 6 x 6 forty-foot boxes, 2 to 5 tiers; single stacks differ by one tier"""
    import shapely; D='/home/user/prd-atlas/data/derived/'; O,C,R,infr,zat,pm,obox=X['O'],X['C'],min(X['R'],9000),X['infr'],X['zat'],X['pm'],X['obox']; ld=lambda n: np.load(D+n+'.npy',mmap_mode='r'); AI,AR,AV=ld('ar_items'),ld('ar_rings'),ld('ar_verts')
    c0=np.nonzero(np.asarray(AI['cls'])==20)[0]; mx,my=(AI['x0'][c0]+AI['x1'][c0])/2-O[0],(AI['y0'][c0]+AI['y1'][c0])/2-O[1]; rad=np.hypot(AI['x1'][c0]-AI['x0'][c0],AI['y1'][c0]-AI['y0'][c0])/2; ids=c0[infr(mx,my,60.,rad)&(np.hypot(mx-C[0],my-C[1])<R+rad)&(np.asarray(AI['area'])[c0]>15000)]
    if not len(ids): return 0
    BI,BR,BV=ld('bld_items'),ld('bld_rings'),ld('bld_verts'); bx=[np.asarray(BI[k]) for k in('x0','y0','x1','y1')]; mat=[pm(lin(h)) for h in CC]; out=[]
    for i in ids:
        i=int(i); r0,nr=int(AI['ring0'][i]),int(AI['nring'][i]); G=[np.asarray(AV[s:s+c]).astype('f8') for s,c in np.asarray(AR[r0:r0+nr]).astype(int)]; r=G[0]; d=np.roll(r,-1,0)-r; l=np.hypot(*d.T); k=int(np.argmax(l)); ax,ay=d[k]/l[k]; P=shapely.Polygon(r,G[1:]).buffer(0); near=np.nonzero((bx[0]<P.bounds[2])&(bx[2]>P.bounds[0])&(bx[1]<P.bounds[3])&(bx[3]>P.bounds[1]))[0]
        if len(near): s=np.asarray(BR[BI['ring0'][near],:]).astype(int); P=P.difference(shapely.union_all([shapely.Polygon(BV[a:a+b]).buffer(4) for a,b in s if b>2]))
        shapely.prepare(P); q=r-r[0]; a,b=q[:,0]*ax+q[:,1]*ay,-q[:,0]*ay+q[:,1]*ax; y=b.min()+16; jy=0
        while y+15<b.max()-10:
            x=a.min()+14; jx=0
            while x+76<a.max()-10:
                s=h2(jx,jy,i); jx+=1; u=np.array([[x-3,y-3],[x+79,y-3],[x+79,y+18],[x-3,y+18]]); w=np.c_[r[0,0]+ax*u[:,0]-ay*u[:,1],r[0,1]+ay*u[:,0]+ax*u[:,1]]
                if f01(s)>=.10 and P.contains(shapely.Polygon(w)): out.append((*(w.mean(0)-O),ax,ay,s,2+int(f01(h1(s))*3.6)))
                x+=88
            y+=15+(3 if jy%2==0 else 11); jy+=1
    if not out: return 0
    B=np.array(out,dtype=object); bf=B[:,:4].astype(float); k=infr(bf[:,0],bf[:,1],60.,45.); z=np.asarray(zat(bf[:,0],bf[:,1])).astype(float)
    for u in(-46,-23,0,23,46):                                       # mapped yards reach over the basins between the quays: dry ground only
        for v in(-15,0,15): k&=np.asarray(zat(bf[:,0]+bf[:,2]*u-bf[:,3]*v,bf[:,1]+bf[:,3]*u+bf[:,2]*v))>1.6
    B,z=B[k],z[k]; rn=np.random.default_rng(5); c=[];h=[];m=[];cs=[]
    for (x,y,ax,ay,s,t),zg in zip(B,z):
        far=np.hypot(x-C[0],y-C[1])>5000
        for i in range(6):
            for j in range(6):
                n=max(1,t-int(rn.random()<.28)-int(rn.random()<.10)); u,v=(i-2.5)*12.55,(j-2.5)*2.52; px,py=x+ax*u-ay*v,y+ay*u+ax*v
                for g in range(n) if not far else (0,): c.append((px,py,zg+(g+.5)*2.6 if not far else zg+n*1.3)); h.append((6.1,1.22,1.28 if not far else n*1.3)); m.append(mat[int(rn.random()*10)]); cs.append((ax,ay))
    if not c: return 0
    c,h,cs=np.array(c,float),np.array(h),np.array(cs,float); obox(c,h,cs[:,0],cs[:,1],np.array(m)); return len(c)
def banks(X):
    """earth banks between mapped fish ponds (class 22; their outlines touch, the bank lies 2.4 m inside each outline, top 0.6 m above the water)"""
    D='/home/user/prd-atlas/data/derived/'; O,C,R,infr,zat,pm,add=X['O'],X['C'],min(X['R'],7000),X['infr'],lambda x,y: np.maximum(X['zat'](x,y),1.3),X['pm'],X['add']; ld=lambda n: np.load(D+n+'.npy',mmap_mode='r'); AI,AR,AV=ld('ar_items'),ld('ar_rings'),ld('ar_verts')
    c0=np.nonzero(np.asarray(AI['cls'])==22)[0]; mx,my=(AI['x0'][c0]+AI['x1'][c0])/2-O[0],(AI['y0'][c0]+AI['y1'][c0])/2-O[1]; ids=c0[infr(mx,my,60.,200.)&(np.hypot(mx-C[0],my-C[1])<R)]
    if not len(ids): return 0
    A_=[];B_=[];N_=[];S_=[];D_=[]; q=np.nonzero(np.asarray(AI['cls'])==60)[0]; dk=[np.asarray(AI[k][q]) for k in('x0','y0','x1','y1')]     # where the dike ground itself is mapped (class 60) only a narrow edge is added
    for i in ids:
        s,c=(int(q) for q in AR[int(AI['ring0'][i])]); r=np.asarray(AV[s:s+c]).astype('f8')-O; e=np.roll(r,-1,0); a2=float((r[:,0]*e[:,1]-e[:,0]*r[:,1]).sum()); d=e-r; l=np.hypot(*d.T); k=l>.5; d=d[k]/l[k][:,None]; n=np.stack([-d[:,1],d[:,0]],1)*(1 if a2>0 else -1); A_.append(r[k]-d*.6*0); B_.append(e[k]); N_.append(n); S_.append(np.full(k.sum(),h1(int(i))%3)); D_.append(np.full(k.sum(),.7 if ((dk[0]<AI['x1'][i])&(dk[2]>AI['x0'][i])&(dk[1]<AI['y1'][i])&(dk[3]>AI['y0'][i])).any() else 2.4))
    a,b,n,s=np.concatenate(A_),np.concatenate(B_),np.concatenate(N_),np.concatenate(S_); za,zb=np.asarray(zat(*a.T)),np.asarray(zat(*b.T)); Q=lambda p,z,dz: np.c_[p,z+dz]
    w=np.concatenate(D_)[:,None]; wi={int(i):float(q[0]) for i,q in zip(ids,D_) if len(q)}; m=np.array([pm(lin(h)) for h in(0x6d7a42,0x7f8450,0x93866a)])[s]
    for t,k in((quads(Q(a-n*.1,za,.6),Q(b-n*.1,zb,.6),Q(b+n*w,zb,.6),Q(a+n*w,za,.6)),m),(quads(Q(a+n*w,za,.6),Q(b+n*w,zb,.6),Q(b+n*(w+1.3),zb,-.1),Q(a+n*(w+1.3),za,-.1)),np.full(len(a),pm(lin(0x8d7f66))))): add(t,0,np.tile(k,2))
    # water surface of its own (calm pond, reflecting), trees and banana plants on the banks, a paddle-wheel aerator in larger ponds
    import shapely; rn=np.random.default_rng(3); W=[];PL=[];wet=pm(lin(0x4c5a48),m=4); AE=[]   # PL: ground under the banks, 3 cm below the lowest land, where the 10 m water mask joins neighbouring ponds
    for i in ids:
        s_,c=(int(q) for q in AR[int(AI['ring0'][i])]); g0=shapely.Polygon(np.asarray(AV[s_:s_+c]).astype('f8')-O); g=g0.buffer(-.5-wi.get(int(i),2.4)); q=g0.buffer(6).simplify(1.); q=shapely.Polygon(q.exterior) if q.geom_type=='Polygon' else q.convex_hull; gb=q.buffer(.05); PL+=[np.c_[np.asarray(t.exterior.coords)[2::-1] if not shapely.LinearRing(t.exterior.coords).is_ccw else np.asarray(t.exterior.coords)[:3],np.full(3,1.27)] for t in shapely.delaunay_triangles(q).geoms if gb.contains(t.centroid)]
        for g in getattr(g,'geoms',[g]):
            if g.is_empty: continue
            g=shapely.Polygon(g.exterior).simplify(.3); cx=g.representative_point(); z=float(np.median(zat(*np.asarray(g.exterior.coords).T[:2])))+.14; gb=g.buffer(.05); W+= [np.c_[np.asarray(t.exterior.coords)[2::-1] if not shapely.LinearRing(t.exterior.coords).is_ccw else np.asarray(t.exterior.coords)[:3],np.full(3,z)] for t in shapely.delaunay_triangles(g).geoms if gb.contains(t.centroid)]
            if g.area>1800: AE+= [(cx.x+dx,cx.y+dy,z,rn.random()*3.14) for dx,dy in rn.uniform(-9,9,(1+int(g.area>6000),2))]
    if W: add(np.array(W),0,np.full(len(W),wet)); add(np.array(PL),0,np.full(len(PL),pm(lin(0x7d7a52))))
    if AE:
        q=np.array(AE); q=q[np.hypot(q[:,0]-C[0],q[:,1]-C[1])<2200]; cs,sn=np.cos(q[:,3]),np.sin(q[:,3]); bl,wh=pm(lin(0x2f5f8f)),pm(lin(0xdfe3e2)); L=len(q); f=lambda *v: np.tile(v,(L,1)).astype(float); at=lambda u,v,h: np.c_[q[:,0]+cs*u-sn*v,q[:,1]+sn*u+cs*v,q[:,2]+h]
        if L:
            for v in(-.75,.75): X['obox'](at(0,v,.12),f(.85,.14,.12),cs,sn,bl); X['obox'](at(0,v*1.35,.30),f(.33,.05,.33),cs,sn,wh)
            X['obox'](at(0,0,.32),f(.05,1.05,.04),cs,sn,wh); X['obox'](at(0,0,.45),f(.22,.16,.14),cs,sn,bl)
    if X['inst'] is not None:
        l=np.hypot(*(b-a).T); u=np.repeat(np.arange(len(a)),np.maximum(1,(l/7).astype(int))); k=(rn.random(len(u))<.34)&(l[u]>5); u=u[k]; t=rn.random(len(u))[:,None]; p=a[u]+(b[u]-a[u])*t+n[u]*.5; k=np.hypot(p[:,0]-C[0],p[:,1]-C[1])<4500; p=p[k]; m=rn.choice([7,7,3,0],len(p)); h=np.where(m==7,rn.uniform(3,4.6,len(p)),rn.uniform(3.4,7.2,len(p))); X['inst'](np.c_[p,zat(*p.T)+.5],rn.random(len(p))*6.28,np.where(m==7,h*.85,h*1.05),h,m,rn.integers(0,2**31,len(p)))
    return len(ids)
def _near(X,cx,cy,r):
    """union of buildings, roads and mapped water around a place (scene metres), for keeping crops off them"""
    import shapely; D='/home/user/prd-atlas/data/derived/'; O=X['O']; ld=lambda n: np.load(D+n+'.npy',mmap_mode='r'); b=(cx-r+O[0],cy-r+O[1],cx+r+O[0],cy+r+O[1]); hit=lambda I: np.nonzero((np.asarray(I['x0'])<b[2])&(np.asarray(I['x1'])>b[0])&(np.asarray(I['y0'])<b[3])&(np.asarray(I['y1'])>b[1]))[0]; G=[]
    I,Rg,Vt=ld('bld_items'),ld('bld_rings'),ld('bld_verts')
    for i in hit(I): s,c=(int(q) for q in Rg[int(I['ring0'][i])]); G.append(shapely.Polygon(np.asarray(Vt[s:s+c],'f8')-O).buffer(4))
    I,Rg,Vt=ld('ar_items'),ld('ar_rings'),ld('ar_verts')
    for i in hit(I):
        if int(I['cls'][i]) in(2,9,10,11,22,23,24,25,26,45,46,57,58,60,61,62): s,c=(int(q) for q in Rg[int(I['ring0'][i])]); G.append(shapely.Polygon(np.asarray(Vt[s:s+c],'f8')-O).buffer(1.5))
    I,Vt=ld('ln_items'),ld('ln_verts')
    for i in hit(I):
        c=int(I['cls'][i])
        if c<18 or c in(30,31,32,33): v=np.asarray(Vt[I['v0'][i]:I['v0'][i]+I['nv'][i],:2],'f8')-O; G.append(shapely.LineString(v).buffer(max(float(I['width'][i]),1.5)/2+1.2))
    U=shapely.union_all([g if g.is_valid else g.buffer(0) for g in G]); shapely.prepare(U); return U
def fields(X):
    """paddy fields on cropland of the land-cover map (class 4, no mapped area): bunds, rows of rice in several stages, flooded plots. view key "fields" = radius in metres. Field pattern: rule, not surveyed"""
    import shapely,rasterio; V,C,O,infr,zat,pm,add,obox=X['view'],X['C'],X['O'],X['infr'],X['zat'],X['pm'],X['add'],X['obox']; Rf=float(V['fields']); U=_near(X,C[0],C[1],Rf+80); rn=np.random.default_rng(11); D='/home/user/prd-atlas/data/derived/'
    lc,cn=rasterio.open(D+'landcover_10.tif'),rasterio.open(D+'canopy_4.tif'); gl=lambda r,p: np.array([q[0] for q in r.sample(np.asarray(p)+O)])
    T=[];K=[];n=0; th=np.radians(V.get('fields_az',24)); a=np.array([np.cos(th),np.sin(th)]); b=np.array([-a[1],a[0]]); bank=pm(lin(0x666a42)); wet=pm(lin(0x55604a),m=4); mud=pm(lin(0x8a7558)); ST=[(.34,0x8c8a4e,.62),(.24,0x74803f,.58),(.14,0xb09858,.60),(.10,0x5a7040,.42),(.08,None,0),(.10,0xa99668,.10)]; P_=np.cumsum([s[0] for s in ST]); P_/=P_[-1]; MT={h:[pm(lin(h)),pm(tuple(.82*c for c in lin(h))),pm(tuple(min(1,1.12*c) for c in lin(h)))] for _,h,_ in ST if h}
    v=-Rf; cl=0
    while v<Rf:
        w=rn.uniform(13,24); u=-Rf+rn.uniform(0,30)
        while u<Rf:
            l=rn.uniform(34,78); c=C+a*(u+l/2)+b*(v+w/2); u0,u=u,u+l+.7
            if np.hypot(*(c-C))>Rf or not infr(c[:1],c[1:2],60.,45.).any(): continue
            q=np.array([C+a*(u0+l*s)+b*(v+w*t) for s,t in((0,0),(1,0),(1,1),(0,1))]); g=shapely.Polygon(q)
            sm=np.array([C+a*(u0+l*s)+b*(v+w*t) for s in(.08,.36,.64,.92) for t in(.12,.5,.88)])
            if (~np.isin(gl(lc,sm),(1,2,3,4,7))).sum()>4 or (gl(cn,sm)>=4).sum()>1: continue
            g=g.difference(U) if U.intersects(g) else g
            for g in getattr(g,'geoms',[g]):
                if g.is_empty or g.geom_type!='Polygon' or g.area<60: continue
                g=shapely.Polygon(g.exterior).simplify(.2)
                if rn.random()<.45: cl=int(np.searchsorted(P_,rn.random()))
                _,h,ht=ST[cl]; z0=float(np.median(zat(*sm.T))); n+=1; d=float(np.hypot(*(c-C)))
                r=np.asarray(g.exterior.coords)[:-1]; e=np.roll(r,-1,0)-r; L=np.hypot(*e.T); k=L>.3; m=r[k]+e[k]/2; obox(np.c_[m,np.full(k.sum(),z0+.14)],np.c_[L[k]/2+.2,np.full(k.sum(),.28),np.full(k.sum(),.26)],e[k][:,0]/L[k],e[k][:,1]/L[k],bank)
                gb=g.buffer(.1); base=np.array([np.c_[np.asarray(t.exterior.coords)[:3],np.full(3,z0+(.16 if h is None else .10))] for t in shapely.delaunay_triangles(g).geoms if gb.contains(t.centroid)]); s_=np.cross(base[:,1]-base[:,0],base[:,2]-base[:,0])[:,2]<0; base[s_]=base[s_][:,::-1]; T.append(base); K.append(np.full(len(base),wet if h is None else mud))
                if h is None: continue
                sp=.30 if d<130 else .5 if d<330 else 1.1; sg=2.2 if d<330 else 9.; mm=MT[h]; gi=g.buffer(-.35)
                for t in np.arange(.5,w-.4,sp):
                    s=shapely.LineString([C+a*u0+b*(v+t),C+a*(u0+l)+b*(v+t)]).intersection(gi)
                    for s in getattr(s,'geoms',[s]):
                        if s.is_empty or s.length<1: continue
                        x=np.asarray(s.coords); m=max(1,int(s.length/sg)); f=np.linspace(0,1,m+1)[:,None]; p=x[0]+(x[-1]-x[0])*f; hh=z0+.1+ht*(1+rn.uniform(-.16,.16,m+1)); o=b*sp*.62; j=rn.normal(0,.05,(m+1,1))*b; top=np.c_[p+j,hh]; lo=np.full(m+1,z0+.1+ht*.25); l_,r_=np.c_[p-o,lo],np.c_[p+o,lo]
                        T.append(quads(l_[:-1],l_[1:],top[1:],top[:-1])); T.append(quads(top[:-1],top[1:],r_[1:],r_[:-1])); K.append(np.full(4*m,mm[int(rn.integers(3))]))
        v+=w+.6
    if T: add(np.concatenate(T),0,np.concatenate(K))
    return n
def bamboo(X):
    """bamboo clumps, view key "bamboo": [[lon,lat],…]; 8 to 12 m, culms bend outwards, leaves in tufts"""
    pm,add,zat,O=X['pm'],X['add'],X['zat'],X['O']; cu=[pm(lin(h)) for h in(0x6f8a3a,0x86934a,0x5c7a34)]; lf=[pm(lin(h),m=5) for h in(0x6f8f3c,0x87a04a,0x5a7c34)]
    for i,(lo,la) in enumerate(X['view'].get('bamboo',[])):
        rn=np.random.default_rng(100+i); x,y=map(float,ll2xy(lo,la)); c=np.array([x,y])-O; z=float(zat(c[:1],c[1:2])[0]); N=int(rn.integers(38,60)); T=[];K=[]
        for k in range(N):
            an,ra=rn.uniform(0,6.28),1.7*np.sqrt(rn.random()); d=np.array([np.cos(an),np.sin(an)]); H=rn.uniform(8,12.5); be=rn.uniform(1.2,3.8); t=np.linspace(0,1,8); P=np.c_[c+d*ra+np.outer(be*t**2.4,d),z+H*(t-.13*t**4)]; rr=.045*(1-.8*t)
            for q in(np.array([-d[1],d[0],0]),np.array([d[0],d[1],0])): A,B=P-q*rr[:,None],P+q*rr[:,None]; T.append(quads(A[:-1],B[:-1],B[1:],A[1:])); K.append(np.full(14,cu[k%3]))
            m=150; f=rn.uniform(.16,1.02,m); Q=np.stack([np.interp(np.clip(f,0,1),t,P[:,j]) for j in range(3)],1)+rn.normal(0,1,(m,3))*[.55,.55,.35]*(.5+.8*f[:,None]); dr=rn.normal(0,1,(m,3)); dr[:,2]=-abs(dr[:,2])*.7; dr/=np.linalg.norm(dr,axis=1)[:,None]; w=np.cross(dr,rn.normal(0,1,(m,3))); w/=np.linalg.norm(w,axis=1)[:,None]; L=rn.uniform(.4,.85,(m,1)); T.append(np.stack([Q-w*.10,Q+w*.10,Q+dr*L],1)); K.append(np.array(lf)[rn.integers(0,3,m)])
        add(np.concatenate(T),0,np.concatenate(K))
    return len(X['view'].get('bamboo',[]))
