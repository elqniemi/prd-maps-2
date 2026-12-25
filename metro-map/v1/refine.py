import sys,json,time; sys.path.insert(0,sys.argv[1]); from layout import *; from net import L
l=json.load(open(sys.argv[2]+'/lay.json')); P=np.array(l['P']);P0=np.array(l['P0']);U=list(l['U']);V=list(l['V']);lab=list(l['lab']);lines=l['lines']; n=l['net']; real=n['real']; full=n['full']
tb=[]  # not needed
def bendcost(a,b): 
    d=(a-b)%8; return [0,1,3,9,20][min(d,8-d)]
for stage in range(2):
    E=len(U); d=P[np.array(V)]-P[np.array(U)]; off=np.array([abs(d[e]@np.array([-D8[lab[e]][1],D8[lab[e]][0]])) for e in range(E)])
    ei={(min(u,v),max(u,v)):e for e,(u,v) in enumerate(zip(U,V))}
    nb={}
    for q in full:
        for a,b,c in zip(q,q[1:],q[2:]):
            if a==c: continue
            i,j=ei[min(a,b),max(a,b)],ei[min(b,c),max(b,c)]
            nb.setdefault((i,b),set()).add(j); nb.setdefault((j,b),set()).add(i)
    split={}; newP=[]; 
    for e in range(E):
        if off[e]<=.45 or lines[e]==['link']: continue
        u,v=U[e],V[e]; ang=np.degrees(np.arctan2(d[e][1],d[e][0]))%360; k=int(ang//45)%8; k2=(k+1)%8
        ab=np.linalg.solve(np.c_[D8[k],D8[k2]],d[e])
        if min(ab)<.7: lab[e]=k if ab[0]>ab[1] else k2; continue
        best=None
        for f,s,m in((k,k2,ab[0]),(k2,k,ab[1])):
            c=sum(bendcost(f,(lab[j] if V[j]==u else (lab[j]+4)%8)) for j in nb.get((e,u),()))+sum(bendcost(s,(lab[j] if U[j]==v else (lab[j]+4)%8)) for j in nb.get((e,v),()))
            if best is None or c<best[0]: best=(c,f,s,m)
        _,f,s,m=best; w=len(P)+len(newP); newP.append(P[u]+m*D8[f]); split[min(u,v),max(u,v)]=(e,w,u,v,f,s)
    print('stage',stage,'split',len(split),flush=True)
    if split:
        P0=np.r_[P0,np.array(newP)]; P=np.r_[P,np.array(newP)]
        for e,w,u,v,f,s in split.values():
            V[e]=w; lab[e]=f; U.append(w);V.append(v);lab.append(s);lines.append(lines[e])
        nf=[]
        for q in full:
            r=[q[0]]
            for a,b in zip(q,q[1:]):
                t=split.get((min(a,b),max(a,b))); r+=([t[1]] if t else [])+[b]
            nf.append(r)
        full=nf
    UU,VV,la=np.array(U),np.array(V),np.array(lab); E=len(U)
    isb=(UU>=real)|(VV>=real); lrt=np.array([set(x)<={'LR','link'} for x in lines]); link=np.array([x==['link'] for x in lines]); hs=np.array([all(L[x]['cls']=='hsr' if x in L else False for x in x) for x in lines])
    H,Ve=la%4==0,la%4==2; Lm=np.where(H,10.5,np.where(Ve,7.,8.)); Lm=np.where(lrt,Lm*.72,Lm); Lm=np.where(isb,.8,Lm); Lm=np.where(link,5.,Lm)
    ln=np.hypot(*(P[VV]-P[UU]).T); teth=np.ones(len(P)); teth[real:]=.02
    t=time.time()
    P,off=solve_layout(P0,UU,VV,la,Lm,np.where(isb,np.maximum(ln,1),np.maximum(ln,Lm)),teth,4.6,rounds=4,frame=(16.,1173.,16.,825.),soft=hs,P_start=P,ref=P.copy(),log=lambda s:None,W=dict(oct=[100.,150.,200.][stage],min=float(sys.argv[4]),sep=float(sys.argv[5]),len=.25,pos=.06))
    ln=np.hypot(*(P[VV]-P[UU]).T); bad=(off>.35)&~link; print(f'bad={bad.sum()} off>1: {((off>1)&~link).sum()} short={((ln<Lm*.8)&~isb).sum()} vshort={((ln<4)&~isb&~link).sum()} t={time.time()-t:.0f}',flush=True)
SP={}
for rd in range(4):
    pr=[(a,b) for a,b in cKDTree(P[:real]).query_pairs(4.4) if (min(a,b),max(a,b)) not in {(min(u,v),max(u,v)) for u,v in n['links']}]
    new=[t for t in pr if t not in SP]
    if not new and rd: break
    for a,b in new:
        q=P[a]-P[b]; q=q+(P0[a]-P0[b])*.15; k=int(np.argmax(D8@q)); SP[a,b]=k
    P,off=solve_layout(P0,UU,VV,la,Lm,np.where(isb,np.maximum(ln,1),np.maximum(ln,Lm)),teth,4.4,rounds=2,frame=(16.,1173.,16.,825.),soft=hs,P_start=P,ref=P.copy(),log=lambda s:None,seps={((a,),(b,)):(D8[k],4.7,80.) for (a,b),k in SP.items()},W=dict(oct=200.,min=30.,sep=8.,len=.25,pos=.06))
    print('pairs',len(pr),'off',(off>.35).sum(),[(n['nodes'][a]['zh'],n['nodes'][b]['zh']) for a,b in new][:12],flush=True)
l.update(P=P.tolist(),P0=P0.tolist(),U=UU.tolist(),V=VV.tolist(),lab=la.tolist(),lines=lines,off=off.tolist()); l['net']['full']=full
import os; os.makedirs(sys.argv[3],exist_ok=True); json.dump(l,open(sys.argv[3]+'/lay.json','w'),ensure_ascii=False)
