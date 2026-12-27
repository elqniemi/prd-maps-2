"""Depth order of lines at single interchanges after mapped platform storeys, without a full rebuild. Changes heights only, in the station and on the way to the next ones.
The tracks of the named lines take the level of their storey (rule of anchors.py: 2 + 6.9 n metres below ground) over the platforms and come back to their old height before the next station:
smooth curve, gradient limit, clearance to every crossing track; other tracks stay unless the entry frees them. Usage: levelfix.py <in dir> <out dir> [station ...]; report -> data/raw/rail/levelfix.json"""
import sys,json,collections,datetime
import numpy as np, scipy.sparse as sp, shapely
from scipy.sparse.linalg import spsolve
from reground_main import Blocks,F,R,D,hongkong
import zsolve as Z
# station: line -> underground storey; free = lines that may give way at crossings; q = height class of the result (1 mapped, 2 rule)
FIX={
 '公园前':dict(level=dict(GZ1=2,GZ2=3),q=1,src='OSM platforms: line 1 level -2 (w513645754 to w513645757), line 2 level -3 (w511126135 to w511126138)'),
 '文化公园':dict(level=dict(GZ6=3,GZ8=4),q=1,src='OSM platforms: line 6 level -3 (w496390310, w496390311), line 8 level -4 (w749179354, w749179355)'),
 '彩虹桥':dict(level=dict(GZ8=3,GZ11=2,GZ13=2),free=['FB'],how=dict(GZ11='OSM platform layer',GZ13='OSM platform layer'),q=1,src='OSM platforms: line 8 level -3 (w825372278, w825372280 to w825372282), lines 11 and 13 layer -2 (w850862158, w850862159, w850862163, w850862164); Wikipedia, read through a search: lines 11 and 13 one level above line 8'),
 '嘉禾望岗':dict(level=dict(GZ14=3),how=dict(GZ14='OSM track layer and text'),q=2,src='OSM: track layer of line 14 is -2, of lines 2 and 3 -1; Wikipedia, read through a search: line 14 one level below lines 2 and 3. The mapped platform level (-2, w585179498, w585179499) says otherwise'),
}
GR=.034; CL=6.; HALF=12.
def solve(J,V,PV,PA,name,rule,gnd,log):
    PH=J['phys']; st=next(q for q in J['stations'] if q['zh']==name); c=np.array(st['xy']); own=set(rule['level'])|set(rule.get('free',())); g0=st['ground']
    I=[i for i,o in enumerate(PH) if (np.hypot(*(PV[o['v0']:o['v0']+o['nv'],:2]-c).T)<2600).any()]; no={}; first={}
    for i in I:
        o=PH[i]
        for v in range(o['v0'],o['v0']+o['nv']): no[v]=v
        for e,v in zip(o.get('ends') or (f'{i}a',f'{i}b'),(o['v0'],o['v0']+o['nv']-1)): no[v]=first.setdefault(e,v)
    seg=[]
    for i in I:
        o=PH[i]
        for v in range(o['v0'],o['v0']+o['nv']-1): seg.append((v,v+1,i))
    # stops of all stations nearby: the platforms of other stations do not move
    plat=collections.defaultdict(list)
    for q in J['stations']:
        for l in q['lines']:
            for t in l.get('stops',()):
                if np.hypot(*(np.array(t['xy'])-c))<3500: plat[q['zh']].append((l['line'],t['xy'],max([p.get('length') or 0 for p in l.get('platforms',())]+[120.])))
    P=PV[:,:2].astype(float); L_=lambda i:set(PH[i]['lines'])
    # movable: tunnel tracks of these lines, and tracks without a line that hang on them
    adj=collections.defaultdict(list)
    for a,b,i in seg: adj[no[a]].append((no[b],i,a)); adj[no[b]].append((no[a],i,a))
    fixed=set()
    for zh,L in plat.items():
        if zh==name: continue
        for ln,xy,le in L:
            for i in I:
                if ln in L_(i):
                    o=PH[i]; k=np.flatnonzero(np.hypot(*(P[o['v0']:o['v0']+o['nv']]-np.array(xy)).T)<le/2+20); fixed|={no[o['v0']+int(j)] for j in k}
    ok=lambda a,i:PA[a,0]==1 and (L_(i)&own or (not L_(i) and PH[i]['kind']!='main'))
    for a,b,i in seg:
        if not ok(a,i): fixed|={no[a],no[b]}
        if np.hypot(*(P[a]-c))>2400: fixed|={no[a],no[b]}
    tgt={}
    for ln,xy,le in plat[name]:
        if ln not in rule['level']: continue
        z=g0-(2.+6.9*rule['level'][ln])
        for i in I:
            if ln in L_(i) or not L_(i):
                o=PH[i]; W=P[o['v0']:o['v0']+o['nv']]; d=np.hypot(*(W-np.array(xy)).T)
                if d.min()>(3 if L_(i) else 30): continue
                for j in np.flatnonzero(d<le/2+HALF):
                    v=no[o['v0']+int(j)]
                    if L_(i) or any(ln in L_(k) for _,k,_ in adj[v]): tgt[v]=z
    mov=set(tgt); todo=list(tgt)
    while todo:
        v=todo.pop()
        for w,i,a in adj[v]:
            if w not in mov and w not in fixed and ok(a,i): mov.add(w); todo.append(w)
    if rule.get('free'):
        for a,b,i in seg:
            if L_(i)&set(rule['free']) and ok(a,i): mov|={no[a],no[b]}-fixed
    mov-=fixed-set(tgt); ID={v:k for k,v in enumerate(sorted(mov))}; n=len(ID); z0=np.array([float(PV[v,2]) for v in sorted(mov)]); zf=lambda v:float(PV[v,2])
    # energy in the change d = z - z0: slope and curvature along the track, weakly towards zero
    I_=[];J_=[];X_=[]; b=np.zeros(n)
    def quad(vs,co,w):
        k=[(ID[v],q) for v,q in zip(vs,co) if v in ID]
        for a,p in k:
            for e,q in k: I_.append(a);J_.append(e);X_.append(w*p*q)
    for a,bb,i in seg:
        a,bb=no[a],no[bb]
        if a in ID or bb in ID: l=max(np.hypot(*(P[a]-P[bb])),1.); quad((a,bb),(1/l,-1/l),300.*l); a in ID and quad((a,),(1,),.0004*l)
    for v in mov:                                                 # curvature over the straightest continuation
        q=adj[v]
        for x in range(len(q)):
            for y in range(x+1,len(q)):
                u,w=P[q[x][0]]-P[v],P[q[y][0]]-P[v]; h,k=np.hypot(*u),np.hypot(*w)
                if h<.5 or k<.5 or u@w/(h*k)>-.9: continue
                f=2/(h+k); quad((q[x][0],v,q[y][0]),(f/h,-f/h-f/k,f/k),2.5e6*(h+k)/2/4)
    for v,z in tgt.items(): I_.append(ID[v]);J_.append(ID[v]);X_.append(1e5); b[ID[v]]+=1e5*(z-z0[ID[v]])
    H=sp.csc_matrix((X_,(I_,J_)),shape=(n,n))
    # inequalities on z: gradient and crossings
    A=[];rhs=[];wt=[];kind=[]
    def ineq(cs,r,w,k):                                           # sum co z <= r
        row={}
        for v,q in cs:
            if v in ID: row[ID[v]]=row.get(ID[v],0)+q; r-=q*z0[ID[v]]
            else: r-=q*zf(v)
        if row: A.append(row);rhs.append(r);wt.append(w);kind.append(k)
    for a,bb,i in seg:
        a,bb=no[a],no[bb]; l=max(np.hypot(*(P[a]-P[bb])),3.)
        if a in ID or bb in ID: lim=max(GR*l,abs(zf(a)-zf(bb))+.0005*l); ineq([(a,1),(bb,-1)],lim,3e3/max(l/20,.3),'gradient'); ineq([(a,-1),(bb,1)],lim,3e3/max(l/20,.3),'gradient')
    G=[shapely.LineString(P[[a,bb]]) for a,bb,_ in seg]; T=shapely.STRtree(G); qa,qb=T.query(G,predicate='crosses'); cr=[]
    lev=lambda i:next((rule['level'][l] for l in PH[i]['lines'] if l in rule['level']),None)
    for u,w in zip(qa,qb):
        if u>=w: continue
        (a,a2,i),(e,e2,j)=seg[u],seg[w]
        if not {no[a],no[a2],no[e],no[e2]}&mov or {no[a],no[a2]}&{no[e],no[e2]} or (L_(i)&L_(j)) or not(L_(i) and L_(j)): continue
        p=shapely.intersection(G[u],G[w]); f=G[u].project(p)/max(G[u].length,1e-6); h=G[w].project(p)/max(G[w].length,1e-6); z1=zf(a)*(1-f)+zf(a2)*f; z2=zf(e)*(1-h)+zf(e2)*h; up=z1>z2
        if lev(i) and lev(j) and lev(i)!=lev(j) and np.hypot(p.x-c[0],p.y-c[1])<400: up=lev(i)<lev(j)
        s=1 if up else -1; need=min(CL,abs(z1-z2)) if up==(z1>z2) else CL; ineq([(no[a],-s*(1-f)),(no[a2],-s*f),(no[e],s*(1-h)),(no[e2],s*h)],-need,2e3,'crossing'); cr.append((a,a2,f,e,e2,h,i,j,s,z1-z2,p))
    k=[list(r) for r in A]; M=sp.csr_matrix((np.concatenate([[r[q] for q in r] for r in A]),(np.repeat(np.arange(len(A)),[len(r) for r in A]),np.concatenate(k))),shape=(len(A),n)); rhs=np.array(rhs); wt=np.array(wt); kind=np.array(kind); d=spsolve((H+sp.eye(n)*1e-9).tocsc(),b).ravel()
    for it in range(200):
        r=M@d-rhs; act=r>-1e-9; q=M[act]; W=sp.diags(wt[act]); d2=spsolve((H+q.T@W@q+sp.eye(n)*1e-9).tocsc(),b+q.T@(wt[act]*rhs[act])).ravel(); st_=np.abs(d2-d).max(); d=d+(d2-d)*(1. if it<20 else .5)
        if st_<1e-4: break
    r=M@d-rhs; new={v:z0[k]+d[k] for v,k in ID.items()}; out=dict(station=name,source=rule['src'],levels=rule['level'],iterations=it+1,worst_gradient_excess=round(float(r[kind=='gradient'].max()),3),crossings=len(cr),clearance_missing=round(float(max(r[kind=='crossing'].max(),0)) if (kind=='crossing').any() else 0.,2))
    delta=np.zeros(len(PV))
    for i in I:
        o=PH[i]
        for v in range(o['v0'],o['v0']+o['nv']):
            if no[v] in ID: delta[v]=new[no[v]]-zf(no[v])
    m=np.abs(delta)>.02; out.update(points=int(m.sum()),from_m=round(float(delta.min()),2),to_m=round(float(delta.max()),2),reach_m=round(float(np.hypot(*(P[m]-c).T).max())),least_cover_raised_tracks=[round(float((gnd(P[u,0],P[u,1])-PV[u,2]-f*delta[u]).min()),1) for u in(delta>.02,) if u.any() for f in(0,1)]); X=[]
    at=lambda a,a2,f:(PV[a,2]+delta[a])*(1-f)+(PV[a2,2]+delta[a2])*f
    for a,a2,f,e,e2,h,i,j,s,old,p in cr: X.append((round(float(np.hypot(p.x-c[0],p.y-c[1]))),','.join(PH[i]['lines']),','.join(PH[j]['lines']),round(float(old),1),round(float(at(a,a2,f)-at(e,e2,h)),1)))
    out['crossing_list']=sorted(X); log.append(out); return delta
