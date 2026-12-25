"""Estimated legs + chains + smoothing of the physical graph -> raw/rail/geom.pkl
chain = maximal through-running track; every graph node gets a smoothed position per chain."""
import pickle,math,sys,collections,time,os
import numpy as np, scipy.sparse as sp
from scipy.spatial import cKDTree
from scipy.linalg import solveh_banded
sys.path.insert(0,'/home/user/prd-atlas/src/common')
from linecfg import *
import hk
R='/home/user/prd-atlas/data/raw/rail/'
def hermite_curve(P,t0=None,t1=None,step=30.):
    """smooth curve through control points (centripetal Catmull-Rom with optional end tangents), limited curvature"""
    P=np.asarray(P,float); n=len(P); d=np.maximum(np.hypot(*np.diff(P,axis=0).T),1.); T=np.zeros_like(P)
    for i in range(1,n-1): T[i]=((P[i]-P[i-1])/d[i-1]*d[i]+(P[i+1]-P[i])/d[i]*d[i-1])/(d[i-1]+d[i])
    T[0]=t0 if t0 is not None else (P[1]-P[0])/d[0]; T[-1]=t1 if t1 is not None else (P[-1]-P[-2])/d[-1]
    if n>2:
        if t0 is None: u=(P[1]-P[0])/d[0]; T[0]=u+(u-T[1])*.5
        if t1 is None: u=(P[-1]-P[-2])/d[-1]; T[-1]=u+(u-T[-2])*.5
    T/=np.maximum(np.hypot(*T.T),1e-9)[:,None]; out=[P[:1]]
    for i in range(n-1):
        k=max(2,int(d[i]/step)); t=np.linspace(0,1,k+1)[1:,None]; m=d[i]*1.05
        out.append((2*t**3-3*t**2+1)*P[i]+(t**3-2*t**2+t)*m*T[i]+(-2*t**3+3*t**2)*P[i+1]+(t**3-t**2)*m*T[i+1])
    return np.vstack(out)
def offset(P,o):
    t=np.gradient(P,axis=0); t/=np.maximum(np.hypot(*t.T),1e-9)[:,None]; return P+np.c_[t[:,1],-t[:,0]]*np.asarray(o).reshape(-1,1)   # + = right
def smooth(P,w,half,pin):
    """min sum w|q-p|^2 + lam*int|q''|^2 ; pinned ends"""
    n=len(P)
    if n<4: return P.copy()
    h=np.maximum(np.hypot(*np.diff(P,axis=0).T),.5)
    rho=1/40.; lam=rho/(2*np.pi/half)**4
    a=2/(h[:-1]*(h[:-1]+h[1:])); c=2/(h[1:]*(h[:-1]+h[1:])); b=-(a+c); m=(h[:-1]+h[1:])/2*lam
    ab=np.zeros((3,n))                                     # upper banded storage
    ab[2,:-2]+=m*a*a; ab[2,1:-1]+=m*b*b; ab[2,2:]+=m*c*c
    ab[1,1:-1]+=m*a*b; ab[1,2:]+=m*b*c; ab[0,2:]+=m*a*c
    W=w.copy(); W[0]=1e5 if pin[0] else max(W[0],1); W[-1]=1e5 if pin[1] else max(W[-1],1)
    ab[2]+=W; return solveh_banded(ab,P*W[:,None],overwrite_ab=True,check_finite=False)
