"""structural checks of the final layout"""
import json,sys,numpy as np
from collections import defaultdict
from scipy.spatial import cKDTree
from net import L; from geo import *
D=__import__('os').path.dirname(__import__('os').path.abspath(__file__))+'/../data/'; l=json.load(open(D+'lay.json')); n=l['net'];N=n['nodes'];R=n['real'];P=np.array(l['P'])
nl=defaultdict(set)
for p in n['paths']:
    for i in p['nodes']: nl[i].add(p['line'])
G=np.array([[a['x'],a['y']] for a in N]); us=np.array(sorted(i for i in nl if N[i]['src']!='exit')); nm=lambda i:f"{i}{N[i]['zh']}"
print('lines without path',[k for k in L if k not in {p['line'] for p in n['paths']}],'| path without line',{p['line'] for p in n['paths']}-set(L))
bn=defaultdict(list)
for i in us: bn[N[i]['zh']].append(i)
print('same name:'); 
for z,v in bn.items():
    if len(v)>1: print('  ',z,[(int(i),sorted(nl[i])) for i in v],'km',round(float(np.hypot(*(G[v[0]]-G[v[1]]))),1))
print('real position < 250 m apart, not joined or linked:'); LK={tuple(sorted(e)) for e in n['links']}
for a,b in cKDTree(G[us]).query_pairs(.25):
    a,b=int(us[a]),int(us[b])
    if tuple(sorted((a,b))) not in LK and not nl[a]&nl[b]: print('  ',nm(a),sorted(nl[a]),nm(b),sorted(nl[b]),round(float(np.hypot(*(G[a]-G[b]))),2))
print('zig-zags (detour > 1.6 with a turn > 120 deg on the ground):')
for p in n['paths']:
    q=[i for i in p['nodes'] if N[i]['src']!='exit']
    for a,b,c in zip(q,q[1:],q[2:]):
        u,v=G[b]-G[a],G[c]-G[b]; k=u@v/max(np.hypot(*u)*np.hypot(*v),1e-9)
        if k<-.45 and min(np.hypot(*u),np.hypot(*v))>.35: print('  ',p['line'],p['status'],nm(a),nm(b),nm(c),round(float(k),2),[N[i]['src'] for i in(a,b,c)])
print('direction on page differs > 100 deg from the ground (segments > 1.5 km):')
for p in n['paths']:
    q=[i for i in p['nodes'] if N[i]['src']!='exit']
    for a,b in zip(q,q[1:]):
        u,v=G[b]-G[a],P[b]-P[a]; k=u@v/max(np.hypot(*u)*np.hypot(*v),1e-9)
        if k<-.17 and np.hypot(*u)>1.5: print('  ',p['line'],nm(a),nm(b),round(float(k),2),round(float(np.hypot(*u)),1),'km')
print('stations on a foreign line:')
for p,q in zip(n['paths'],n['full']):
    for u,v in zip(q,q[1:]):
        a,b=P[u],P[v]; ab=b-a; t=np.clip(((P[us]-a)@ab)/max(ab@ab,1e-9),0,1); d=np.hypot(*(a+t[:,None]*ab-P[us]).T)
        for i in us[d<1.6]:
            if i not in(u,v) and p['line'] not in nl[i]: print('  ',p['line'],nm(u) if u<R else 'b',nm(v) if v<R else 'b','over',nm(i),sorted(nl[i]))
print('missing English:',[nm(i) for i in us if not N[i]['en']])
