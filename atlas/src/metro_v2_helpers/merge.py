import json,numpy as np
S=__import__('os').environ['V2_WORK']+'/'
l=json.load(open(S+'ve/before.json')); n=l['net']; N=n['nodes']; P=np.array(l['P'])
M={1401:791,1487:1353,1485:1361,1205:256,1128:1118,1148:1134,1501:1134}
for a,b in M.items(): assert N[a]['zh']==N[b]['zh'],(a,b)
m=lambda i:M.get(i,i)
print('links',[(N[u]['zh'],N[v]['zh']) for u,v in n['links']])
if not any({u,v}=={256,1053} for u,v in n['links']): n['links'].append([256,1053])
n['links']=[[m(u),m(v)] for u,v in n['links'] if m(u)!=m(v)]
def dd(q):
    o=[]
    for i in q:
        i=m(i)
        if not o or o[-1]!=i: o.append(i)
    return o
for p in n['paths']: p['nodes']=dd(p['nodes'])
n['full']=[dd(q) for q in n['full']]
old={(min(u,v),max(u,v)):(u,v,k) for u,v,k in zip(l['U'],l['V'],l['lab'])}
E={}
def add(u,v,name):
    e=(min(u,v),max(u,v))
    if e not in E:
        if e in old: u,v,k=old[e]
        else: d=P[v]-P[u]; k=int(round(np.degrees(np.arctan2(d[1],d[0]))/45))%8
        E[e]=[u,v,k,set()]
    E[e][3].add(name)
for p,q in zip(n['paths'],n['full']):
    for u,v in zip(q,q[1:]): add(u,v,p['line'])
for u,v in n['links']: add(u,v,'link')
l['U'],l['V'],l['lab'],l['lines']=[list(t) for t in zip(*[(u,v,k,sorted(s)) for u,v,k,s in E.values()])]
json.dump(l,open(S+'ve/lay.json','w'),ensure_ascii=False)
