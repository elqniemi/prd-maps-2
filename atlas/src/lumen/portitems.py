"""portitems.py: container stacks, berthed ships, cargo areas and moored craft of data/derived/port_items.npy (docs/ground.md) in a scene.
Places are mapped, what stands there is a rule (q 2): straight solids in real metres."""
import numpy as np
D='/home/user/prd-atlas/data/derived/'
PAL=np.array([[138,34,34],[30,62,106],[182,84,32],[126,128,130],[36,98,80],[196,196,192],[92,42,38],[60,88,128],[170,140,54],[70,72,76]],'f8')
lin=lambda c: np.where(c/255.<=.04045,c/255./12.92,((c/255.+.055)/1.055)**2.4)
def draw(c,far=9000.):
    """c: O C infr zat pm obox add sea LG (list of lights) ldtype near (metres with single boxes per tier)"""
    P=np.load(D+'port_items.npy',mmap_mode='r'); O,C=c['O'],c['C']; x,y=P['x']-O[0],P['y']-O[1]; k=np.nonzero(np.hypot(x-C[0],y-C[1])<far)[0]; k=k[c['infr'](x[k],y[k],60.)]
    if not len(k): return {}
    P=np.array(P[k]); x,y=x[k].astype('f8'),y[k].astype('f8'); d=np.hypot(x-C[0],y-C[1]); pix=c['pix']; big=(np.maximum(P['len'],P['z1']-P['z0'])>.5*d*pix); P,x,y,d=P[big],x[big],y[big],d[big]; rn=np.random.default_rng(12)
    g=np.where(P['ref']==1,c['sea'],0.); w=P['ref']==0; g[w]=c['zat'](x[w],y[w]) if w.any() else 0; z0,z1=g+P['z0'],g+P['z1']; K=P['kind']; cl=lin(P['rgb'].astype('f8')); n={}
    many=lambda q,m=0: c['pm'].many(q,np.zeros_like(q),np.full(len(q),m),np.zeros(len(q)))
    bm=booms(c,P,x,y,z0,z1,d,cl,many,n)|heaps(c,P,x,y,z0,z1,d,cl,many,n); houses(c,P,x,y,z0,z1,d,K,rn,n)
    q=np.nonzero(np.isin(K,(3,4,5,6))&~bm)[0]
    if len(q): c['obox'](np.c_[x[q],y[q],(z0+z1)[q]/2],np.c_[P['len'][q]/2,P['wid'][q]/2,(z1-z0)[q]/2],P['dx'][q],P['dy'][q],many(cl[q])); n['solids']=len(q)
    q=np.nonzero(K==1)[0]
    if len(q): # one box per container, colour by chance out of a sober set, joints of 6 cm
        t=np.maximum(P['tiers'][q],1); r=np.repeat(q,t); i=np.arange(len(r))-np.repeat(np.cumsum(t)-t,t); h=((z1-z0)[q]/t)[np.repeat(np.arange(len(q)),t)]; s=(P['seed'][r].astype(np.uint64)*np.uint64(2654435761)+(i*7919+13).astype(np.uint64)*np.uint64(40503))%np.uint64(1<<32); s=(s>>np.uint64(9)).astype(np.int64)
        e=lin(PAL[s%len(PAL)])*(.75+.4*((s//97)%64)/64)[:,None]; e=np.where(((s//7)%5==0)[:,None],cl[r],e); c['obox'](np.c_[x[r],y[r],z0[r]+(i+.5)*h],np.c_[P['len'][r]/2-.04,P['wid'][r]/2-.05,h/2-.03],P['dx'][r],P['dy'][r],many(e)); n['containers']=len(r)
    q=np.nonzero(K==2)[0]
    if len(q): # hull with a pointed bow, a little narrower at the water
        l,wd=P['len'][q]/2,P['wid'][q]/2; b=np.where(l>30,.78,.45)*l; f=np.c_[P['dx'][q],P['dy'][q]]; sd=np.c_[-f[:,1],f[:,0]]; at=lambda a,s,z: np.c_[np.c_[x[q],y[q]]+f*a[:,None]+sd*s[:,None],z]
        lo=[at(-l*.97,-wd*.86,z0[q]-.3),at(b*.92,-wd*.86,z0[q]-.3),at(l*.93,0*l,z0[q]-.3),at(b*.92,wd*.86,z0[q]-.3),at(-l*.97,wd*.86,z0[q]-.3)]; up=[at(-l,-wd,z1[q]),at(b,-wd,z1[q]),at(l,0*l,z1[q]),at(b,wd,z1[q]),at(-l,wd,z1[q])]; mt=many(cl[q])
        for i in range(5): j=(i+1)%5; c['add'](np.concatenate([np.stack([lo[i],lo[j],up[j]],1),np.stack([lo[i],up[j],up[i]],1)]),0,np.r_[mt,mt])
        dk=many(cl[q]*.35+np.array([.09,.085,.075])*.65)
        for i in(1,2,3): c['add'](np.stack([up[0],up[i],up[i+1]],1),0,dk)
        n['hulls']=len(q)
    # night: deck lamps of the file, cabins with someone aboard, flood lamps on berthed ships
    L=[]
    q=np.nonzero(K==7)[0]
    if len(q): L.append(np.c_[x[q],y[q],z0[q],lin(P['rgb'][q].astype('f8'))*14.])
    q=np.nonzero(K==4)[0]
    if len(q):
        u=rn.random(len(q)); sh=P['z1'][q]-P['z0'][q]>7; o=q[(u<.34)&~sh]; m=np.array([[1.,.86,.62],[1.,.97,.9],[1.,.78,.45]])[rn.integers(0,3,len(o))]; L.append(np.c_[x[o]+P['dx'][o]*(P['len'][o]/2+.4),y[o]+P['dy'][o]*(P['len'][o]/2+.4),z1[o]-.4,m*rn.lognormal(2.,.7,len(o)).clip(1,30)[:,None]])
        o=np.repeat(q[sh],8); s=np.tile([-1,-1,-1,-1,1,1,1,1],int(sh.sum())); a=rn.uniform(-.5,.5,len(o)); L.append(np.c_[x[o]+P['dx'][o]*s*(P['len'][o]/2+.6)-P['dy'][o]*a*P['wid'][o],y[o]+P['dy'][o]*s*(P['len'][o]/2+.6)+P['dx'][o]*a*P['wid'][o],z0[o]+(z1-z0)[o]*rn.uniform(.15,.95,len(o)),np.tile([[1.,.95,.84]],(len(o),1))*14.])
    if L:
        L=np.concatenate(L); r=np.zeros(len(L),c['ldtype']); r['p']=L[:,:3]; r['e']=L[:,3:]; r['k']=2; r['r']=.10; r['n'][:,2]=-1; c['LG'].append(r); n['lamps']=len(L)
    return n
def bars(A,B,r):
    """square bars from A to B with half width r -> triangles (n*8,3,3)"""
    A,B=np.atleast_2d(np.asarray(A,float)),np.atleast_2d(np.asarray(B,float)); A,B=np.broadcast_arrays(A,B); r=np.broadcast_to(np.asarray(r,float).reshape(-1,1),(len(A),1)); a=B-A; a=a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-9); h=np.where(np.abs(a[:,2:])>.95,np.array([[1.,0,0]]),np.array([[0,0,1.]])); s=np.cross(a,h); s/=np.linalg.norm(s,axis=1,keepdims=True); u=np.cross(s,a); o=[(s+u)*r,(u-s)*r,(-s-u)*r,(s-u)*r]; T=[]
    for i in range(4): j=(i+1)%4; T+=[np.stack([A+o[i],A+o[j],B+o[j]],1),np.stack([A+o[i],B+o[j],B+o[i]],1)]
    return np.stack(T,1).reshape(-1,3,3)
def booms(c,P,x,y,z0,z1,d,cl,many,n,far=6500.):
    """the file stores a sloping derrick arm as stepped boxes; here the steps of one arm become one straight lattice arm with hoist rope and luffing ropes to the portal behind it. Returns the rows that are replaced"""
    from scipy.spatial import cKDTree
    use=np.zeros(len(P),bool); th=z1-z0; dz=2*(th-P['wid']); k=np.nonzero((P['kind']==5)&(P['wid']<1.)&(P['wid']>.15)&(P['len']<3.6)&(P['len']>.6)&(dz>.03)&(dz<3.)&(d<far))[0]
    if len(k)<3: return use
    q=np.c_[x[k],y[k],(z0+z1)[k]/2]; t=cKDTree(q); st=(P['len'][k]-.1)[:,None]*np.c_[P['dx'][k],P['dy'][k]]; nx=np.full(len(k),-1)
    for sg in(1,-1):
        e,j=t.query(q+np.c_[st,sg*dz[k]],distance_upper_bound=.12); ok=np.isfinite(e)&(nx<0); ok[ok]&=(P['dx'][k[j[ok]]]*P['dx'][k[ok]]+P['dy'][k[j[ok]]]*P['dy'][k[ok]]>.999)&(np.abs(P['wid'][k[j[ok]]]-P['wid'][k[ok]])<.02); nx[ok]=j[ok]
    pr=np.full(len(k),-1); g=nx>=0; pr[nx[g]]=np.nonzero(g)[0]; T=[];M=[]; mats=many(cl[k]); rope=many(np.array([[.03,.03,.032]])); po=np.nonzero((P['kind']==5)&(np.abs(P['wid']-.7)<.02)&(np.abs(th-.7)<.05)&(P['len']>2.)&(d<far))[0]; pt=cKDTree(np.c_[x[po],y[po]]) if len(po) else None; na=0
    for i in np.nonzero((pr<0)&g)[0]:
        r=[i]
        while nx[r[-1]]>=0 and len(r)<60: r.append(nx[r[-1]])
        if len(r)<3: continue
        use[k[r]]=True; a,b=q[r[0]],q[r[-1]]; v=(b-a)/(len(r)-1); a=a-v/2; b=b+v/2; L=np.linalg.norm(b-a); w=float(P['wid'][k[i]]); na+=1; m=mats[i]; ax=(b-a)/L; s=np.array([-ax[1],ax[0],0.]); s/=max(np.hypot(*s[:2]),1e-9); u=np.cross(ax,s)
        if d[k[i]]>2200 or w<.5: t_=bars(a,b,w*.36); T.append(t_); M.append(np.full(len(t_),m)); continue
        N=max(6,int(L/1.3)); f=np.linspace(0,1,N+1); hw=w*.62*np.interp(f,[0,.18,.7,1.],[.55,1.,1.,.35]); ct=a+(b-a)*f[:,None]; Q=[ct+(s*p1+u*p2)*hw[:,None] for p1,p2 in((1,1),(-1,1),(-1,-1),(1,-1))]; A=[];B=[];R=[]
        for j in range(4):
            o=Q[(j+1)%4]; e=np.arange(N)%2==0; A+=[Q[j][:-1],np.where(e[:,None],Q[j][:-1],o[:-1]),Q[j]]; B+=[Q[j][1:],np.where(e[:,None],o[1:],Q[j][1:]),o]; R+=[np.full(N,.075),np.full(N,.042),np.full(N+1,.042)]
        t_=bars(np.concatenate(A),np.concatenate(B),np.concatenate(R)); T.append(t_); M.append(np.full(len(t_),m)); tip=b if b[2]>a[2] else a; ft=a if b[2]>a[2] else b; hk=np.array([tip[0],tip[1],max(ft[2]+1.2,tip[2]*.45+ft[2]*.55)]); X=[(tip,hk,.035),(hk,hk-[0,0,.9],.28)]
        if pt is not None:
            e,j=pt.query(ft[:2]); j=po[j] if np.isfinite(e) else -1
            if e<4.: h_=np.array([x[j],y[j],z1[j]]); X+=[(h_+s*q_,tip+s*q_*.4,.03) for q_ in(-.5,.5)]
        t_=bars([q_[0] for q_ in X],[q_[1] for q_ in X],[q_[2] for q_ in X]); T.append(t_); M.append(np.full(len(t_),rope[0]))
    if T: c['add'](np.concatenate(T),0,np.concatenate(M)); n['arms']=na
    return use
def houses(c,P,x,y,z0,z1,d,K,rn,n,far=5400.):
    """windows and a roof edge on the deckhouses of the small craft by rule; some windows are lit"""
    H=z1-z0; q=np.nonzero((K==4)&(H<3.6)&(H>1.5)&(d<far)&(P['len']>1.8)&(P['wid']>1.5))[0]
    if not len(q): return
    C_=[];S_=[];D_=[];E_=[]; lit=rn.random(len(q))<.38; f=np.c_[P['dx'],P['dy']]
    for i,l_ in zip(q,lit):
        a=f[i]; b=np.array([-a[1],a[0]]); zc=z0[i]+H[i]*.60; hh=H[i]*.15; col=np.array([[1.,.80,.50],[1.,.93,.80]][int(rn.integers(2))])*rn.uniform(.25,.7)
        for v,w,L,W in((a,b,P['len'][i],P['wid'][i]),(b,a,P['wid'][i],P['len'][i])):
            m=max(1,int((L-.6)/1.35)); o=(np.arange(m)-(m-1)/2)*(L-.5)/m
            for sg in(-1,1):
                for u in o: p=np.array([x[i],y[i]])+v*u+w*sg*(W/2+.012); C_.append((*p,zc)); S_.append((min(.42,L/m*.32),.022,hh)); D_.append(v); E_.append(col if l_ and rn.random()<.75 else (0,0,0))
    C_,S_,D_,E_=(np.array(v,float) for v in(C_,S_,D_,E_)); z=np.zeros(len(C_)); c['obox'](C_,S_,D_[:,0],D_[:,1],c['pm'].many(np.full((len(C_),3),.022),E_,z,z))
    e=np.c_[x[q],y[q],z1[q]+.05]; z=np.zeros(len(q)); c['obox'](e,np.c_[P['len'][q]/2+.14,P['wid'][q]/2+.14,np.full(len(q),.05)],P['dx'][q],P['dy'][q],c['pm'].many(np.full((len(q),3),.42),np.zeros((len(q),3)),z,z)); n['house windows']=len(C_)
def heaps(c,P,x,y,z0,z1,d,cl,many,n,far=6500.):
    """bulk cargo (sand, gravel) is stored as boxes stepped to a pyramid; here every such stack becomes a row of poured cones with the same footprint and height. Returns the rows that are replaced"""
    use=np.zeros(len(P),bool); k=np.nonzero((P['kind']==5)&(d<far))[0]
    if len(k)<4: return use
    a,b=k[:-1],k[1:]; nx=(b-a==1)&(np.hypot(x[a]-x[b],y[a]-y[b])<.01)&(np.abs(z1[a]-z0[b])<.01)&(P['len'][b]<P['len'][a])&(P['wid'][b]<P['wid'][a])&(P['rgb'][a]==P['rgb'][b]).all(1); T=[];M=[]; i=0; m=0
    while i<len(nx):
        j=i
        while j<len(nx) and nx[j]: j+=1
        r=k[i:j+1]; i=j+1
        if len(r)<3 or P['wid'][r[0]]<3 or P['wid'][r[-1]]>.5*P['wid'][r[0]]: continue
        use[r]=True; m+=1; o=r[0]; L,W,H=float(P['len'][o]),float(P['wid'][o]),float(z1[r[-1]]-z0[o]); q=np.random.default_rng(int(abs(P['x'][o])*10)%99991); nc=max(1,int(round(L/(W*.75)))); g=1. if d[o]<2500 else 2.
        u=np.linspace(-L/2,L/2,max(8,int(L/.55/g))+1); v=np.linspace(-W/2,W/2,max(6,int(W/.55/g))+1); U,V=np.meshgrid(u,v,indexing='ij'); ce=(np.arange(nc)-(nc-1)/2)*(L-W*.9)/max(nc-1,1); h=np.zeros_like(U)
        for e in ce: # a cone of constant slope with a rounded tip; its foot wavers a little
            e=e+q.uniform(-.25,.25); w=q.uniform(-.06,.06)*W; t=np.arctan2(V-w,U-e); rr=np.hypot(U-e,V-w)*(1+.05*np.sin(3*t+q.uniform(0,6))+.03*np.sin(7*t+q.uniform(0,6))); f=1.02-np.sqrt((rr/(W*.53))**2+.012); h=np.maximum(h,H*q.uniform(.92,1.06)*f)
        h=h.clip(0)+.05*q.random(h.shape)*(h>.05); h[[0,-1]]=0; h[:,[0,-1]]=0; F=np.array([P['dx'][o],P['dy'][o]],float); S=np.array([-F[1],F[0]]); p=np.concatenate([np.array([x[o],y[o]])+U[...,None]*F+V[...,None]*S,(z0[o]+.02+h)[...,None]],2); A,B,C_,D_=p[:-1,:-1],p[1:,:-1],p[1:,1:],p[:-1,1:]; t=np.concatenate([np.stack([A,B,C_],2).reshape(-1,3,3),np.stack([A,C_,D_],2).reshape(-1,3,3)]); T.append(t); M.append(np.full(len(t),many(cl[o:o+1]*.92)[0]))
    if T: c['add'](np.concatenate(T),0,np.concatenate(M)); n['heaps']=m
    return use
