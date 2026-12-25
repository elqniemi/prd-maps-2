"""Tunnel tracks drawn on top of each other. Where the two directions of a line share one mapped way (or touch at mapped points) in a tunnel outside Hong Kong, the second direction
gets a track of its own, so that the elevation step can put it on another level. geom.pkl -> geom.pkl (input kept as geom0.pkl); list in raw/rail/stack.json. Runs after geom.py."""
import pickle,json,collections,os,sys
import numpy as np, shapely
from overlap import layer
from graph import outline
R='/home/user/prd-atlas/data/raw/rail/'; NEW=9_000_000_000_000
hk=lambda x,y:12000<x<72000 and -90000<y<-42500 and y+42500<(x-39000)*.28+1500
E=lambda a,b:(a,b) if a<b else (b,a)
def main():
    g=pickle.load(open(R+'geom.pkl','rb'))
    if g.get('unstacked'): g=pickle.load(open(R+'geom0.pkl','rb'))
    else: pickle.dump(g,open(R+'geom0.pkl','wb'),4)
    ch=[list(c) for c in g['chains']]; pos=[np.asarray(p,float) for p in g['pos']]; ew=g['ew']; used=g['used']; WT=g['ways']; ci=g['ci']; kind=list(g['kind']); XY={}
    for c,p in zip(ch,pos):
        for n,q in zip(c,p): XY[n]=q
    nx=[NEW]; out=[]; tun=lambda e:(lambda t:layer(t)<0 or t.get('tunnel','no')!='no')(WT[ew[e]][2]); gone=set(); added=[]
    for rt in g['routes']:
        if len(rt['runs'])<2: continue
        a0,b0=rt['runs'][:2]; P0,P1=a0.get('path') or [],b0.get('path') or []
        if rt.get('shared',0)>.2: continue                                             # drawn as one way throughout: export.py puts the two tracks side by side
        if len(P0)<3 or len(P1)<3 or any(e not in ew for P in(P0,P1) for e in map(E,P,P[1:])): continue
        X0=np.array([XY[n] for n in P0]); X1=np.array([XY[n] for n in P1]); s=np.r_[0,np.cumsum(np.hypot(*np.diff(X1,axis=0).T))]; q=np.arange(0,s[-1],5.); X=np.c_[np.interp(q,s,X1[:,0]),np.interp(q,s,X1[:,1])]
        d=shapely.distance(shapely.linestrings(X0),shapely.points(X)); ei=np.clip(np.searchsorted(s,q,side='right')-1,0,len(P1)-2); tn=np.array([tun(E(P1[i],P1[i+1])) for i in range(len(P1)-1)])[ei]; k=(d<2.5)&tn; run=np.flatnonzero(np.diff(np.r_[0,k.astype(int),0])).reshape(-1,2).tolist(); m=[]
        for r in run:
            if m and (r[0]-m[-1][1])*5<=200 and d[m[-1][1]:r[0]].max()<9: m[-1][1]=r[1]
            else: m.append(r)
        S0=set(P0); E0=set(map(E,P0,P0[1:]))
        for i0,i1 in reversed(m):
            L=(i1-i0)*5; x=X[(i0+i1)//2]
            if L<100 or hk(*x): continue
            j0=max(int(np.searchsorted(s,q[i0]))-1,0); j1=min(int(np.searchsorted(s,q[min(i1,len(q)-1)])),len(P1)-1)
            if s[j0]<260 or s[-1]-s[j1]<260: continue                                  # tail track behind a terminus: really one track
            if not any(n in S0 for n in P1[j0:j1+1]): continue                          # already two separate tracks: heights only
            while j0>0 and P1[j0] in S0 and s[j1]-s[j0]<L+800: j0-=1                    # to the first point that belongs to this direction alone
            while j1<len(P1)-1 and P1[j1] in S0 and s[j1]-s[j0]<L+800: j1+=1
            seg=P1[j0:j1+1]
            if len(seg)<3: continue
            ids=[n if (n not in S0 or i in(0,len(seg)-1)) else None for i,n in enumerate(seg)]
            for i,n in enumerate(ids):
                if n is None: ids[i]=nx[0]; XY[nx[0]]=XY[seg[i]].copy(); nx[0]+=1
            new={}; share=0.
            # every run of any line that passes the whole section on this track moves with it
            hit=[]
            for r2 in g['routes']:
                for u in r2['runs']:
                    p=u.get('path') or []
                    if u is a0 or seg[1] not in p: continue
                    for sg,idn in((seg,ids),(seg[::-1],ids[::-1])):
                        if sg[0] in p:
                            i=p.index(sg[0])
                            if p[i:i+len(sg)]==sg and not(r2 is rt and u is a0): hit.append((r2,u,i,sg,idn)); break
            keep=set()
            for r2 in g['routes']:
                for u in r2['runs']:
                    if not any(u is h[1] for h in hit): keep|=set(map(E,u.get('path') or [],(u.get('path') or [])[1:]))
            for r2,u,i,sg,idn in hit:
                u['path'][i:i+len(sg)]=idn; mp={a:b for a,b in zip(sg,idn) if a!=b}; b_=set(range(i,i+len(sg)))
                st=[q_ for q_,n in u['pick'].items() if n in mp]
                for q_ in st: u['pick'][q_]=mp[u['pick'][q_]]
            lines={h[0]['line'] for h in hit}
            for a,b,a2,b2 in zip(seg,seg[1:],ids,ids[1:]):
                e,e2=E(a,b),E(a2,b2); l=float(np.hypot(*(XY[a]-XY[b])))
                if e in E0 or e in keep: share+=l; used[e]=set(used.get(e,set()))-(lines if e not in keep else set())
                if e!=e2: ew[e2]=ew[e]; used[e2]=set(lines)
                if e not in E0 and e not in keep: gone.add(e) if e!=e2 else None; new[e]=e2
            added.append(ids)
            la0=[layer(WT[ew[E(P0[i],P0[i+1])]][2]) for i in range(len(P0)-1) if np.hypot(*(X0[i]-x))<L/2+100]; la1=[layer(WT[ew[E(a,b)]][2]) for a,b in zip(seg,seg[1:])]
            out.append(dict(line=rt['line'],status=rt['status'],len=round(L),shared=round(share),xy=[round(float(v)) for v in x],layers_dir0=sorted(set(la0)),layers_dir1=sorted(set(la1)),lines=sorted(lines),nodes=len(ids),how='stacked'))
            if len(set(la0)|set(la1))==1 and share>.7*L:                                # one way for both, one layer, no crossing over: nothing speaks for two levels, so side by side
                Q=np.array([XY[n] for n in ids]); t=np.gradient(Q,axis=0); t/=np.maximum(np.hypot(*t.T),1e-6)[:,None]; nr=np.c_[-t[:,1],t[:,0]]; l0=shapely.linestrings(X0); sd=[]
                for n,i in((P1[max(j0-1,0)],0),(P1[min(j0+len(ids),len(P1)-1)],-1)):
                    x_=XY[n]; f=np.array(shapely.get_coordinates(shapely.line_interpolate_point(l0,shapely.line_locate_point(l0,shapely.points(x_))))[0]); sd.append(float(np.sign((x_-f)@nr[i])))
                sg_=sd[0] if sd[0] else (sd[1] or -1.); sl=np.r_[0,np.cumsum(np.hypot(*np.diff(Q,axis=0).T))]; w=4.4*np.clip(np.minimum(sl,sl[-1]-sl)/150.,0,1)
                new_=[i for i,n in enumerate(ids) if n>=NEW]
                for i in new_: XY[ids[i]]=Q[i]+sg_*w[i]*nr[i]
                out[-1]['how']='beside (estimated)'; out[-1]['sides']=sd
            P1=b0['path']; S0=set(P0)
    nb=0
    for e,w in ew.items():
        if outline(WT[w][2]) and not used.get(e): gone.add(e); nb+=1
    print('edges of platform and building outlines taken out',nb)
    # ----- chains: take the moved edges out, put the new tracks in and join them to what they continue
    on={e for ids in added for e in map(E,ids,ids[1:])}; C2=[];K2=[]
    for c,k in zip(ch,kind):
        cur=[c[0]]
        for a,b in zip(c,c[1:]):
            if E(a,b) in gone or E(a,b) in on:
                if len(cur)>1: C2.append(cur);K2.append(k)
                cur=[b]
            else: cur.append(b)
        if len(cur)>1: C2.append(cur);K2.append(k)
    first=len(C2)
    for ids in added: C2.append(list(ids)); K2.append(WT[ew[E(ids[0],ids[1])]][1])
    cnt=collections.Counter(n for c in C2 for n in(c[0],c[-1])); nodeall=collections.Counter(n for c in C2 for n in c)
    dead=set()
    for i in range(first,len(C2)):
        for side in(0,1):
            n=C2[i][0] if side==0 else C2[i][-1]; o=[j for j in range(len(C2)) if j!=i and j not in dead and n in(C2[j][0],C2[j][-1])]
            if len(o)!=1 or nodeall[n]!=2: continue
            j=o[0]; q=C2[j] if C2[j][-1]==n else C2[j][::-1]                             # q ends at n
            C2[i]=(q+C2[i][1:]) if side==0 else (C2[i]+q[::-1][1:]); dead.add(j)
    ch=[c for i,c in enumerate(C2) if i not in dead]; kind=[k for i,k in enumerate(K2) if i not in dead]
    g['chains']=ch; g['kind']=kind; g['pos']=[np.array([XY[n] for n in c]) for c in ch]; ci.clear()
    for c,x in enumerate(ch):
        for i,(a,b) in enumerate(zip(x,x[1:])): ci[E(a,b)]=(c,i)
    bad=[(r['line'],E(a,b)) for r in g['routes'] for u in r['runs'] for a,b in zip(u.get('path') or [],(u.get('path') or [])[1:]) if E(a,b) not in ci]
    g['unstacked']=True; pickle.dump(g,open(R+'geom.pkl','wb'),4); json.dump(out,open(R+'stack.json','w'),ensure_ascii=False)
    print('sections with a track of their own for the second direction:',len(out)); [print('  ',o) for o in sorted(out,key=lambda o:-o['len'])]; print('chains',len(ch),'route edges without a chain',len(bad),bad[:5],'closed jumps before',sum(len(u.get('jumps',[])) for r in g['routes'] for u in r['runs']))
if __name__=='__main__': main()
