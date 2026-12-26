# pull near-coincident parallel segments onto one axis, so the renderer can bundle them side by side
import json,numpy as np
from collections import defaultdict
D=__import__('os').environ['V2_WORK']+'/data/'
l=json.load(open(D+'lay.json'));P=np.array(l['P']);n=l['net'];N=n['nodes'];R=n['real']
nm=lambda i:(N[i]['zh'] if i<R else 'b')+f'#{i}'
adj=defaultdict(set);E=set();lk={i for e in n['links'] for i in e}
for p,q in zip(n['paths'],n['full']):
    for u,v in zip(q,q[1:]):
        if u!=v: adj[u].add(v);adj[v].add(u);E.add((min(u,v),max(u,v)))
E=sorted(E)
unit=lambda v:v/max(np.hypot(*v),1e-9)
X2=lambda a,b:a[0]*b[1]-a[1]*b[0]
def chain(u,v):
    d=unit(P[v]-P[u]); c=[u,v]
    for end in(0,1):
        while 1:
            a=c[-1] if end else c[0]; b=c[-2] if end else c[1]
            nx=[w for w in adj[a] if w!=b and abs(X2(unit(P[w]-P[a]),d))<.02 and np.hypot(*(P[w]-P[a]))>.05]
            if not nx or nx[0] in c: break
            c.append(nx[0]) if end else c.insert(0,nx[0])
    return c
def shift(c,de):
    d=unit(P[c[-1]]-P[c[0]]);k=np.array([-d[1],d[0]]);new={}
    s=set(c)
    if any(i in lk for i in c): return
    for i in c[1:-1]:
        if adj[i]-s: return
        new[i]=P[i]+de*k
    for i in(c[0],c[-1]):
        o=[w for w in adj[i] if w not in s]
        if len(o)==0: new[i]=P[i]+de*k; continue
        if len(o)>1: return
        v=unit(P[i]-P[o[0]]); s_=v@k
        if abs(s_)<.3: return
        q=P[i]+v*de/s_
        if (q-P[o[0]])@v<3 : return
        new[i]=q
    seq=[new[i]@d for i in c]
    al=[i for i in USED if i not in new]; Q=P[al]
    if any(i in USED and np.hypot(*(Q-q).T).min()<4.2 and np.hypot(*(Q-q).T).min()<np.hypot(*(Q-P[i]).T).min() for i,q in new.items()): return
    if min(np.diff(seq))<2.5*(min(np.diff([P[i]@d for i in c]))>2.5): return
    return new
def near():
    o=[]
    A=P[[e[0] for e in E]];B=P[[e[1] for e in E]];DD=B-A;M=np.hypot(*DD.T);Un=DD/np.maximum(M,1e-9)[:,None]
    for a in range(len(E)):
        if M[a]<.5: continue
        d=Un[a];k=np.array([-d[1],d[0]]);r=(A-A[a]);t0=r@d;t1=(B-A[a])@d;of=r@k
        ov=np.minimum(M[a],np.maximum(t0,t1))-np.maximum(0,np.minimum(t0,t1))
        for b in np.where((np.abs(Un@k)<.03)&(np.abs(of)>.08)&(np.abs(of)<2.5)&(ov>2.5)&(M>.5))[0]:
            if b>a: o.append((ov[b],of[b],E[a],E[b]))
    return sorted(o,key=lambda t:-t[0])
USED={i for q in n['paths'] for i in q['nodes']}
done=0;fail=set()
for it in range(80):
    for ov,of,a,b in near():
        if (a,b) in fail: continue
        fail.add((a,b))
        d=unit(P[a[1]]-P[a[0]]);k=np.array([-d[1],d[0]])
        for e,s in((b,-of),(a,of)):
            c=chain(*e);dc=unit(P[c[-1]]-P[c[0]]);new=shift(c,s*(1 if dc@d>0 else -1))
            if new:
                for i,q in new.items(): P[i]=q
                done+=1;print('ok',round(ov),round(of,2),[nm(i) for i in c][:4]);break
        else: print('--',round(ov),round(of,2),nm(a[0]),nm(a[1]),'|',nm(b[0]),nm(b[1])); continue
        break
    else: break
print('moved',done,'left',len(near()))
l['P']=P.tolist();json.dump(l,open(D+'lay.json','w'),ensure_ascii=False)
