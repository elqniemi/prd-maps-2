import sys,json,time; sys.path.insert(0,sys.argv[1]); D=sys.argv[2]+'/'
from net import L; from geo import *; from layout import *
base,sig=float(sys.argv[3]),float(sys.argv[4]); rounds=int(sys.argv[5])
n=json.load(open(D+'net.json')); N=n['nodes']
# exits -> pseudo nodes
DIR={'N':(0,1),'E':(1,.25),'W':(-1,0)}
for p in n['paths']:
    if 'exit' in p:
        a=N[p['nodes'][-1]]; dx,dy=DIR[p['exit']]; N.append(dict(zh='',en='',alt=[],x=a['x']+dx*9,y=a['y']+dy*9,src='exit')); p['nodes'].append(len(N)-1)
G=np.array([(a['x'],a['y']) for a in N])
sysw={'LR':.45}
w=np.full(len(N),1.)
for p in n['paths']:
    if p['line'] in('LR','HKT','KTG','THP1'): 
        for i in p['nodes']: w[i]=min(w[i],.75)
x0,x1=G[:,0].min()-9,G[:,0].max()+8; y0,y1=G[:,1].min()-22,G[:,1].max()+6
PW,PH=1189.,841.; M=22.
box=(x0,x1,y0,y1); Wp=Warp(G,w,box,base=base,sig=sig)
a,b=Wp(G[:,0],G[:,1]); X=M+(a-x0)/(x1-x0)*(PW-2*M); Y=M+(b-y0)/(y1-y0)*(PH-2*M)   # y up, mm
P0=np.c_[X,Y]
E={}
real=len(N)
BC={'O':0,'U':1,'P':2}
# long edges get bend nodes
def cls(l): return 'link' if l=='link' else L[l]['cls']
def eadd(u,v,l):
    E.setdefault((min(u,v),max(u,v)),set()).add(l)
pairs={}
for p in n['paths']:
    for u,v in zip(p['nodes'],p['nodes'][1:]):
        if u!=v: pairs.setdefault((min(u,v),max(u,v)),set()).add(p['line'])
bends={}; Pl=list(map(tuple,P0))
for (u,v),ls in pairs.items():
    d_=P0[v]-P0[u]; m=np.hypot(*d_); k=0 if m<26 else 1 if m<70 else 2
    if m>=20 and all(cls(l) in('hsr','ic') for l in ls): k=max(k,1)
    c=[]
    for t in range(k):
        q=P0[u]+d_*(t+1)/(k+1); c.append(len(Pl)); Pl.append(tuple(q))
    bends[u,v]=c
P0=np.array(Pl); w=np.r_[w,np.ones(len(P0)-len(w))]
full=[]
for p in n['paths']:
    q=[p['nodes'][0]]
    for u,v in zip(p['nodes'],p['nodes'][1:]):
        if u==v: continue
        c=bends[min(u,v),max(u,v)]; q+= (c if u<v else c[::-1])+[v]
    full.append(q)
    for u,v in zip(q,q[1:]): eadd(u,v,p['line'])
for u,v in n['links']: eadd(u,v,'link')
ek=list(E); U=np.array([e[0] for e in ek]); V=np.array([e[1] for e in ek]); ei={e:i for i,e in enumerate(ek)}
thr={}
for q in full:
    for a_,b_,c_ in zip(q,q[1:],q[2:]):
        if a_==c_: continue
        i,j=ei[min(a_,b_),max(a_,b_)],ei[min(b_,c_),max(b_,c_)]
        if i!=j: thr[min(i,j),max(i,j)]=thr.get((min(i,j),max(i,j)),0)+1
ln=np.hypot(*(P0[V]-P0[U]).T); print(real,'nodes',len(ek),'edges; warped edge mm pct',np.percentile(ln,[2,10,25,50,75,90]).round(1))
lines=[E[k] for k in ek]
isb=np.array([u>=real or v>=real for u,v in ek]); lrt=np.array([l<={'LR','link'} for l in lines]); link=np.array([l=={'link'} for l in lines]); hs=np.array([all(cls(x)=='hsr' for x in l) for l in lines])
def lens(lab):
    H_=lab%4==0;V_=lab%4==2
    a=np.where(H_,LH,np.where(V_,LV,LD)); a=np.where(lrt,a*.72,a); a=np.where(isb,2.,a); a=np.where(link,5.,a); return a
import os; LS=float(os.environ.get('LS','1')); LH,LV,LD=11.5*LS,7.4*LS,8.4*LS
teth=np.ones(len(P0)); teth[real:]=.3
lab=directions(P0,U,V,thr,n_it=9_000_000,bendw=1.15); t=time.time(); best=None; P=P0
import os
Wt=dict(oct=float(os.environ.get('OC','40')),min=float(os.environ.get('MN','30')),sep=float(os.environ.get('SP','25')),len=.25,pos=float(sys.argv[6])); DS=float(os.environ.get('DS','5')); LS=float(os.environ.get('LS','1'))
frame=(16.,PW-16,16.,PH-16)
for it in range(int(sys.argv[7])):
    Lm=lens(lab); P,off=solve_layout(P0,U,V,lab,Lm,np.maximum(ln,Lm),teth,DS,rounds=rounds,frame=frame,soft=hs,W=Wt,P_start=P,log=(lambda s:None))
    dd=P[V]-P[U]; lnn=np.hypot(*dd.T); bad=(off>.35); short=(lnn<Lm*.8)&~isb
    sc=bad.sum()+.5*short.sum(); print(f'iter {it}: bad={bad.sum()} short={short.sum()} move={np.abs(P-P0)[:real].mean():.1f} t={time.time()-t:.0f}',flush=True)
    if best is None or sc<best[0]: best=(sc,P.copy(),lab.copy(),off.copy())
    ang=np.where(bad,np.degrees(np.arctan2(dd[:,1],dd[:,0]))%360,lab*45.); wt=np.where(bad,.9,np.clip(ln/12,.8,2.2))
    lab=directions(P,U,V,thr,n_it=3_000_000,bendw=1.0,wt=wt,init=lab,ang=ang,T0=1.2,seed=it+2)
sc,P,lab,off=best; print('best',sc)
n['full']=full; n['real']=real
json.dump(dict(P=P.tolist(),P0=P0.tolist(),U=U.tolist(),V=V.tolist(),lab=lab.tolist(),lines=[sorted(l) for l in lines],off=off.tolist(),box=box,base=base,sig=sig,net=n,w=w.tolist()),open(D+'lay.json','w'),ensure_ascii=False)
