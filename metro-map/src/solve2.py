"""second round: positions are taken as drawn, only the octilinear directions are made exact"""
import json,sys,numpy as np
from layout import LP,D8
from net import L
D=__import__('os').path.dirname(__import__('os').path.abspath(__file__))+'/../data/'
l=json.load(open(D+sys.argv[1])); P0=np.array(l['P']); n=l['net']; R=n['real']; N=n['nodes']; nm=lambda i:N[i]['zh'] if i<R else 'b(%.0f,%.0f)'%tuple(P0[i])
v=json.load(open(D+sys.argv[2])); Pv=np.array(v['P']); Rv=v['net']['real']
U,V,lab=(np.array(l[k]) for k in('U','V','lab')); link=np.array([s==['link'] for s in l['lines']]); ln0=np.hypot(*(P0[V]-P0[U]).T)
moved=np.array([i<Rv and np.hypot(*(P0[i]-Pv[i]))>.3 for i in range(R)])
lp=LP(2*len(P0))
for i in range(len(P0)): lp.vlo[2*i],lp.vhi[2*i],lp.vlo[2*i+1],lp.vhi[2*i+1]=(16.,1173.,14.,827.)
for e in range(len(U)):
    u,w=U[e],V[e]; dx,dy=D8[lab[e]]
    al=[t for t in[(2*w,dx),(2*u,-dx),(2*w+1,dy),(2*u+1,-dy)] if t[1]]; ac=[t for t in[(2*w,-dy),(2*u,dy),(2*w+1,dx),(2*u+1,-dx)] if t[1]]
    if not link[e]: lp.absdev(ac,0.,200.)
    lp.ge(al,min(ln0[e]*.8,5.),30.)
for i in range(len(P0)):
    t=.15 if i>=R else 2. if moved[i] else .8
    lp.absdev([(2*i,1.)],P0[i,0],t); lp.absdev([(2*i+1,1.)],P0[i,1],t)
x,st=lp.solve(); P=x[:2*len(P0)].reshape(-1,2); d=P[V]-P[U]; off=np.abs(-D8[lab][:,1]*d[:,0]+D8[lab][:,0]*d[:,1])*~link; al=(d*D8[lab]).sum(1)
print(st,'off',(off>.05).sum())
for e in np.where(off>.05)[0]: print(' off',round(off[e],2),l['lines'][e],nm(U[e]),nm(V[e]))
for e in np.where(~link&(al<np.where((U<R)&(V<R),4.5,.8)))[0]: print(' short',round(al[e],1),l['lines'][e],nm(U[e]),nm(V[e]))
m=np.hypot(*(P-P0).T)
for i in np.argsort(-m)[:40]:
    if m[i]>.8 and i<R: print(' moved',nm(i),(P[i]-P0[i]).round(1))
l.update(P=P.tolist(),off=off.tolist()); json.dump(l,open(D+sys.argv[3],'w'),ensure_ascii=False)