def main(I,O,names):
    from scipy.spatial import cKDTree
    J=json.load(open(I+'/rail.json')); V,A,PV,PA=[np.load(I+'/'+f) for f in F]; Z._HK['hk']=Blocks(D+'dem_hk5.tif'); dem,lc=Blocks(D+'dem_30.tif'),Blocks(D+'landcover_10.tif'); gnd=lambda x,y:Z.ground(x,y,dem,lc)[1]; log=[]; tot=np.zeros(len(PV)); PV0=PV.copy()
    for s in names or FIX: d=solve(J,V,PV,PA,s,FIX[s],gnd,log); PV[:,2]+=d.astype('f4'); tot+=d
    k=np.flatnonzero(np.abs(tot)>.02); lo,hi=PV0[k,:2].min(0)-5,PV0[k,:2].max(0)+5; w=np.flatnonzero(((V[:,:2]>=lo)&(V[:,:2]<=hi)).all(1)); T=cKDTree(PV0[:,:3]); dq,iq=T.query(V[w,:3]); t=np.abs(tot[iq])>.02; t&=dq<3; far=t&(dq>.05); print('line points',int(t.sum()),'not on a physical point',int(far.sum()),'at most',round(float(dq[t].max()),2),'m'); V[w[t],2]+=tot[iq[t]].astype('f4')
    PT=cKDTree(PV0[:,:2]); k=np.arange(len(PV0)); ch=[]           # stations: stops, platforms, look-ahead points; the nearest track at the height of the stop counts
    for q in J['stations']:
        for l in q['lines']:
            dl=[]
            for t in l.get('stops',[]):
                h,i=PT.query(t['xy'],k=16); i=[u for g_,u in zip(h,i) if g_<12 and abs(PV0[k[u],2]-t['z'])<.7]
                if i: e=float(tot[k[i[0]]]); t['z']=round(t['z']+e,2); dl.append(e)
            for t in l.get('leaving',[]):
                a=t.get('ahead')
                if a:
                    h,i=PT.query(a[:2],k=16); i=[u for g_,u in zip(h,i) if g_<12 and abs(PV0[k[u],2]-a[2])<.7]
                    if i: a[2]=round(a[2]+float(tot[k[i[0]]]),2)
            if dl and np.abs(dl).max()>.02:
                e=float(np.mean(dl)); l['z_rail']=round(l['z_rail']+e,2); l['depth']=round(q['ground']-l['z_rail'],2)
                for p in l.get('platforms',[]): p['z']=round(p['z']+e,2) if p.get('z') is not None else None
                if q['zh'] in FIX and l['line'] in FIX[q['zh']]['level']: l['qz']=FIX[q['zh']]['q']; l['z_src']=FIX[q['zh']].get('how',{}).get(l['line'],'OSM platform level')
                ch.append((q['zh'],l['line'],l['z_rail'],l['depth'],round(e,2)))
    hk=hongkong(PV[:,0],PV[:,1]); assert np.array_equal(PV[hk],PV0[hk]); J['meta']['levelfix']=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ')
    for f,B in zip(F,(V,A,PV,PA)): np.save(O+'/'+f,B)
    json.dump(J,open(O+'/rail.json','w'),ensure_ascii=False,separators=(',',':')); json.dump(dict(places=log,stations=ch),open(R+'levelfix.json','w'),indent=1,ensure_ascii=False)
    for o in log: print({k:v for k,v in o.items() if k not in('crossing_list','source')}); print('   ',o['crossing_list'])
    print(*ch,sep='\n')
if __name__=='__main__': main(sys.argv[1],sys.argv[2],sys.argv[3:])
