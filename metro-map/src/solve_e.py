"""octilinear clean-up of the edited layout: keeps v1 where nothing changed, makes room where stations were added"""
import json,sys,time,numpy as np
from scipy.spatial import cKDTree
from layout import LP,D8,seg_cross
from net import L
D=__import__('os').path.dirname(__import__('os').path.abspath(__file__))+'/../data/'
l=json.load(open(D+(sys.argv[1] if len(sys.argv)>1 else 'lay_e.json'))); v=json.load(open(D+'lay_v1.json'))
P0=np.array(l['P']); n=l['net']; R=n['real']; R1=v['net']['real']; N=n['nodes']; nm=lambda i:N[i]['zh'] if i<R else 'b%d'%i
U,V,lab=(np.array(l[k]) for k in('U','V','lab')); E=len(U); cls=[{L[x]['cls'] if x in L else 'link' for x in s} for s in l['lines']]
oldE={(min(a,b),max(a,b)) for a,b in zip(v['U'],v['V'])}; Pv=np.array(v['P'])
ln0=np.hypot(*(P0[V]-P0[U]).T); isb=(U>=R)|(V>=R); link=np.array([c=={'link'} for c in cls]); small=np.array([c<={'lrt','tram','link'} for c in cls])
used={i for p in n['paths'] for i in p['nodes']}
moved=np.array([i>=R1 or np.hypot(*(P0[i]-Pv[i]))>.5 for i in range(R)]+[True]*(len(P0)-R))
vkey={(round(a,1),round(b,1)) for a,b in Pv[R1:]}
for i in range(R,len(P0)): moved[i]=(round(P0[i,0],1),round(P0[i,1],1)) not in vkey
H=lab%4==0; Lm=np.where(H,9.5,np.where(lab%4==2,6.8,7.6)); Lm=np.where(small,Lm*.72,Lm); Lm=np.where(isb,1.2,Lm); Lm=np.where(link,2.,Lm)
oldpair=~moved[U]&~moved[V]; Lm=np.where(oldpair|isb,np.minimum(Lm,ln0),Lm)
def dist(P,e,q):
    a,b=P[U[e]],P[V[e]]; ab=b-a; t=np.clip(((P[q]-a)@ab)/max(ab@ab,1e-9),0,1); return np.hypot(*(a+t*ab-P[q])),t
def viol(P,ds):
    mid=(P[U]+P[V])/2; hl=np.hypot(*(P[V]-P[U]).T)/2; T=cKDTree(P); o=[]
    for e in range(E):
        if link[e]: continue
        for q in T.query_ball_point(mid[e],hl[e]+ds):
            if q in(U[e],V[e]) or (q<R and q not in used): continue
            d,t=dist(P,e,q)
            if d<ds: o.append((e,q,d,t))
    return o
DS=4.6
keep={}; free=set()
for e,q,d,t in viol(P0,DS):
    nrm=np.array([-D8[lab[e]][1],D8[lab[e]][0]]); s=nrm@(P0[q]-P0[U[e]])
    if q>=R and abs(s)<.35: keep[e,q]=s
    elif not(moved[q] or moved[U[e]] or moved[V[e]]): keep[e,q]=s
    elif q<R and not moved[q] and False: free.add((e,q))
print('kept close pairs',len(keep))
seps={}; pp={}; P=P0.copy()
adj=[set() for _ in P]
for a,b in zip(U,V): adj[a].add(b);adj[b].add(a)
for r in range(9):
    lp=LP(2*len(P))
    for i in range(len(P)): lp.vlo[2*i],lp.vhi[2*i],lp.vlo[2*i+1],lp.vhi[2*i+1]=(16.,1173.,14.,827.)
    for e in range(E):
        u,w=U[e],V[e]; dx,dy=D8[lab[e]]
        al=[t for t in[(2*w,dx),(2*u,-dx),(2*w+1,dy),(2*u+1,-dy)] if t[1]]; ac=[t for t in[(2*w,-dy),(2*u,dy),(2*w+1,dx),(2*u+1,-dx)] if t[1]]
        if not link[e]: lp.absdev(ac,0.,150.)
        lp.ge(al,Lm[e],30.); lp.absdev(al,max(ln0[e],Lm[e]),.3)
    for i in range(len(P)):
        t=.45 if not moved[i] else .05
        if i>=R: t*=.4
        lp.absdev([(2*i,1.)],P0[i,0],t); lp.absdev([(2*i+1,1.)],P0[i,1],t)
    for (e,q),s in keep.items():
        k=np.array([-D8[lab[e]][1],D8[lab[e]][0]]); u=U[e]; lp.absdev([t for t in[(2*q,k[0]),(2*u,-k[0]),(2*q+1,k[1]),(2*u+1,-k[1])] if t[1]],s,12.)
    for (e,q),(k,al) in seps.items():
        a,b=U[e],V[e]; lp.ge([t for t in[(2*q,k[0]),(2*q+1,k[1]),(2*a,-k[0]*(1-al)),(2*a+1,-k[1]*(1-al)),(2*b,-k[0]*al),(2*b+1,-k[1]*al)] if t[1]],4.9,14.)
    for (a,b),k in pp.items(): lp.ge([t for t in[(2*a,k[0]),(2*b,-k[0]),(2*a+1,k[1]),(2*b+1,-k[1])] if t[1]],5.2,20.)
    t0=time.time(); x,st=lp.solve(); P=x[:2*len(P)].reshape(-1,2); new=0
    vv=[z for z in viol(P,DS) if (z[0],z[1]) not in keep]
    for e,q,d,t in vv:
        if (e,q) in seps: continue
        if q in adj[U[e]] and t<.02 or q in adj[V[e]] and t>.98: continue
        if q>=R and (q in adj[U[e]] or q in adj[V[e]]): continue
        k=np.array([-D8[lab[e]][1],D8[lab[e]][0]]); s=k@(P[q]-P[U[e]]); s0=k@(P0[q]-P0[U[e]])
        if t<=.02 or t>=.98:
            c=P[q]-P[U[e] if t<.5 else V[e]]; k=D8[int(np.argmax(D8@c))]; s=s0=1
        seps[e,q]=(k*np.sign(s0 if abs(s0)>.3 else s or 1),t); new+=1
    us=np.array(sorted(used))
    for a,b in cKDTree(P[us]).query_pairs(4.8):
        a,b=us[a],us[b]
        if b in adj[a] or (a,b) in pp or not(moved[a] or moved[b]): continue
        c=P[a]-P[b]; c=c+.15*(P0[a]-P0[b]); pp[a,b]=D8[int(np.argmax(D8@c))]; new+=1
    d=P[V]-P[U]; off=np.abs(-D8[lab][:,1]*d[:,0]+D8[lab][:,0]*d[:,1])*~link; al=(d*D8[lab]).sum(1)
    print(f'{r} {time.time()-t0:.1f}s off {(off>.3).sum()} short {(al<Lm-.4).sum()} viol {len(vv)} new {new} move {np.abs(P-P0).mean():.2f}',flush=True)
    if new<3: break
for e in np.where(off>.3)[0]: print(' off',round(off[e],2),l['lines'][e],nm(U[e]),nm(V[e]))
for e in np.where(al<Lm-.4)[0]: print(' short',round(al[e],1),round(Lm[e],1),l['lines'][e],nm(U[e]),nm(V[e]))
for e,q,d,t in vv: 
    if d<3.6 : print(' close',round(d,2),l['lines'][e],nm(U[e]),nm(V[e]),'|',nm(q))
l.update(P=P.tolist(),off=off.tolist()); json.dump(l,open(D+'lay_s.json','w'),ensure_ascii=False)
