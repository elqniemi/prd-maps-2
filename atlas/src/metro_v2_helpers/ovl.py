import json,numpy as np
D=__import__('os').environ['V2_WORK']+'/data/'
l=json.load(open(D+'lay.json'));P=np.array(l['P']);n=l['net'];N=n['nodes'];R=n['real'];U,V=l['U'],l['V']
nm=lambda i:(N[i]['zh'] if i<R else 'b')+f'#{i}'
o=[]
for a in range(len(U)):
    p,q=P[U[a]],P[V[a]];d=q-p;m=np.hypot(*d)
    if m<.5 or l['lines'][a]==['link']: continue
    d/=m; k=np.array([-d[1],d[0]])
    for b in range(a+1,len(U)):
        if l['lines'][b]==['link']: continue
        r,s=P[U[b]],P[V[b]]; e=s-r;me=np.hypot(*e)
        if me<.5 or abs((e/me)@k)>.05: continue
        if abs((r-p)@k)>2.2: continue
        t=sorted(((r-p)@d,(s-p)@d)); ov=min(m,t[1])-max(0,t[0])
        if ov>2.5: o.append((round(ov,1),round(float((r-p)@k),1),l['lines'][a],nm(U[a]),nm(V[a]),l['lines'][b],nm(U[b]),nm(V[b]),p.round().tolist()))
o.sort(key=lambda t:-t[0]); print(len(o)); [print(*t) for t in o]
