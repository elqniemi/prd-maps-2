"""Physical track graph from OSM (nodes in PRDTM, edges carry way ids). Output raw/rail/graph.pkl"""
import pickle,sys,math,collections
import numpy as np
sys.path.insert(0,'/home/user/prd-atlas/src/common')
from proj import ll2xy,EXTENT
R='/home/user/prd-atlas/data/raw/rail/'
ACT={'subway','rail','light_rail','tram','monorail','funicular'}
MARG=3000.; STEP=40.
def outline(t):
    """platform or building outlines tagged railway=construction are no tracks"""
    return t.get('public_transport') in('platform','station') or t.get('area')=='yes' or 'building' in t or t.get('station') is not None
def cls(t):
    """-> (state 'O'|'C'|'P', kind) or None"""
    r=t.get('railway')
    if outline(t): return None
    if t.get('usage') in('leisure',) or t.get('gauge') in('381','184'): return None
    if t.get('railway:abandoned') or r in('platform','platform_edge','station','abandoned','disused','razed'): return None
    if r in ACT: return ('O',r)
    if r in('construction','proposed','planned'):
        k=t.get(r) or t.get(r+':railway') or t.get('construction:railway') or t.get('proposed:railway') or 'yes'
        if k in('platform','station','entrance','subway_entrance'): return None
        return ('C' if r=='construction' else 'P',k)
    for p,s in(('construction:railway','C'),('proposed:railway','P'),('planned:railway','P')):
        if r is None and t.get(p) and t[p] not in('platform','station','subway_entrance','platform_edge') and not t.get('building') and not t.get('highway'): return (s,t[p])
    return None
if __name__=='__main__':
    W,N,RL=pickle.load(open(R+'osm.pkl','rb'))
    xy={};adj=collections.defaultdict(list);wt={}
    neg=-1; x0,y0,x1,y1=EXTENT
    for w,(n,t) in W.items():
        c=cls(t)
        if c is None or len(n)<2: continue
        X,Y=ll2xy([a[1] for a in n],[a[2] for a in n]); ids=[a[0] for a in n]; chain=[]
        for i in range(1,len(n)):
            if ids[i]==ids[i-1]: continue
            if not any((x0-MARG<X[j]<x1+MARG) and (y0-MARG<Y[j]<y1+MARG) for j in(i-1,i)): continue
            L=math.hypot(X[i]-X[i-1],Y[i]-Y[i-1]); k=max(1,int(math.ceil(L/STEP))); prev=ids[i-1]; xy[prev]=(X[i-1],Y[i-1])
            for j in range(1,k):
                q=neg; neg-=1; xy[q]=(X[i-1]+(X[i]-X[i-1])*j/k,Y[i-1]+(Y[i]-Y[i-1])*j/k); chain.append((prev,q)); prev=q
            xy[ids[i]]=(X[i],Y[i]); chain.append((prev,ids[i]))
        if chain:
            wt[w]=(c[0],c[1],t)
            for a,b in chain: adj[a].append((b,w,1)); adj[b].append((a,w,-1))
    pickle.dump(dict(xy=xy,adj=dict(adj),ways=wt),open(R+'graph.pkl','wb'),4)
    print(len(xy),'nodes',sum(map(len,adj.values()))//2,'edges',len(wt),'ways',collections.Counter(v[:2] for v in wt.values()))
