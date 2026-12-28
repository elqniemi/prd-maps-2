"""street furniture, people, kerbs and roof clutter in the near and middle range.
Positions of signals, stops, shelters, exits, trees in rows and pylons are mapped; people, kerbs, railings and roof parts follow rules (q 3)"""
from scipy.spatial import cKDTree
import numpy as np,shapely; from proj import ll2xy
def apart(p,d,far,gap):
    """keep people closer than `far` to the camera at least `gap` metres from each other; the nearer one of a pair stays"""
    k=np.ones(len(p),bool); q=np.nonzero(d<far)[0]
    if len(q)<2: return k
    q=q[np.argsort(d[q],kind='stable')]; T=cKDTree(p[q]); P={}
    for a,b in T.query_pairs(gap): P.setdefault(max(a,b),[]).append(min(a,b))
    ok=np.ones(len(q),bool)
    for b in sorted(P): ok[b]=not any(ok[a] for a in P[b])
    k[q[~ok]]=False; return k
def figures(p,near,still,rn,ix):
    """a figure for everyone near the camera: none twice among the five nearest neighbours, children one in fourteen, walking and beside an adult"""
    import people
    f=np.zeros(len(p),int); q=np.nonzero(near)[0]
    if not len(q): return f
    W=[k for k in people.WALK if k not in people.RARE]; n=min(6,len(q)); D_,N=cKDTree(p[q]).query(p[q],k=n); D_=D_.reshape(len(q),-1); N=N.reshape(len(q),-1); g=np.full(len(q),-1); B=[set() for _ in q]
    for a in range(len(q)):
        for b in N[a]:
            if b!=a: B[a].add(int(b)); B[int(b)].add(a)
    for a in range(len(q)):
        used={g[b] for b in B[a]}; kid=not still[q[a]] and D_.shape[1]>1 and D_[a,1]<2.5 and rn.random()<.12 and not used&set(people.RARE); s_=people.RARE if kid else people.STAND if still[q[a]] else W
        o=[k for k in s_ if k not in used] or [k for k in W+people.STAND if k not in people.RARE and k not in used] or s_; g[a]=o[int(rn.integers(len(o)))]
    f[q]=[ix('walker%d'%k) for k in g]; return f
def kerbstone(c,a,w):
    """kerbs as sloping bars: both ends stand on the terrain, so that neighbouring pieces meet without steps"""
    if not len(a): return
    m=c['pm'](c['hx'](0xb4aea4)); t=a[:,2:4]; e=(a[:,4]+.005)[:,None]; nn=np.stack([-t[:,1],t[:,0]],1); E=[]
    for s in(-1,1): p=a[:,:2]+t*e*s; z=c['zat'](p[:,0],p[:,1]); E+= [np.c_[p+nn*w,z-.15],np.c_[p+nn*w,z+.15],np.c_[p-nn*w,z+.15],np.c_[p-nn*w,z-.15]]
    for i,j in((0,1),(1,2),(2,3)): A,B,C_,D=E[i],E[j],E[j+4],E[i+4]; c['add'](np.concatenate([np.stack([A,B,C_],1),np.stack([A,C_,D],1)]),0,m)
    for o in(0,4): c['add'](np.concatenate([np.stack([E[o],E[o+1],E[o+2]],1),np.stack([E[o],E[o+2],E[o+3]],1)]),0,m)
