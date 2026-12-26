import json,numpy as np
S=__import__('os').environ['V2_WORK']+'/'
l=json.load(open(S+'qb/lay.json')); new=json.load(open(S+'data/net.json')); n=l['net']; N=n['nodes']; P=l['P']
for i,a in enumerate(new['nodes']): assert N[i]['zh']==a['zh']; N[i]['en']=a['en']
Z={a['zh']:i for i,a in enumerate(N) if a['zh'] in('东湖','建设六马路','麓湖','烈士陵园','中医药大学')}
D,J,Lh,M,Y=[Z[k] for k in('东湖','建设六马路','麓湖','烈士陵园','中医药大学')]
R=n['real']
k=next(i for i,p in enumerate(n['paths']) if p['line']=='GZ12'); q=n['full'][k]; print([N[i]['zh'] if i<R else 'b' for i in q][8:18]); nodes=n['paths'][k]['nodes']
i0=q.index(D);i1=q.index(Y)
if i0>i1: i0,i1=i1,i0; seq=[Y,Lh,J,M,D]
else: seq=[D,M,J,Lh,Y]
oldseg=q[i0:i1+1]; n['full'][k]=q[:i0]+seq+q[i1+1:]
i0=nodes.index(D);i1=nodes.index(Y); a,b=min(i0,i1),max(i0,i1); n['paths'][k]['nodes']=nodes[:a]+(seq if nodes[a]==seq[0] else seq[::-1])+nodes[b+1:]
used=set()
for f in n['full']:
    for u,v in zip(f,f[1:]): used.add((min(u,v),max(u,v)))
for u,v in n['links']: used.add((min(u,v),max(u,v)))
E={}
for u,v,lb,ls in zip(l['U'],l['V'],l['lab'],l['lines']):
    if (min(u,v),max(u,v)) in used: 
        o=[p['line'] for p,f in zip(n['paths'],n['full']) if any({a_,b_}=={u,v} for a_,b_ in zip(f,f[1:]))]
        E[min(u,v),max(u,v)]=(u,v,lb,sorted(set(o)) or ['link'])
P[M]=[P[M][0]+2,P[M][1]-4.]
for u,v in zip(seq,seq[1:]):
    e=(min(u,v),max(u,v))
    if e not in E: d=np.array(P[v])-P[u]; E[e]=(u,v,int(round(np.degrees(np.arctan2(d[1],d[0]))/45))%8,['GZ12'])
l['U'],l['V'],l['lab'],l['lines']=[list(t) for t in zip(*E.values())]
# drop orphaned bend nodes from influence: keep but unused
json.dump(l,open(S+'vd/lay.json','w'),ensure_ascii=False)