def main():
    t0=time.time()
    G=pickle.load(open(R+'graph.pkl','rb')); XY=G['xy'];ADJ=G['adj'];WT=G['ways']; RT=pickle.load(open(R+'routes.pkl','rb')); net=pickle.load(open(R+'net.pkl','rb')); N=net['nodes']; LN=lines()
    ADJ=collections.defaultdict(list,ADJ); wid=[-1]; nid=[min(XY)-1]
    # ---- estimated legs
    est=0.
    done={}
    for r in RT:
        l=LN[r['line']]; ns=[N[i] for i in r['nodes']]; n=len(ns); A,B=r['runs']
        if not A['miss'] and not B['miss']: continue
        key=lambda run,j: run['pick'].get(j if not run['rev'] else (n-1-j)+(0 if not r['exit'] else 1))
        ms=sorted({a for a,b in A['miss'] if b<n}); grp=[]
        for a in ms:
            if grp and grp[-1][-1]==a: grp[-1].append(a+1)
            else: grp.append([a,a+1])
        for g in grp:
            C=[np.array(ns[j]['xy']) for j in g]; tan=[None,None]
            conn=[[None,None],[None,None]]
            for e,j in((0,g[0]),(1,g[-1])):
                for q,run in((0,A),(1,B)):
                    p=key(run,j)
                    if p is None: continue
                    # direction of an attached leg
                    for (a,b),(nod,ws) in run['legs'].items():
                        if len(nod)>4 and p in(nod[0],nod[-1]):
                            if nod[0]==p: v=np.subtract(XY[nod[0]],XY[nod[4]])
                            else: v=np.subtract(XY[nod[-1]],XY[nod[-5]])
                            v=v/np.hypot(*v); conn[e][q]=p; tan[e]=v if e==0 else -v
                if any(conn[e]): C[0 if e==0 else -1]=np.mean([XY[p] for p in conn[e] if p is not None],0)
            # terminal of the leg on the line's own operating track (extension of an open line): use its end
            P=hermite_curve(C,tan[0],tan[1]); s=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; est+=s[-1]
            tram=l['cls'] in('tram','lrt','apm'); half=2.1 if tram else 6. if l['cls']=='metro' else 2.5
            for q,run in((0,A),(1,B)):
                sg=1 if not l['sys'] in LEFT else -1
                Q=offset(P,np.full(len(P),half*sg*(1 if q==0 else -1)))
                for e in(0,1):
                    if conn[e][q] is not None:
                        x=XY[conn[e][q]]; dd=s if e==0 else s[-1]-s; w=np.clip(1-dd/250,0,1); w=w*w*(3-2*w); Q+=(np.array(x)-Q[0 if e==0 else -1])*w[:,None]
                w=wid[0]; wid[0]-=1; WT[w]=('C' if r['status']=='U' else 'P',{'metro':'subway','ic':'rail','hsr':'rail','tram':'light_rail','lrt':'light_rail'}.get(l['cls'],'subway'),{'est':'1','name':l['zh'],'_line':r['line']})
                ids=[]
                for i,p in enumerate(Q):
                    if i==0 and conn[0][q] is not None: ids.append(conn[0][q]); continue
                    if i==len(Q)-1 and conn[1][q] is not None: ids.append(conn[1][q]); continue
                    ids.append(nid[0]); XY[nid[0]]=(float(p[0]),float(p[1])); nid[0]-=1
                for a,b in zip(ids,ids[1:]): ADJ[a].append((b,w,1));ADJ[b].append((a,w,-1))
                k=(g[0],g[-1]) if q==0 else (n-1-g[-1]+(1 if r['exit'] else 0),n-1-g[0]+(1 if r['exit'] else 0))
                nod=ids if q==0 else ids[::-1]
                run['legs'][k]=(nod,[w]*(len(nod)-1)); run['est']=run.get('est',[])+[k]
                for j,nx in((k[0],nod[0]),(k[1],nod[-1])): run['pick'].setdefault(j,nx)
    # ---- full node path of each run
    used=collections.defaultdict(set); follow=collections.Counter()
    for r in RT:
        for run in r['runs']:
            path=[];ws=[];jumps=[]; L=sorted(run['legs'].items())
            for (a,b),(nod,w) in L:
                if path and path[-1]!=nod[0]: jumps.append(len(path)-1); path+=nod; ws+=[None]+w
                elif path: path+=nod[1:]; ws+=w
                else: path=list(nod); ws=list(w)
            # small breaks (a leg borrowed from the other track): connect with an S-curve between the two tracks
            fixed=[]
            for J_ in reversed(jumps):
                gap=math.dist(XY[path[J_]],XY[path[J_+1]])
                if gap>60: fixed.append(J_); continue
                need=max(35.,gap*4); i_,L_=J_,0.
                while i_>1 and L_<need and ws[i_-1] is not None: L_+=math.dist(XY[path[i_]],XY[path[i_-1]]); i_-=1
                j_,L_=J_+1,0.
                while j_<len(path)-2 and L_<need and ws[j_] is not None: L_+=math.dist(XY[path[j_]],XY[path[j_+1]]); j_+=1
                w=wid[0]; wid[0]-=1; t0_=dict(WT[ws[i_-1] if ws[i_-1] is not None else ws[j_]][2]); t0_['est']='1'; t0_['_line']=r['line']; w0_=WT[ws[i_-1] if ws[i_-1] is not None else ws[j_]]; t0_['_keep']='1'; WT[w]=(w0_[0],w0_[1],t0_)
                p0_,p1_=np.array(XY[path[i_]]),np.array(XY[path[j_]]); u0_=np.subtract(p0_,XY[path[i_-1]]); u1_=np.subtract(XY[path[j_+1]],p1_); D_=np.hypot(*(p1_-p0_)); u0_=u0_/np.hypot(*u0_)*D_; u1_=u1_/np.hypot(*u1_)*D_; m_=max(2,int(D_/12)); ids=[path[i_]]
                for q_ in range(1,m_):
                    x_=q_/m_; p_=(2*x_**3-3*x_**2+1)*p0_+(x_**3-2*x_**2+x_)*u0_+(-2*x_**3+3*x_**2)*p1_+(x_**3-x_**2)*u1_; XY[nid[0]]=(float(p_[0]),float(p_[1])); ids.append(nid[0]); nid[0]-=1
                ids.append(path[j_])
                for a,b in zip(ids,ids[1:]): ADJ[a].append((b,w,1));ADJ[b].append((a,w,-1))
                for k_,v_ in list(run['pick'].items()):
                    if v_ in path[i_+1:j_]: run['pick'][k_]=ids[min(range(len(ids)),key=lambda z_:math.dist(XY[ids[z_]],XY[v_]))]
                path[i_:j_+1]=ids; ws[i_:j_]=[w]*(len(ids)-1)
            jumps=fixed
            run['path']=path;run['ways']=ws;run['jumps']=jumps
            for a,b,w in zip(path,path[1:],ws):
                if w is not None: used[(min(a,b),max(a,b))].add(r['line'])
            for a,b,c,w1,w2 in zip(path,path[1:],path[2:],ws,ws[1:]):
                if w1 is not None and w2 is not None: follow[(b,min(a,c),max(a,c))]+=1
    print('estimated legs km %.1f'%(est/1000),'jumps',[(r['line'],r['status'],len(x['jumps'])) for r in RT for x in r['runs'] if x['jumps']][:20])
    # ---- chains
    pair={}
    for n,l in ADJ.items():
        m=list({b:(w,d) for b,w,d in l if b!=n}.keys())
        if len(m)==2:
            u=np.subtract(XY[n],XY[m[0]]);v=np.subtract(XY[m[1]],XY[n]); c=(u@v)/((np.hypot(*u)*np.hypot(*v)) or 1)
            if c>.3 or min(np.hypot(*u),np.hypot(*v))<5: pair[(n,m[0])]=m[1];pair[(n,m[1])]=m[0]
        elif len(m)>2:
            c=[]
            for i in range(len(m)):
                for j in range(i):
                    u=np.subtract(XY[n],XY[m[i]]);v=np.subtract(XY[m[j]],XY[n]); k=(u@v)/((np.hypot(*u)*np.hypot(*v)) or 1)
                    f=follow.get((n,min(m[i],m[j]),max(m[i],m[j])),0)
                    if k>.7: c.append((k+(.02*min(f,3)),m[i],m[j]))
            for k,a,b in sorted(c,reverse=True):
                if (n,a) in pair or (n,b) in pair: continue
                pair[(n,a)]=b;pair[(n,b)]=a
    ew={}
    for a,l in ADJ.items():
        for b,w,d in l: ew.setdefault((min(a,b),max(a,b)),w)
    seen=set(); chains=[]
    for a,b in ew:
        if (a,b) in seen: continue
        seen.add((a,b)); ch=[a,b]
        for end in(0,1):
            while True:
                p,q=(ch[-2],ch[-1]) if end==0 else (ch[1],ch[0]); nx=pair.get((q,p))
                if nx is None or (min(q,nx),max(q,nx)) in seen: break
                seen.add((min(q,nx),max(q,nx)))
                if end==0: ch.append(nx)
                else: ch.insert(0,nx) if len(ch)<3000 else ch.__setitem__(slice(0,0),[nx])
        chains.append(ch)
    print(len(chains),'chains',round(time.time()-t0,1),'s',len(ew),'edges')
    # ---- smoothing
    def weights(ch):
        n=len(ch); P=np.array([XY[a] for a in ch]); w=np.ones(n); real=[i for i in range(n) if ch[i]>0 or i in(0,n-1) or WT[ew[(min(ch[i],ch[i-1]),max(ch[i],ch[i-1]))]][2].get('est')]
        V=P[real]; th=np.zeros(len(V)); 
        if len(V)>2:
            u=np.diff(V,axis=0); th[1:-1]=np.arctan2(u[:-1,0]*u[1:,1]-u[:-1,1]*u[1:,0],(u[:-1]*u[1:]).sum(1))
        for k,(i,j) in enumerate(zip(real,real[1:])):
            if j-i>1:
                L=math.dist(P[i],P[j]); a,b=th[k],th[k+1]; m=min(abs(a),abs(b))
                if a*b>0 and m>.006 and L/max(abs(a),abs(b))>180: v=.002
                else: v=float(np.clip((L-90)/200,.004,1))
                w[i+1:j]=v
        return P,w
    ci={}
    for c,ch in enumerate(chains):
        for i,(a,b) in enumerate(zip(ch,ch[1:])): ci[(min(a,b),max(a,b))]=(c,i)
    # ---- official Hong Kong platforms: move the mapped track onto the surveyed track centre
    HK=[]; RAW=[np.array([XY[a] for a in ch]) for ch in chains]; SHIFT={}; HKN={}
    if os.path.exists(hk.F):
        where=[{a:i for i,a in enumerate(ch)} for ch in chains] if False else None
        def ahead(p_):
            """continue a path straight on past its last node for 330 m (platforms reach beyond the last stop)"""
            q_=list(p_); L_=0.; seen_=set(q_[-3:])
            while L_<330:
                u_=np.subtract(XY[q_[-1]],XY[q_[-2]]); best=None
                for b_,w_,_ in ADJ[q_[-1]]:
                    if b_ in seen_: continue
                    v_=np.subtract(XY[b_],XY[q_[-1]]); c_=float(u_@v_)/((np.hypot(*u_)*np.hypot(*v_)) or 1)-(.02 if WT[w_][2].get('service') else 0)
                    if c_>.85 and (best is None or c_>best[0]): best=(c_,b_)
                if best is None: break
                L_+=math.dist(XY[q_[-1]],XY[best[1]]); q_.append(best[1]); seen_.add(best[1])
            return q_
        def longer(p_): return ahead(ahead(p_)[::-1])[::-1]
        def loc(c,a):
            i=chains[c].index(a); P_=RAW[c][max(0,i-25):i+26]
            for r_ in RT:
                if r_['status']!='O': continue
                for run_ in r_['runs']:
                    if a in LOCP.setdefault(id(run_),{x:k for k,x in enumerate(run_['path'])}): e_=run_.setdefault('_long',longer(run_['path'])); k=e_.index(a); return np.array([XY[x] for x in e_[max(0,k-25):k+26]])
            return P_
        LOCP={}
        HK,bad,EXT=hk.match(RT,N,ci,loc,None); print('HK platforms matched',len(HK),'unmatched',bad); dd=np.array([h['d'] for h in HK]); print('  track offset OSM vs official: median %.1f p90 %.1f max %.1f m'%(np.median(dd),np.percentile(dd,90),dd.max()),[(h['slug'],h['line'],round(h['d'])) for h in HK if h['d']>12])
        import heapq
        PH={}
        for r in RT:
            for run in r['runs']:
                if r['status']=='O':
                    e_=run.pop('_long',None) or longer(run['path'])
                    for k_,a_ in enumerate(e_): PH.setdefault((r['line'],a_),(e_,k_))
        SRC={}
        for h in HK:
            p,k_=PH[(h['line'],h['a'])]; lo,hi=max(0,k_-60),min(len(p),k_+61); Q=np.array([XY[a_] for a_ in p[lo:hi]]); T=h['tce']; pr=hk.proj(T,Q); L=np.hypot(*np.diff(T,axis=0).T).sum(); ins=(pr[:,0]>.5)&(pr[:,0]<L-.5)&(pr[:,1]<30)
            if not ins.any(): ins[np.argmin(pr[:,1])]=True
            for j_ in np.where(ins)[0]:
                D=pr[j_,2:4]-Q[j_]; a_=p[lo+j_]
                if a_ not in SRC or pr[j_,1]<np.hypot(*SRC[a_]): SRC[a_]=D
        # platforms on further tracks (third platforms, race-day station): nearest free parallel track
        inHK=[(a_,p_) for a_,p_ in XY.items() if 12000<p_[0]<77000 and -85000<p_[1]<-36000]; KA=cKDTree([p_ for _,p_ in inHK]); taken=set(SRC)
        for h in EXT:
            T=h['tce']; L=np.hypot(*np.diff(T,axis=0).T).sum(); T2=hk.dens(T,4.); cand=sorted({i for q_ in KA.query_ball_point(T2,14.) for i in q_}); C_={}
            for i in cand:
                a_=inHK[i][0]
                if a_ in taken or not ADJ[a_]: continue
                c_,_=ci[(min(a_,ADJ[a_][0][0]),max(a_,ADJ[a_][0][0]))]; C_.setdefault(c_,[]).append(a_)
            best=None
            for c_,l_ in C_.items():
                P_=RAW[c_]; pr=hk.proj(P_,T2); d_=pr[:,1]; long_=pr[-1,0]-pr[0,0]; ov=abs(long_)/L
                if ov<.6: continue
                sc=float(np.median(d_)); best=min(best,(sc,c_,l_),key=lambda v:v[0]) if best else (sc,c_,l_)
            if best is None: print('  no free track for',h['zh'],h['line'],h['no']); continue
            sc,c_,l_=best; pr=hk.proj(T,np.array([XY[a_] for a_ in l_])); n_=0
            for a_,q_ in zip(l_,pr):
                if .5<q_[0]<L-.5: SRC[a_]=q_[2:4]-np.array(XY[a_]); n_+=1
            taken|=set(l_); mid=l_[len(l_)//2]; h.update(chain=c_,a=mid,d=sc,dmax=sc); HK.append(h); print('  further platform',h['zh'],h['line'],h['no'],'track offset %.1f'%sc,'nodes',n_)
        # spread: every node within reach takes the distance-weighted correction of the platform nodes
        acc=collections.defaultdict(lambda:[0.,0.,0.])
        for a_,D in SRC.items():
            if all(b_ in SRC for b_,_,_ in ADJ[a_]): continue
            R_=180+8*np.hypot(*D); dist={a_:0.}; hq=[(0.,a_)]
            while hq:
                d_,n_=heapq.heappop(hq)
                if d_>dist.get(n_,1e9): continue
                if n_ not in SRC: t_=1-d_/R_; w_=t_*t_*(3-2*t_)/max(d_,1.); q_=acc[n_]; q_[0]+=w_; q_[1]+=w_*D[0]*t_*t_*(3-2*t_); q_[2]+=w_*D[1]*t_*t_*(3-2*t_)
                for b_,w2,_ in ADJ[n_]:
                    e_=d_+math.dist(XY[n_],XY[b_])
                    if e_<R_ and b_ not in SRC and e_<dist.get(b_,1e9): dist[b_]=e_; heapq.heappush(hq,(e_,b_))
        COR={a_:np.asarray(D) for a_,D in SRC.items()}; COR.update({a_:np.array([q_[1],q_[2]])/q_[0] for a_,q_ in acc.items()})
        for c,ch in enumerate(chains):
            k_=[i for i,a_ in enumerate(ch) if a_ in COR]
            if k_:
                S=SHIFT[c]=np.zeros_like(RAW[c]); S[k_]=[COR[ch[i]] for i in k_]; f_={i for i in k_ if ch[i] in SRC}
                HKN[c]=f_
        print('  corrected nodes',len(COR),'on platforms',len(SRC))
    host={}; pos=[None]*len(chains); kind=[]
    data=[]
    for c,ch in enumerate(chains):
        P,w=weights(ch)
        if c in SHIFT:
            P=P+SHIFT[c]; w=w.copy(); w[sorted(HKN[c])]=np.maximum(w[sorted(HKN[c])],40.)
        ks=collections.Counter(WT[ew[(min(a,b),max(a,b))]][1] for a,b in zip(ch[::5],ch[1::5])); k=ks.most_common(1)[0][0]; kind.append(k)
        sv=collections.Counter(WT[ew[(min(a,b),max(a,b))]][2].get('service','') for a,b in zip(ch[::3],ch[1::3])).most_common(1)[0][0]
        half={'tram':40.,'light_rail':50.,'monorail':60.,'funicular':60.,'rail':150.,'subway':110.}.get(k,110.)
        if sv in('yard','crossover','siding','spur'): half=min(half,60.)
        data.append((P,w,half)); pos[c]=smooth(P,w,half,(False,False))
        for i in range(1,len(ch)-1): host.setdefault(ch[i],(c,i))
    for it in range(2):
        for c,ch in enumerate(chains):
            P,w,half=data[c]; P=P.copy(); pin=[False,False]
            for e in(0,-1):
                h=host.get(ch[e])
                if h and h[0]!=c: P[e]=pos[h[0]][h[1]]; pin[e]=True
                elif h is None:
                    if len(ADJ[ch[e]])>1: pin[e]=True      # ends meeting ends: keep the mapped point
            if any(pin): pos[c]=smooth(P,w,half,pin)
    dev=np.concatenate([np.hypot(*(pos[c]-data[c][0]).T)[[i for i,a in enumerate(ch) if a>0] or [0]] for c,ch in enumerate(chains)])
    print('deviation at mapped nodes: median %.2f p95 %.2f p99.5 %.2f max %.1f'%(np.median(dev),*np.percentile(dev,[95,99.5]),dev.max()))
    pickle.dump(dict(hk=HK,ways=WT,routes=RT,chains=chains,pos=pos,ew=ew,ci=ci,used=dict(used),kind=kind),open(R+'geom.pkl','wb'),4); print(round(time.time()-t0,1),'s')
if __name__=='__main__': main()
