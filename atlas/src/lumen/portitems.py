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
    q=np.nonzero(np.isin(K,(3,4,5,6)))[0]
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