def street(c):
    C,O,V,infr,zat,pm,obox,inst,names,rn,hx=[c[k] for k in('C','O','V','infr','zat','pm','obox','inst','names','rn','hx')]; ix=names.index; P,A=c['PTI'],c['PTA']; n={}
    x,y=P['x']-O[0],P['y']-O[1]; d=np.hypot(x-C[0],y-C[1]); fr=infr(x,y,30.); cl=P['cls']; dr=np.where(np.isfinite(A['dir']),np.radians(A['dir']),0.)
    def put(k,mesh,s=1.,sz=1.,off=0.,rot=0.):
        if len(k): inst(np.c_[x[k],y[k],zat(x[k],y[k])+off],dr[k]+rot,s,sz,ix(mesh),k%100003)
        n[mesh]=n.get(mesh,0)+len(k)
    lft=1 if c['left'] else -1; near=fr&(d>5)
    k=np.nonzero(near&(cl==24)&(d<900))[0]; e=dr[k]; w=5.; X,Y=x[k]-np.sin(e)*w*lft,y[k]+np.cos(e)*w*lft
    if len(k): inst(np.c_[X,Y,zat(X,Y)],e+np.pi,1,1,ix('signal'),k%977); n['signal']=len(k)
    # stops stand beside the carriageway, shelters open to it
    RT=shapely.STRtree(c['RN']) if c['RN'] else None
    inwood=shapely.contains_xy(shapely.Polygon([np.array(ll2xy(*q_),float)-O[:2] for q_ in V['woodpoly']]),x,y) if 'woodpoly' in V else np.zeros(len(x),bool)   # no lit shelter in a wood that is dark at night
    if RT is not None:
        SP=[]
        for ms,q in(('shelter',near&(((cl==28)&(A['sub']==1))|(cl==36))&(d<900)&~inwood),('stop',near&(cl==28)&(A['sub']!=1)&(d<700))):
            for i in np.nonzero(q)[0][np.argsort(d[q],kind='stable')]:
                if ms=='stop' and any((x[i]-a_)**2+(y[i]-b_)**2<400 for a_,b_ in SP): continue   # one pole for the lines that stop side by side
                p=shapely.Point(x[i],y[i]); g=c['RN'][RT.nearest(p)]; s=g.project(p); a=np.array(g.interpolate(s).coords[0]); b=np.array(g.interpolate(min(s+3,g.length)).coords[0])-np.array(g.interpolate(max(s-3,0)).coords[0]); l=np.hypot(*b); v=np.array([x[i],y[i]])-a; m=np.hypot(*v)
                if l<.1 or m>30: continue
                b/=l; o=np.array([-b[1],b[0]]); sg=1 if v@o>0 else -1; w=float(c['liw'][c['RP'][RT.nearest(p)]])/2; t=max(m,w+1.6)*sg; q_=a+o*t
                def bad(z_): # on a carriageway (2), or on the central reserve: a parallel carriageway close behind that side (1)
                    e=0
                    for j_ in RT.query(shapely.Point(z_).buffer(16.)):
                        h_=c['RN'][j_]; d_=h_.distance(shapely.Point(z_)); w_=float(c['liw'][c['RP'][j_]])/2
                        if d_<w_+.3: return 2
                        if h_ is g or d_>w_+7: continue
                        s_=h_.project(shapely.Point(z_)); f_=np.array(h_.interpolate(s_).coords[0]); e_=np.array(h_.interpolate(min(s_+3,h_.length)).coords[0])-np.array(h_.interpolate(max(s_-3,0)).coords[0]); le_=np.hypot(*e_)
                        if le_>.1 and abs(e_@b)/le_>.94 and (f_-z_)@(z_-a)>0: e=1
                    return e
                if bad(q_): # the nearest free place on either kerb, first at the lateral distance of the mapped point, then further out
                    k_=[a+o*u for v_ in np.arange(w+1.6,w+17,1.) for u in(v_*sg,-v_*sg)]; k_=[z_ for z_ in k_ if not bad(z_)]
                    if not k_: n['stops without a free kerb']=n.get('stops without a free kerb',0)+1; continue
                    q_=k_[0]; sg=1 if (q_-a)@o>0 else -1; n['moved to the kerb']=n.get('moved to the kerb',0)+1
                r=np.arctan2(b[1],b[0])+(0 if sg>0 else np.pi)
                if c['bldmask'](q_[:1],q_[1:])[0]: continue
                inst(np.array([[*q_,zat(q_[0],q_[1])[0]]]),r,1,1,ix(ms),i%991); n[ms]=n.get(ms,0)+1; SP.append((x[i],y[i])) if ms=='stop' else None
    for x_,y_,a,*_ in c['ENT']: inst(np.array([[x_,y_,zat(x_,y_)[0]]]),np.radians(a),1,1,ix('entrance'),1); n['exits']=n.get('exits',0)+1
    k=np.nonzero(near&((cl==22)|(cl==3))&(d<1800))[0]
    if len(k):
        h=np.where(P['h'][k]>1.5,P['h'][k]*rn.uniform(.96,1.04,len(k)),7.5*rn.uniform(.85,1.2,len(k))); su=A['sub'][k]; mp=(cl[k]==3)&(A['len'][k]>.5); w=np.where(mp,np.clip(np.nan_to_num(A['len'][k])/.66,h*.45,h*2.4),h*1.05); zt=zat(x[k],y[k])
        Q=np.c_[x[k],y[k]]-C; al,ac=Q@c['hv'],np.abs(Q@c['rv']); ok=~((al>0)&(al<V.get('clear',70.))&(ac<al*c['T']*1.15+w*.33)&(zt+h>c['cz']-al*.25))&(np.hypot(*Q.T)>w*.33+3)&~c['intr'](x[k],y[k])
        m=np.where(mp&(su==2),7,np.where(mp&(su==4),6,np.where(mp&(su==5),5,np.where(d[k]<V.get('neartrees',170.),16+k%3,k%5)))); inst(np.c_[x[k],y[k],zt-.1][ok],rn.random(ok.sum())*6.28,w[ok],h[ok]*1.06,m[ok],(k%100003)[ok]); n['mapped trees']=int(ok.sum())
    k=np.nonzero(infr(x,y,30.)&(cl==1)&(d<9000)&(d>60))[0]
    if len(k): h=np.where(P['h'][k]>12,P['h'][k],38.); inst(np.c_[x[k],y[k],zat(x[k],y[k])-.5],dr[k],h,h,ix('pylon'),0); n['pylons']=len(k)
    # kerbs and railings: pieces of 2 m along carriageways, dropped where another road joins
    kb=[];rl=[];pe=[]; cx=np.c_[x,y][near&(cl==21)&(d<700)]; CT=shapely.STRtree(shapely.points(cx)) if len(cx) else None; KR=V.get('kerb',260.); ped=V.get('people',520.); HK=c['HKS']; LH=c['LH']
    for g,i in zip(c['RN'],c['RP']):
        k=int(c['lic'][i]); w=float(c['liw'][i])/2; L=g.length
        if L<3 or g.distance(shapely.Point(*C))>ped: continue
        s=np.arange(1.,L,2.); p=np.array([q.coords[0] for q in shapely.line_interpolate_point(g,s)]); q=np.array([q.coords[0] for q in shapely.line_interpolate_point(g,np.minimum(s+.4,L))])-np.array([q.coords[0] for q in shapely.line_interpolate_point(g,np.maximum(s-.4,0))]); q/=np.maximum(np.hypot(*q.T),1e-3)[:,None]; o=np.stack([-q[:,1],q[:,0]],1); v=float(c['vat'](p[:1,0],p[:1,1])[0]); D=np.hypot(*(p-C).T)
        if k in(8,10,7,6,5,4,3,17):
            den=np.clip(v/70,V.get('parkcrowd',.05) if k in(8,10) else .05,1.4)*{8:.16,10:.05,7:.03,6:.05,5:.07,4:.08,3:.09,17:.03}[k]*(1.5 if c['left'] else 1.)*L*V.get('crowd',1.); m=rn.poisson(den)
            if m:
                j=rn.integers(0,len(s),m); t=(rn.random(m)*2-1)*max(w-.4,.5) if k in(8,10) else np.where(rn.random(m)<.5,-1,1)*(w+.9+rn.random(m)*2.4); Q=p[j]+o[j]*t[:,None]+q[j]*(rn.random((m,1))*2-1); pe.append(np.c_[Q,np.arctan2(q[j,1],q[j,0])+np.where(rn.random(m)<.5,0,np.pi)+rn.normal(size=m)*.25])
        if k in(8,10) or (HK and LH[i]>128): continue
        for sg in(-1,1):
            e=p+o*sg*(w+.10); f=p+o*sg*(w+.75); ok=(D<KR)&(c['gcls'](f[:,0],f[:,1])!=2)&infr(e[:,0],e[:,1],10.)
            if ok.any(): kb.append(np.c_[e[ok],q[ok]])
            if c['left'] and k in(3,4,5,14,15,16) and ok.any():
                u=((s//24).astype(int)*7919+i*31+(sg>0))%10<5; ok2=ok&u
                if CT is not None and ok2.any(): ok2&=np.array([len(CT.query(shapely.Point(a).buffer(6.5),predicate='intersects'))==0 for a in p])
                e=p+o*sg*(w+.42)
                if ok2.any(): rl.append(np.c_[e[ok2],q[ok2]])
    if HK: # surveyed kerb lines, railings, barriers, planters and walls
        a=HK.kerbs(c['O'],C,KR)
        if len(a):
            nn=np.stack([-a[:,3],a[:,2]],1); s1=c['gcls'](*(a[:,:2]+nn*.45).T)==2; s2=c['gcls'](*(a[:,:2]-nn*.45).T)==2; m=(s1!=s2)&infr(a[:,0],a[:,1],10.); a=a[m]; kerbstone(c,a,.075); n['surveyed kerbs']=len(a)
        mt=pm(hx(0x8f9a96),m=2); cn=pm(hx(0xa9a59b)); wl=pm(hx(0xb7b0a2)); fe=pm(hx(0x5d6a62),m=2)
        def run(cls,far,st):
            a=HK.lines(c['O'],C,cls,far,st); return a[infr(a[:,0],a[:,1],10.)] if len(a) else a
        def bar(a,h,t,u,mat): obox(np.c_[a[:,:2],zat(a[:,0],a[:,1])+h],np.c_[a[:,4]+.01,np.full(len(a),t),np.full(len(a),u)],a[:,2],a[:,3],mat)
        for cls,far,nm in((123,KR*1.6,'railing'),(128,KR*2,'promenade railing'),(130,KR*1.6,'fence'),(131,KR*1.6,'gate')):
            a=run(cls,far,2.); hh=1.08 if cls in(123,128) else 1.9; g=mt if cls in(123,128) else fe
            if not len(a): continue
            for h in(hh*.12,hh): bar(a,h,.022,.025,g)
            z=zat(a[:,0],a[:,1])
            for t in np.linspace(-1,1,9)[:-1]: r_=.028 if t==-1 else .009; obox(np.c_[a[:,0]+a[:,2]*a[:,4]*t,a[:,1]+a[:,3]*a[:,4]*t,z+hh/2],np.c_[np.full(len(a),r_),np.full(len(a),r_),np.full(len(a),hh/2)],a[:,2],a[:,3],g)
            n[nm]=len(a)
        for cls,h,t,mat,nm in((124,.60,.04,mt,'barrier'),(125,.32,.09,cn,'planter wall'),(129,1.05,.10,wl,'wall'),(127,.1,.3,cn,'sea wall')):
            a=run(cls,KR*2,3.)
            if len(a): bar(a,h,t,.15 if cls==124 else h,mat); n[nm]=len(a)
    if kb: a=np.concatenate(kb); z=zat(a[:,0],a[:,1]); m=len(a); kerbstone(c,np.c_[a[:,:4],np.full(m,1.)],.09); n['kerbs']=m
    if rl:
        a=np.concatenate(rl); z=zat(a[:,0],a[:,1]); m=len(a); g=pm(hx(0x8f9a96),m=2)
        for h in(.55,1.08): obox(np.c_[a[:,:2],z+h],np.c_[np.full(m,1.),np.full(m,.025),np.full(m,.025)],a[:,2],a[:,3],g)
        for t in(-1.,-.5,0.,.5): r_=.03 if t==-1. else .012; obox(np.c_[a[:,0]+a[:,2]*t,a[:,1]+a[:,3]*t,z+.55],np.c_[np.full(m,r_),np.full(m,r_),np.full(m,.55)],a[:,2],a[:,3],g)
        n['railings']=m
    XG=c.get('XING') or []
    if XG and V.get('crowd',1.)>0: # people on the crossings, most of them walking across
        for g in shapely.get_parts(XG[0]):
            q_=g.centroid
            if g.area<8 or np.hypot(q_.x-C[0],q_.y-C[1])>ped: continue
            r_=np.array(g.minimum_rotated_rectangle.exterior.coords); e_=np.diff(r_,axis=0)[:2]; l_=np.hypot(*e_.T); j_=int(l_.argmax()) if l_.max()>1.3*l_.min() else 0
            if RT is not None: # across the road
                w_=c['RN'][RT.nearest(q_)]; s_=w_.project(q_); t_=np.array(w_.interpolate(min(s_+2,w_.length)).coords[0])-np.array(w_.interpolate(max(s_-2,0)).coords[0]); an=np.arctan2(t_[1],t_[0])+np.pi/2
            else: an=np.arctan2(e_[j_][1],e_[j_][0])
            m=rn.poisson(g.area*.03*min(V.get('crowd',1.),4.)**.7); x0,y0,x1,y1=g.bounds; Q=np.c_[rn.uniform(x0,x1,m*3),rn.uniform(y0,y1,m*3)]; Q=Q[shapely.contains_xy(g,Q[:,0],Q[:,1])][:m]; pe.append(np.c_[Q,an+np.where(rn.random(len(Q))<.5,0,np.pi)+rn.normal(size=len(Q))*.15])
    if pe:
        a=np.concatenate(pe); d_=np.hypot(a[:,0]-C[0],a[:,1]-C[1]); m=infr(a[:,0],a[:,1],5.)&(d_<ped)&(d_>V.get('peoplefrom',12.))&~c['bldmask'](a[:,0],a[:,1]); g=c['gcls'](a[:,0],a[:,1]); onx=shapely.contains_xy(XG[0],a[:,0],a[:,1]) if XG else np.zeros(len(a),bool); nrx=shapely.contains_xy(XG[1],a[:,0],a[:,1]) if XG else onx
        mid=np.zeros(len(a),bool) # strip between two carriageways: nobody walks there
        if RT is not None:
            RNA=np.array(c['RN'],object); Wd=np.array([float(c['liw'][i])/2 for i in c['RP']]); Kd=np.array([int(c['lic'][i]) for i in c['RP']]); P_=shapely.points(a[:,:2]); i_,j_=RT.query(P_,predicate='dwithin',distance=16.); ok=~np.isin(Kd[j_],(8,10,7,6)); i_,j_=i_[ok],j_[ok]
            q_=shapely.line_interpolate_point(RNA[j_],shapely.line_locate_point(RNA[j_],P_[i_])); vx,vy=shapely.get_x(q_)-a[i_,0],shapely.get_y(q_)-a[i_,1]; l_=np.maximum(np.hypot(vx,vy),1e-3); ok=l_<Wd[j_]+4.5; i_,vx,vy=i_[ok],(vx/l_)[ok],(vy/l_)[ok]; sx,sy,nn_=np.zeros(len(a)),np.zeros(len(a)),np.zeros(len(a)); np.add.at(sx,i_,vx); np.add.at(sy,i_,vy); np.add.at(nn_,i_,1); mn=np.ones(len(a))
            o_=np.argsort(i_,kind='stable'); i_,vx,vy=i_[o_],vx[o_],vy[o_]; st_=np.r_[0,np.nonzero(np.diff(i_))[0]+1,len(i_)]
            for u_,w_ in zip(st_[:-1],st_[1:]):
                if w_-u_>1: V_=np.c_[vx[u_:w_],vy[u_:w_]]; mn[i_[u_]]=(V_@V_.T).min()
            mid=mn<-.6
        m&=(g!=1)&(((g!=2)&~mid)|onx|(mid&nrx&(rn.random(len(a))<.35))); m&=(c['TRK'].query(a[:,:2])[0]>2.6) if c.get('TRK') is not None else True; a,d_=a[m],d_[m]; FG=float(V.get('figures',95)); m=apart(a[:,:2],d_,FG,.9); a,d_=a[m],d_[m]; j=rn.random(len(a)); nr=d_<FG; fg=figures(a[:,:2],nr,j<.4,rn,ix); s=rn.uniform(.93,1.06,len(a)); inst(np.c_[a[:,:2],zat(a[:,0],a[:,1])+.008],a[:,2],s,s,np.where(nr,fg,np.where(j<.4,ix('person0'),ix('person1'))),rn.integers(0,2**31,len(a))); n['people']=len(a)
    # roof clutter: tanks, ducts, small plant, water pipes on flat roofs seen from above
    r=c['roofs']; m=np.nonzero(r['flat']&(r['bd']<V.get('clutter',700.))&(r['H']>5)&(r['H']+r['zb']<V.get('_camz',1e9))&(r['area']>45))[0]; ob=[]; mats=[pm(hx(q)) for q in(0xb9bcbb,0x8e9496,0xc9c4b6,0x6f7a7e,0x9b6b4e,0xd8d8d4)]
    for i in m:
        v=r['PV'][r['st'][r['rq0'][i]]:r['st'][r['rq0'][i]+1]]; 
        if len(v)<4: continue
        po=shapely.Polygon(v); a=r['ax'][i]; a=a if np.hypot(*a)>.5 else np.array([1.,0.]); po=po.buffer(-1.3); k=int(min(r['area'][i]/45,26)*rn.uniform(.5,1.1)); x0,y0,x1,y1=po.bounds if not po.is_empty else (0,0,0,0); z=r['zb'][i]+r['H'][i]
        if po.is_empty: continue
        for _ in range(k):
            q=np.array([rn.uniform(x0,x1),rn.uniform(y0,y1)]); 
            if not po.contains(shapely.Point(q)): continue
            t=rn.random(); h=(.45,.35,.4) if t<.35 else (.7,.7,.75) if t<.5 else (rn.uniform(1.5,4),.12,.10) if t<.75 else (.25,rn.uniform(1.,3.),.2) if t<.9 else (.9,1.3,1.1); ob.append((*q,z+h[2]+(.25 if t<.75 else 0),*h,a[0],a[1],mats[int(rn.random()*6)]))
    if ob: a=np.array(ob); obox(a[:,:3],a[:,3:6],a[:,6],a[:,7],a[:,8].astype(int)); n['roof parts']=len(a)
    return n
