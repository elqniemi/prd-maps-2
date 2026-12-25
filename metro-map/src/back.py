"""lines that double back on themselves on the page"""
import json,sys,numpy as np
for f in sys.argv[1:] or['../data/lay.json']:
    l=json.load(open(f)); n=l['net'];N=n['nodes'];P=np.array(l['P']);R=n['real']; print('==',f)
    for k,p in enumerate(n['full']):
        q=p['nodes'] if isinstance(p,dict) else p; pa=n['paths'][k]
        for a,b,c in zip(q,q[1:],q[2:]):
            u,v=P[b]-P[a],P[c]-P[b]; d=np.hypot(*u)*np.hypot(*v)
            if d>1e-6 and u@v/d<-.75: print(pa['line'],pa['status'],[N[i]['zh'] if i<R else '-' for i in(a,b,c)],[P[i].round(1).tolist() for i in(a,b,c)])
