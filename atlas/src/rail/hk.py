"""Official Hong Kong platforms (LandsD 3D indoor maps, data/derived/hk_station_levels.json) matched to the running tracks."""
import json,math,re,os,sys
import numpy as np
from scipy.optimize import linear_sum_assignment
sys.path.insert(0,'/home/user/prd-atlas/src/common')
from proj import ll2xy
F='/home/user/prd-atlas/data/derived/hk_station_levels.json'; RAIL=1.1
def dens(P,step=10.):
    P=np.asarray(P,float); s=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; t=np.linspace(0,s[-1],max(2,int(s[-1]/step)+1)); return np.c_[np.interp(t,s,P[:,0]),np.interp(t,s,P[:,1])]
def proj(P,q):
    """nearest point of polyline P to points q -> chainage, distance, point"""
    a=P[:-1];d=P[1:]-a; L2=np.maximum((d**2).sum(1),1e-9); s=np.r_[0,np.cumsum(np.sqrt((d**2).sum(1)))]; out=[]
    for p in np.atleast_2d(q):
        t=np.clip(((p-a)*d).sum(1)/L2,0,1); X=a+d*t[:,None]; e=np.hypot(*(X-p).T); i=int(np.argmin(e)); out.append((s[i]+t[i]*math.sqrt(L2[i]),e[i],*X[i]))
    return np.array(out)
def match(g_routes,N,ci,posfun,LNkeys):
    """-> list of dict(line,node,chain,j,z_rail,tce xy,edge xy,no,rev,d)"""
    H=json.load(open(F))['stations']; out=[];bad=[];extra=[]
    byname={}
    for i,a in enumerate(N):
        for nm in [a['zh']]+[q[0] for q in a['alt']]: byname.setdefault(nm,[]).append(i)
    for s in H:
        sx=np.array(ll2xy(s['lon'],s['lat'])); nodes=[i for i in byname.get(s['zh'],[]) if math.dist(N[i]['xy'],sx)<1500]
        pl={}
        for l in s['levels']:
            for p in l.get('platforms') or []:
                if p.get('track_centre_est'): pl.setdefault(p['line'],[]).append((l,p))
        for line,ps in pl.items():
            tr={}
            for r in g_routes:
                if r['line']!=line or r['status']!='O': continue
                n=len(r['nodes'])
                for run in r['runs']:
                    seq=r['nodes'][::-1] if run['rev'] else r['nodes']
                    for q,nd in enumerate(seq):
                        if nd not in nodes: continue
                        a=run['pick'].get(q)
                        if a is None or a not in run['path']: continue
                        k=run['path'].index(a); k0=max(k-1,0); e=(run['path'][k0],run['path'][k0+1])
                        c,i=ci[(min(e),max(e))]
                        later=[z for m in seq[q+1:] for z in [N[m]['en'].lower()]]
                        tr.setdefault(c,dict(c=c,a=a,node=nd,rev=run['rev'],later=set()))['later']|=set(later)
            T=list(tr.values())
            mk=lambda l,p,nd:dict(line=line,node=nd,z=l['z_msl']-RAIL,zp=l['z_msl'],tce=dens(np.c_[ll2xy(np.array(p['track_centre_est'])[:,0],np.array(p['track_centre_est'])[:,1])]),edge=np.c_[ll2xy(np.array(p['edge'])[:,0],np.array(p['edge'])[:,1])],no=p['no'],len=p['length_m'],lev=l['short'],slug=s['slug'],doors=p.get('n_doors'),span=p.get('door_span_m'),rev=None,zh=s['zh'])
            if not T: bad.append((s['zh'],line,'no track')); extra+=[mk(l,p,None) for l,p in ps]; continue
            zz=[l['z_msl'] for l,p in ps]; stack=max(zz)-min(zz)>2.5
            C=np.zeros((len(ps),len(T))); X=[]
            for i,(l,p) in enumerate(ps):
                q=np.array(p['track_centre_est']); q=dens(np.c_[ll2xy(q[:,0],q[:,1])]); X.append(q); m=re.search(r' to (.+)$',p.get('en') or '')
                for j,t in enumerate(T):
                    C[i,j]=proj(posfun(t['c'],t['a']),q[::3])[:,1].mean()
                    if m:
                        ds=[w.strip().lower() for w in re.split('/| and |,|or ',m.group(1))]
                        if not any(any(w and w in z for z in t['later']) for w in ds): C[i,j]+=14. if stack else 4.
            ri,rj=linear_sum_assignment(C)
            extra+=[mk(*ps[i],T[0]['node']) for i in range(len(ps)) if i not in set(ri.tolist())]
            for i,j in zip(ri,rj):
                l,p=ps[i]; t=T[j]; d=proj(posfun(t['c'],t['a']),X[i][::3])[:,1]
                if d.mean()>40: bad.append((s['zh'],line,p['no'],'%.0f m'%d.mean())); continue
                ed=np.array(p['edge']); out.append(dict(line=line,node=t['node'],chain=t['c'],a=t['a'],rev=t['rev'],z=l['z_msl']-RAIL,zp=l['z_msl'],tce=X[i],edge=np.c_[ll2xy(ed[:,0],ed[:,1])],no=p['no'],len=p['length_m'],d=float(d.mean()),dmax=float(d.max()),lev=l['short'],slug=s['slug'],doors=p.get('n_doors'),span=p.get('door_span_m')))
    return out,bad,extra
