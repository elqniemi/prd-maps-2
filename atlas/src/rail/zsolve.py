"""Elevation of the rail (top of rail, m msl) for every node of the physical graph: soft-constrained least squares,
semi-smooth Newton. Inputs geom.pkl, dem, anchors.pkl (station anchors). -> raw/rail/z.pkl"""
import gc,json,pickle,math,sys,collections,time,os
import numpy as np, scipy.sparse as sp, rasterio
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree
import shapely
from scipy.ndimage import minimum_filter1d,gaussian_filter1d,binary_closing,binary_dilation
from linecfg import *
from depths import DEEP
R='/home/user/prd-atlas/data/raw/rail/'; D='/home/user/prd-atlas/data/derived/'
S_,T_,B_,E_=0,1,2,3                                                       # surface tunnel bridge/viaduct embankment|cutting
EXPRESS={'GZ18','GZ22','GH','GZ18S'}        # 160 km/h metro lines mapped as rail: own gradient class, 3 % (assumed), solved with 2.8 %
GRADE={'subway':.034,'rail':.022,'light_rail':.055,'tram':.07,'monorail':.06,'funicular':.55}
class Raster:
    def __init__(s,f,win=None):
        with rasterio.open(os.path.join(D,f)) as d: s.a=d.read(1); s.t=d.transform; s.nd=d.nodata
    def __call__(s,x,y,dx=0,dy=0):
        c=np.clip(((np.asarray(x)+dx-s.t.c)/s.t.a).astype(int),0,s.a.shape[1]-1); r=np.clip(((np.asarray(y)+dy-s.t.f)/s.t.e).astype(int),0,s.a.shape[0]-1); return s.a[r,c]
def ground(x,y,dem,lc):
    """bare-earth level cleaned of building bias; second value = river/sea bed"""
    x=np.asarray(x,float);y=np.asarray(y,float); g0=dem(x,y).astype(float); st=np.stack([dem(x,y,i*45,j*45) for i in(-2,-1,0,1,2) for j in(-2,-1,0,1,2)]).astype(float)
    sprd=np.percentile(st,85,axis=0)-np.percentile(st,15,axis=0); lo=np.percentile(st,20,axis=0); built=lc(x,y)==6
    g=g0; w=lc(x,y)==1; bed=np.where(w&(g0<4),np.minimum(g0,-7.),np.where(w,g0-5,g)); g=np.where(w&(g0<4),0.,g); wt=w&(g0<4)
    if os.path.exists(D+'dem_hk5.tif'):                                    # Hong Kong: 5 m bare ground without decks, buildings, podiums (see docs/hktwin.md)
        if 'hk' not in _HK: _HK['hk']=Raster('dem_hk5.tif')
        h=_HK['hk']; b=h.t; inn=(x>b.c)&(x<b.c+b.a*h.a.shape[1])&(y<b.f)&(y>b.f+b.e*h.a.shape[0]); v=np.where(inn,h(x,y),np.nan).astype(float)
        if h.nd is not None: v[v==h.nd]=np.nan
        ok=np.isfinite(v)&(v>-60)&(v<1000)&~wt; g=np.where(ok,v,g); bed=np.where(ok&~w,v,bed)
    return g,bed,wt
_HK={}
def low_ground(x,y,g,dem,lc,step,n):
    """bare ground under decks that the terrain model still contains: plane through the low points of the surroundings (asymmetric
    least squares, water left out), so a real hillside keeps its slope while a deck or a building on flat land disappears"""
    out=np.empty(len(x)); o=np.arange(-n,n+1)*step; ox,oy=[a.ravel() for a in np.meshgrid(o,o)]; F=np.c_[np.ones(len(ox)),ox/step/n,oy/step/n]; FF=np.einsum('ki,kj->kij',F,F).reshape(len(ox),9)
    for a in range(0,len(x),20000):
        X=x[a:a+20000,None]+ox;Y=y[a:a+20000,None]+oy; v=dem(X,Y).astype(float); ok=(lc(X,Y)!=1)&np.isfinite(v)&(v>-50); few=ok.sum(1)<12; ok[few]=True; v=np.where(np.isfinite(v),v,0.); w=ok*1.
        for it in range(7):
            M=(w@FF).reshape(-1,3,3)+np.eye(3)*np.array([1e-6,.6,.6]); c=np.linalg.solve(M,((w*v)@F)[...,None])[...,0]; r=v-c@F.T; w=ok*np.where(r>.4,.03,1.)
        lo=np.where(ok,v,np.inf).min(1); out[a:a+20000]=np.where(few,g[a:a+20000],np.maximum(c[:,0],lo))
    return np.minimum(g,out+.3)
def structure(st,k,t,layer):
    if t.get('est') and not t.get('_keep'): 
        return T_ if t.get('_line') in('MOS','MOW') else {'subway':T_,'rail':B_,'light_rail':S_,'tram':S_}.get(k,S_)
    if t.get('tunnel') in('yes','covered','culvert','building_passage') and not(t.get('tunnel')=='building_passage' and layer>=0): return T_
    if t.get('bridge') and t['bridge']!='no': return B_
    if layer<0: return T_
    if layer>0 and (st!='O' or k in('subway','light_rail','monorail')): return B_
    if t.get('embankment') in('yes','both') or t.get('cutting') in('yes','both'): return E_
    if k=='monorail': return B_
    if st!='O' and k in('subway','yes','railway'): return T_
    if st!='O' and k=='rail' and t.get('highspeed')=='yes': return B_
    return S_
def main():
    t0=time.time(); g=pickle.load(open(R+'geom.pkl','rb')); from overlap import stacked,GAP; STK=stacked(g); WT=g['ways'];chains=g['chains'];pos=g['pos'];ew=g['ew'];used=g['used']
    anch=pickle.load(open(R+'anchors.pkl','rb'))
    dem=Raster('dem_30.tif'); lc=Raster('landcover_10.tif')
    cnt=collections.Counter(a for ch in chains for a in ch)
    var={}; rows=[]      # variable per control node
    CH=[]                # per chain: arrays
    waytab={}
    for w,(st,k,t) in WT.items():
        try: la=int(float(t.get('layer','0').split(';')[0]))
        except: la=0
        waytab[w]=(structure(st,k,t,la),la,k,st,1 if t.get('est') else 0,t.get('service',''),t.get('highspeed')=='yes' or 'hsr' in t.get('_c',''))
    allx=np.concatenate([p[:,0] for p in pos]);ally=np.concatenate([p[:,1] for p in pos]); G0,BED,WAT=ground(allx,ally,dem,lc); o=0
    # node on a deck (2) or at grade (1)?
    fl=[]
    for ch in chains:
        e=np.array([waytab[ew[(min(a,b),max(a,b))]][0] for a,b in zip(ch,ch[1:])]); l_=np.r_[e[0],e]; r_=np.r_[e,e[-1]]; fl.append(np.where((l_==B_)|(r_==B_),2,np.where((l_==T_)&(r_==T_),0,1)))
    fl=np.concatenate(fl); hk_=(allx>12000)&(allx<72000)&(ally<-42500)&(ally>-90000)&(ally+42500<(allx-39000)*.28+1500)     # Hong Kong has bare ground
    i=np.where(~hk_&(fl==2)&~WAT)[0]; low=low_ground(allx[i],ally[i],G0[i],dem,lc,30.,3); dg=G0[i]-low; k_=dg>3; i,low=i[k_],low[k_]; G0[i]=low; BED[i]=np.minimum(BED[i],low); print('  ground lowered under decks: nodes',len(i),'median %.1f p95 %.1f m'%(np.median(dg),np.percentile(dg,95)))
    del dem,lc,allx,ally,fl; _HK.clear(); g.pop('xy',None); g.pop('adjn',None); g.pop('routes',None); gc.collect()
    nv=0
    for c,ch in enumerate(chains):
        n=len(ch); P=pos[c]; s=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; e=[waytab[ew[(min(a,b),max(a,b))]] for a,b in zip(ch,ch[1:])]
        stc=np.array([q[0] for q in e]);la=np.array([q[1] for q in e])
        isl=np.array([(min(a,b),max(a,b)) in used for a,b in zip(ch,ch[1:])])
        gg=G0[o:o+n];bb=BED[o:o+n];ww=WAT[o:o+n];o+=n
        # untagged future alignments drawn as viaduct: where the terrain stands above any plausible deck they are tunnels
        soft=np.array([bool((WT[ew[(min(a,b),max(a,b))]][0]!='O' or WT[ew[(min(a,b),max(a,b))]][2].get('est')) and not WT[ew[(min(a,b),max(a,b))]][2].get('bridge')) for a,b in zip(ch,ch[1:])])
        if soft.any() and s[-1]>300:
            gx=np.arange(0,s[-1]+50,50.); gz=np.interp(gx,s,gg); lo_=minimum_filter1d(gz,61,mode='nearest'); deck=gaussian_filter1d(lo_,20,mode='nearest')+14; hill=binary_closing(np.pad(gz>deck+9,8),np.ones(9))[8:-8]; hill=binary_dilation(hill,np.ones(5)); he=np.interp((s[:-1]+s[1:])/2,gx,hill.astype(float))>.5
            stc[soft&he&(stc==B_)]=T_
        for j in range(n-1):      # Pearl River mouth tunnel of the Shenzhen-Jiangmen line (published length 13.69 km)
            if 'HSJ' in used.get((min(ch[j],ch[j+1]),max(ch[j],ch[j+1])),()) and -5800<P[j,0]<7300: stc[j]=T_
        lo=np.array([q[1]<0 and WT[ew[(min(a,b),max(a,b))]][2].get('tunnel','no')=='no' and WT[ew[(min(a,b),max(a,b))]][0]=='O' for q,a,b in zip(e,ch,ch[1:])])&(stc==T_)      # layer -1 without a tunnel tag: passes under a road at grade
        if lo.any():
            for i0,i1 in np.flatnonzero(np.diff(np.r_[0,(stc==T_).astype(int),0])).reshape(-1,2):
                if lo[i0:i1].all() and i0>0 and i1<n-1 and (s[i1]-s[i0]<120 or all(WT[ew[(min(ch[j],ch[j+1]),max(ch[j],ch[j+1]))]][2].get('covered')=='yes' for j in range(i0,i1))): stc[i0:i1]=S_
        ctl=[0]
        for i in range(1,n-1):
            br=cnt[ch[i]]>1 or stc[i]!=stc[i-1] or ch[i] in anch['node']
            if br or s[i]-s[ctl[-1]]>=42: ctl.append(i)
        ctl.append(n-1); ids=[]
        for i in ctl:
            a=ch[i]
            if a not in var: var[a]=nv; nv+=1
            ids.append(var[a])
        CH.append(dict(s=s,stc=stc,la=la,g=gg,bed=bb,wat=ww,ctl=np.array(ctl),ids=np.array(ids),k=e[0][2],est=np.array([q[4] for q in e]),serv=e[len(e)//2][5],hs=sum(q[6] for q in e)*2>len(e),isl=isl))
    print(nv,'z variables',round(time.time()-t0,1))
    # ----- quadratic form
    I=[];J=[];V=[];b=np.zeros(nv); d0=np.zeros(nv); cI=[];cJ=[];cV=[];cc=[];cw=[]; nc=[0]
    def quad(ix,co,w):           # w*(sum co z)^2
        for p in range(len(ix)):
            for q in range(len(ix)): I.append(ix[p]);J.append(ix[q]);V.append(w*co[p]*co[q])
    def targ(i,z,w): np.add.at(d0,i,w); np.add.at(b,i,w*z)
    def ineq(ix,co,rhs,w):       # sum co z <= rhs   (arrays [m,k])
        m=len(rhs); r=np.arange(nc[0],nc[0]+m); nc[0]+=m
        for p in range(len(ix)): cI.append(r);cJ.append(np.broadcast_to(ix[p],m));cV.append(np.broadcast_to(co[p],m).astype(float))
        cc.append(np.asarray(rhs,float)); cw.append(np.broadcast_to(w,m).astype(float))
    GR=[]; RV={'subway':1500.,'rail':4000.,'light_rail':700.,'monorail':700.,'tram':500.}
    RIV={}
    for c,j,h in anch.get('river',()): RIV.setdefault(c,np.full(len(CH[c]['s']),np.nan))[j]=h
    SAG=anch['sag']; nodeinfo={}; LIN={}                   # LIN: per chain vertex the straight line between known levels; inf = known levels but a tunnel in between
    for C_,z_,ref in sorted(anch.get('span',()),key=lambda q:not q[2]):       # reference heights first, straight spans fill the gaps and rule on viaducts
        ok=(C_[:,0]>=0)&np.isfinite(z_); st_=np.array([CH[c]['stc'][min(j,len(CH[c]['stc'])-1)] if c>=0 else S_ for c,j in C_]); el=not ref and np.isin(st_,(B_,)).mean()>.7
        for (c,j),v in zip(C_[ok],z_[ok]):
            l_=LIN.setdefault(int(c),np.full(len(CH[c]['s']),np.nan))
            if ref or el or np.isnan(l_[j]): l_[j]=v
    LNODE={n_ for e_,u_ in used.items() if u_ for n_ in e_}   # points on a line; service tracks must not pull the line down at the switch
    DKN={}                                                    # inside the girder of a double-deck bridge
    for c,j,h in anch.get('decknode',()): LIN.setdefault(c,np.full(len(CH[c]['s']),np.nan))[j]=h; DKN.setdefault(c,np.zeros(len(CH[c]['s']),bool))[j]=True
    BED={}                                                    # trackbed of the official 3D city model (Hong Kong)
    for c,j,h in anch.get('bednode',()): LIN.setdefault(c,np.full(len(CH[c]['s']),np.nan))[j]=h; BED.setdefault(c,np.zeros(len(CH[c]['s']),bool))[j]=True
    for c,(ch,q) in enumerate(zip(chains,CH)):
        s,ctl,ids=q['s'],q['ctl'],q['ids']; sc=s[ctl]; h=np.diff(sc); k=q['k']; m=len(ctl)
        # structure at control nodes: the edge after (last: before); boundary flag
        ea=np.minimum(ctl,len(q['stc'])-1); eb=np.maximum(ctl-1,0); st=q['stc'][ea]; stb=q['stc'][eb]
        gs=q['g'][ctl]; bed=q['bed'][ctl]; wat=q['wat'][ctl]
        line=q['isl'].any(); hs=q['hs']
        # vertical bending + tension
        lam=(3e7 if hs else 3e6 if line else 2e5) if k=='rail' else (4e5 if line else 1e5) if k=='subway' else 6e3      # vertical curve stiffness
        if m>2:
            h1=np.maximum(h[:-1],14.);h2=np.maximum(h[1:],14.); a=2/(h1*(h1+h2));cx=2/(h2*(h1+h2)); w=lam*(h1+h2)/2/45.
            ix=np.stack([ids[:-2],ids[1:-1],ids[2:]]);co=np.stack([a,-(a+cx),cx])
            for p in range(3):
                for r in range(3): I.append(ix[p]);J.append(ix[r]);V.append(w*co[p]*co[r])
        w=1./np.maximum(h,8.)/45.*1.0
        for p,r,sg in((0,0,1),(1,1,1),(0,1,-1),(1,0,-1)): I.append(ids[:-1] if p==0 else ids[1:]);J.append(ids[:-1] if r==0 else ids[1:]);V.append(sg*w)
        # distance to structure change
        change=np.where((st!=stb)&~(np.isin(st,(S_,E_))&np.isin(stb,(S_,E_))))[0]; chp=sc[change]
        dc=np.min(np.abs(sc[:,None]-chp[None]),1) if len(chp) else np.full(m,1e9)
        isT=(st==T_);isB=(st==B_);isS=~isT&~isB
        gm=np.interp(sc,np.arange(0,sc[-1]+100,100),np.convolve(np.pad(np.interp(np.arange(0,sc[-1]+100,100),s,q['g']),3,mode='edge'),np.ones(7)/7,'valid')[:len(np.arange(0,sc[-1]+100,100))]) if sc[-1]>200 else gs
        L=np.maximum(np.r_[h,0]+np.r_[0,h],10)/2/45.
        yard=q['serv'] in('yard','siding','crossover','spur') and not line
        ln=LIN[c][ctl] if c in LIN else np.full(m,np.nan); fin=np.isfinite(ln); q['fin']=fin
        if c in DKN:
            i=np.where(DKN[c][ctl])[0]; targ(ids[i],ln[i],3.*L[i])
        if c in BED: i=np.where(BED[c][ctl])[0]; targ(ids[i],ln[i],3.*L[i])
        # tunnels
        ramp=np.clip((dc-20)/330.,0,1)
        light=k in('light_rail','tram','monorail','funicular')
        cov=(7. if light else 10. if k=='rail' else 9.); gu=np.minimum(gaussian_filter1d(gs,4,mode='nearest'),gs+3) if m>9 else gs; ub=np.where(wat,bed-9.,gu-2.5-(cov-2.5-(2. if line else 0))*ramp)
        if c in DKN:                                          # portals beside a double-deck bridge: the cover grows from the level of the deck
            dn_=np.where(DKN[c][ctl])[0]; dd_=np.abs(sc[:,None]-sc[dn_][None]); k_=dd_.argmin(1); ub=np.maximum(ub,ln[dn_][k_]+.3-.05*np.maximum(dd_.min(1)-60,0))
        if isT.any():
            i=np.where(isT)[0]; ineq([ids[i]],[1.],ub[i],3.*L[i])
            # gentle default depth (weak): layer based, only matters without station anchors
            la=np.abs(q['la'][ea[i]]); dflt=np.minimum(gm[i],gs[i])-(cov+4.+3.*np.clip(la-1,0,4)*(not light))*ramp[i]
            if line:
                gx=np.arange(0,sc[-1]+50,50.); lv=gaussian_filter1d(minimum_filter1d(np.interp(gx,sc,gs),61,mode='nearest'),10,mode='nearest'); dflt=np.minimum(dflt,np.interp(sc[i],gx,lv)+5.)
            targ(ids[i],np.where(fin[i],ln[i],dflt),np.where(fin[i],.03,(1e-7 if line else .03)*np.where(gm[i]>25,.15,1.))*L[i])
        if isB.any():
            i=np.where(isB)[0]; H=6. if light and k!='monorail' else (13.5 if k=='rail' else 12.); 
            if line and q['kind_metro'] if 'kind_metro' in q else False: H=12.
            r2=np.clip(dc[i]/350.,.25,1); tgt=np.where(wat[i],np.maximum(gm[i],1.)+H+1,gm[i]+H*r2)
            ln_=ln[i]; kn=~np.isnan(ln_); fl_=np.isfinite(ln_)
            ease=1.
            if not line:
                on=s[[j_ for j_,n_ in enumerate(ch) if n_ in LNODE]]
                if len(on): ease=np.clip((np.abs(sc[i][:,None]-on[None]).min(1)-30)/300,.01,1.)
            targ(ids[i],np.where(fl_,ln_,tgt),L[i]*np.where(fl_,.03,np.where(kn,1e-7,.06*ease*np.clip(dc[i]/300,.1,1))))
            lb=np.where(wat[i],5.+4*r2,gs[i]+4.5*r2); lb=np.where(fl_,np.minimum(lb,np.where(fl_,ln_,0)),lb); ineq([ids[i]],[-1.],-lb,(.4 if k=='rail' else 1.)*L[i])
            if c in RIV:                                      # ship clearance: the deck does not go below the level of the ground module
                rv=RIV[c][ctl][i]; k_=np.isfinite(rv)
                if k_.any(): ineq([ids[i][k_]],[-1.],-(rv[k_]-.3),3.*L[i][k_]); targ(ids[i][k_],rv[k_],.05*L[i][k_])
        if isS.any():
            i=np.where(isS)[0]; tr=np.clip(dc[i]/300.,.03,1); r=k in('rail','subway')
            targ(ids[i],np.where(fin[i],ln[i],gs[i]*(not r)+gm[i]*r+(.8 if r else .3)),np.where(fin[i],.05 if r else .5,(.12 if r else .5)*tr*(4 if k=='funicular' else 1))*L[i])
        for j in change:                                     # portals
            pr=(st[j],stb[j])
            if fin[j]: continue
            if T_ in pr and not B_ in pr: targ(ids[j],gs[j]-5.,.5)
            elif T_ in pr: targ(ids[j],gs[j]-1.,.3)
            elif not(c in LIN and not np.isnan(LIN[c][ctl[j]])): targ(ids[j],gs[j]+4.5,.4)
        # sag between stations
        if c in SAG:
            for s0,s1 in SAG[c]:
                i=np.where((sc>s0)&(sc<s1)&isT&~fin&(dc>400))[0]; Dm=s1-s0
                if len(i) and Dm>500: b[ids[i]]-=min(4.5,.0045*Dm)/3.2*8/Dm**2/45.*45*L[i]   # load on tension 1/45
        # grades
        gr=GRADE.get(k,.034); gr=.018 if q['hs'] else gr
        if k=='rail' and any(EXPRESS&set(used.get((min(a,b_),max(a,b_)),())) for a,b_ in zip(ch,ch[1:])): gr=.028
        r=np.arange(m-1); gr=.013 if k=='rail' and line and not q['hs'] and not q['isl'].all() and False else gr; lim=gr*np.maximum(h,3.)
        if s[-1]<1.: lim=lim+50.                              # helper way of no length between two points at one spot (Tsing Yi): ties nothing
        if c in DKN: ok_=DKN[c][ctl][1:]&DKN[c][ctl][:-1]; lim=np.where(ok_,np.maximum(lim,np.abs(np.diff(np.where(DKN[c][ctl],ln,0.)))+.002*h),lim)
        W=(1600. if line else 40. if yard else 500.)/np.maximum(h/45,.3)*.6
        GR.append(nc[0]); ineq([ids[1:],ids[:-1]],[1.,-1.],lim,W); ineq([ids[1:],ids[:-1]],[-1.,1.],lim,W); GR.append(nc[0])
        if m>2 and k!='funicular':                            # vertical curves: least radius, written as offset from the chord
            h1,h2=np.maximum(h[:-1],1.),np.maximum(h[1:],1.); u1,u2=h2/(h1+h2),h1/(h1+h2); sg=h1*h2/2/RV.get(k,1500.); w_=np.full(m-2,200. if line else 60.); i=np.arange(1,m-1)
            for sn in(1.,-1.):
                r_=np.arange(nc[0],nc[0]+m-2); nc[0]+=m-2; cI.extend([r_]*3); cJ.extend([ids[i],ids[i-1],ids[i+1]]); cV.extend([np.full(m-2,sn),-sn*u1,-sn*u2]); cc.append(sg); cw.append(w_)
        q.update(sc=sc,st=st,gsc=gs)
    # ----- station anchors: list of (chain, s0, s1, z, w, level?)
    for c,s0,s1,z,w in anch['zone']:
        q=CH[c]; i=np.where((q['sc']>=s0-1)&(q['sc']<=s1+1))[0]
        if len(i)==0: i=np.array([np.argmin(abs(q['sc']-(s0+s1)/2))])
        if z is not None: targ(q['ids'][i],z,w/len(i)*2)
        if len(i)>1:
            h=np.diff(q['sc'][i]); a=q['ids'][i]; keep=np.diff(i)==1
            ineq([a[1:][keep],a[:-1][keep]],[1.,-1.],.002*h[keep]+.01,20.*np.ones(keep.sum())); ineq([a[1:][keep],a[:-1][keep]],[-1.,1.],.002*h[keep]+.01,20.*np.ones(keep.sum()))
    for L_,zd in DEEP.items():                                # published deepest points of the estuary tunnels
        for q,ch in zip(CH,chains):
            if not any(L_ in used.get((min(a,b_),max(a,b_)),()) for a,b_ in zip(ch,ch[1:])): continue
            w_=np.r_[(q['stc']==T_)&q['wat'][:-1],False]; w_=binary_closing(np.pad(w_,60),np.ones(41))[60:-60]&np.r_[q['stc']==T_,False]; ed=np.flatnonzero(np.diff(np.r_[0,w_.astype(int),0])).reshape(-1,2)
            if not len(ed): continue
            i0,i1=max(ed,key=lambda e:q['s'][min(e[1],len(q['s'])-1)]-q['s'][e[0]]); i1=min(i1,len(q['s'])-1)
            if q['s'][i1]-q['s'][i0]<500: continue
            m_=(q['s'][i0]+q['s'][i1])/2 if L_!='HSJ' else float(q['s'][np.argmin(abs(pos[chains.index(ch)][:,0]-750.))]); i=np.where(abs(q['sc']-m_)<250)[0]; targ(q['ids'][i],zd,8./max(len(i),1)); print('  deep point',L_,[round(float(v)) for v in pos[chains.index(ch)][np.searchsorted(q['s'],m_)]],'water span %.0f'%(q['s'][i1]-q['s'][i0]))
    # ----- twin tracks of a line at equal height
    SKP=collections.defaultdict(list); SN={}
    def at(c,s):
        q=CH[c]; j=np.clip(np.searchsorted(q['sc'],s)-1,0,len(q['sc'])-2); u=(s-q['sc'][j])/np.maximum(q['sc'][j+1]-q['sc'][j],1e-6); return q['ids'][j],q['ids'][j+1],1-u,u
    for q in STK:
        a,bq=q['a'],q['b']; SKP[(min(a,bq),max(a,bq))].append(q); s=np.arange(q['sa'][0],q['sa'][1]+1,15.); x=np.c_[np.interp(s,CH[a]['s'],pos[a][:,0]),np.interp(s,CH[a]['s'],pos[a][:,1])]; t=shapely.line_locate_point(shapely.linestrings(pos[bq]),shapely.points(x))
        sh=set(chains[a])&set(chains[bq]); on=np.array([CH[a]['s'][i] for i,n in enumerate(chains[a]) if n in sh and (i in(0,len(chains[a])-1) or n in(chains[bq][0],chains[bq][-1]))]); gp=np.full(len(s),GAP)
        if len(on): gp=np.minimum(gp,np.maximum(np.abs(s[:,None]-on[None]).min(1)-20,0)*.055)
        A_,B_x=at(a,s),at(bq,t); up,lo=(A_,B_x) if q['up']==a else (B_x,A_); ineq([up[0],up[1],lo[0],lo[1]],[-up[2],-up[3],lo[2],lo[3]],-gp,300.)
    json.dump([dict(lines=[q['lines'][0],q['lines'][1]],len=q['len'],xy=q['xy'],up=int(q['up']),a=q['a'],b=q['b'],sa=q['sa'],sb=q['sb'],layers=q['la'],src=q['src']) for q in STK],open(R+'stacked.json','w'),ensure_ascii=False); print('  stacked track pairs',len(STK),'length %.1f km'%(sum(q['len'] for q in STK)/1000))
    def pile(c1,s1,c2,s2=None):                               # the rule for these two tracks here, if they are stacked
        for q in SKP.get((min(c1,c2),max(c1,c2)),()):
            r_=q['sa'] if q['a']==c1 else q['sb']
            if r_[0]-300<s1<r_[1]+300: return q
    TW=[]; X=[];meta=[]
    for c,(ch,q) in enumerate(zip(chains,CH)):
        for j,i in enumerate(q['ctl']):
            e=(min(ch[i],ch[i-1]),max(ch[i],ch[i-1])) if i else (min(ch[0],ch[1]),max(ch[0],ch[1]))
            u=used.get(e)
            if u: X.append(pos[c][i]);meta.append((q['ids'][j],c,int(q['la'][min(i,len(q['la'])-1)]),int(q['st'][j]),u,bool(q['fin'][j])))
    X=np.array(X); T=cKDTree(X); nod=anch['stacked']
    dd,ii=T.query(X,k=6,distance_upper_bound=24.)
    seen=set()
    for a in range(len(X)):
        for d,bq in zip(dd[a][1:],ii[a][1:]):
            if not np.isfinite(d): break
            A,Bm=meta[a],meta[bq]
            if SKP and (min(A[1],Bm[1]),max(A[1],Bm[1])) in SKP: continue
            if A[1]!=Bm[1] and A[2]==Bm[2] and A[3]==Bm[3] and A[4]&Bm[4] and not(A[5] and Bm[5]):
                if not any(math.dist(X[a],p)<r and (l in A[4]) for p,r,l in nod): TW.append((A[0],Bm[0])); break
    TW=np.array(TW); w=.25
    for p,r,sg in((0,0,1),(1,1,1),(0,1,-1),(1,0,-1)): I.append(TW[:,p]);J.append(TW[:,r]);V.append(np.full(len(TW),sg*w))
    print(len(TW),'twin links',round(time.time()-t0,1))
    # ----- crossings
    segs=[];own=[]
    for c,(ch,q) in enumerate(zip(chains,CH)):
        P=pos[c]; 
        if not q['isl'].any() and q['serv']=='yard': continue
        for i in range(len(ch)-1): segs.append((P[i],P[i+1])); own.append((c,i))
    ls=shapely.linestrings(np.array(segs)); segs.clear(); tree=shapely.STRtree(ls); a,bq=tree.query(ls,predicate='crosses'); k=a<bq; a,bq=a[k],bq[k]
    X0=[];stn=anch['stopxy']; ST=cKDTree(stn)
    for i,j in zip(a,bq):
        (c1,i1),(c2,i2)=own[i],own[j]
        if c1==c2 and abs(i1-i2)<8: continue
        e1=(min(chains[c1][i1:i1+2]),max(chains[c1][i1:i1+2]));e2=(min(chains[c2][i2:i2+2]),max(chains[c2][i2:i2+2]))
        q1,q2=CH[c1],CH[c2]; s1,l1=q1['stc'][i1],q1['la'][i1]; s2,l2=q2['stc'][i2],q2['la'][i2]
        if e1 not in used and e2 not in used and q1['serv'] and q2['serv']: continue
        p=shapely.intersection(ls[i],ls[j]); 
        if p.geom_type!='Point': continue
        if set(chains[c1][max(0,i1-3):i1+5])&set(chains[c2][max(0,i2-3):i2+5]): continue      # meets at a switch right there
        r1=math.dist(pos[c1][i1],(p.x,p.y))/max(q1['s'][i1+1]-q1['s'][i1],1e-6);r2=math.dist(pos[c2][i2],(p.x,p.y))/max(q2['s'][i2+1]-q2['s'][i2],1e-6)
        X0.append((c1,q1['s'][i1]+r1*(q1['s'][i1+1]-q1['s'][i1]),c2,q2['s'][i2]+r2*(q2['s'][i2+1]-q2['s'][i2]),int(s1),int(s2),int(l1),int(l2),p.x,p.y,e1 in used,e2 in used,used.get(e1,set()),used.get(e2,set())))
    print(len(X0),'crossings',round(time.time()-t0,1))
    def interp(c,s):
        q=CH[c]; j=int(np.clip(np.searchsorted(q['sc'],s)-1,0,len(q['sc'])-2)); u=(s-q['sc'][j])/max(q['sc'][j+1]-q['sc'][j],1e-6); return q['ids'][j],q['ids'][j+1],1-u,u
    XI=np.array([[*interp(x[0],x[1])[:2],*interp(x[2],x[3])[:2]] for x in X0]); XU=np.array([[*interp(x[0],x[1])[2:],*interp(x[2],x[3])[2:]] for x in X0])
    near=ST.query(np.array([x[8:10] for x in X0]))[0]
    # ----- solve
    f=lambda L:np.concatenate([np.atleast_1d(v).ravel() for v in L])
    H0=sp.csc_matrix((f(V),(f(I),f(J))),shape=(nv,nv))+sp.diags(d0+1e-9)
    A=sp.csr_matrix((f(cV),(f(cI),f(cJ))),shape=(nc[0],nv)); C=f(cc); WW=f(cw)
    for q_ in(I,J,V,cI,cJ,cV,cc,cw,segs,own): q_.clear()
    del ls,tree; gc.collect()
    def solve(A,C,WW,z,it,tol=2.):
        """Newton on the convex objective with a line search; every place has its own damping, so that one loose tunnel end does not hold up the rest"""
        F=lambda z,r:.5*z@(H0@z)-b@z+.5*(WW*np.maximum(r,0)**2).sum(); lu=lambda H:splu(H.tocsc(),permc_spec='MMD_AT_PLUS_A',diag_pivot_thresh=0.,options=dict(SymmetricMode=True)); AT=A.T.tocsr()
        if z is None: z=lu(H0).solve(b)
        r=A@z-C; f=F(z,r); mu=np.full(len(z),.3); low=0
        for t in range(it):
            act=r>0; Aa=A[act]; d=lu(H0+Aa.T@sp.diags(WW[act])@Aa+sp.diags(mu)).solve(b-H0@z-AT@(WW*np.maximum(r,0))); dr=A@d
            cp=np.maximum(r+dr,0)-np.where(act,r+dr,0); bad=np.abs(AT@(WW*np.abs(cp)))>.05*(np.abs(AT@(WW*np.maximum(r,0)))+1); q0=d@(H0@z-b); q1=d@(H0@d); al=1.
            g=lambda al:q0+al*q1+(WW*np.maximum(r+al*dr,0)*dr).sum()
            if g(1.)>0:
                lo,hi=0.,1.
                for _ in range(18):
                    al=(lo+hi)/2
                    if g(al)>0: hi=al
                    else: lo=al
            z=z+al*d; r=A@z-C; f2=F(z,r); gain=f-f2; low=low+1 if gain<tol else 0; f=f2
            if low>=3: break
            big=bad&(np.abs(d)>.05); mu=np.where(big,np.minimum(mu*(4 if al<.7 else 1.5),1e4),np.maximum(mu/3,1e-6))
        print('  newton its',t+1,'of',it,'gain last step %.3g'%gain,'max move %.2f'%np.abs(al*d).max(),'max viol %.2f'%max(r.max(),0),round(time.time()-t0,1),flush=True); return z
    z=solve(A,C,WW,None,120)
    # order of crossings
    sgn=[];cl=[]; ov=[]
    dz=(z[XI[:,0]]*XU[:,0]+z[XI[:,1]]*XU[:,1])-(z[XI[:,2]]*XU[:,2]+z[XI[:,3]]*XU[:,3])
    firm=anch.get('firm',set())
    def rz(c,s):
        if c not in LIN: return np.nan
        i=int(np.clip(np.searchsorted(CH[c]['s'],s),1,len(CH[c]['s'])-1)); return float(np.nanmean(LIN[c][i-1:i+1])) if np.isfinite(LIN[c][i-1:i+1]).any() else np.nan
    # the tracks of two lines that cross at one place share one order: the mean height difference of the group decides
    grp=collections.defaultdict(list); dzg=dz.copy()
    for i,x in enumerate(X0):
        a_,b_=tuple(sorted(x[12])),tuple(sorted(x[13]))
        if a_ and b_ and a_!=b_ and x[4]==x[5] and x[6]==x[7]: grp[min((a_,b_),(b_,a_))].append((i,1. if a_<b_ else -1.))
    ngr=0
    for v_ in grp.values():
        P_=np.array([X0[i][8:10] for i,_ in v_],float); lab=np.arange(len(v_))
        for p_,q_ in cKDTree(P_).query_pairs(120.): lab[lab==lab[q_]]=lab[p_]
        for l_ in np.unique(lab):
            m_=[v_[j_] for j_ in np.flatnonzero(lab==l_)]; d_=sum(o_*dz[i] for i,o_ in m_)
            ngr+=len({np.sign(o_*dz[i]) for i,o_ in m_})>1
            for i,o_ in m_: dzg[i]=o_*d_
    print('  crossing groups with a mixed order made uniform',ngr)
    nref=0
    for i,x in enumerate(X0):
        s1,s2,l1,l2=x[4:8]; c=9. if s1==s2==T_ else 7.5
        if s1==s2==T_ and near[i]<130: c=6.5
        if s1!=s2 and T_ in(s1,s2): c=8.
        up=None; rd=rz(x[0],x[1])-rz(x[2],x[3])
        pq_=pile(x[0],x[1],x[2]) if s1==s2==T_ else None
        if pq_: sgn.append(1 if pq_['up']==x[0] else -1); cl.append(5.5); continue
        if np.isfinite(rd) and abs(rd)>3: nref+=1; sgn.append(1 if rd>0 else -1); cl.append(min(c,max(5.5,abs(rd)-.3))); continue      # both levels known
        if s1!=s2 and T_ in(s1,s2): up=s2==T_
        elif l1!=l2 and not(firm and x[12]&firm and x[13]&firm and abs(dz[i])>5 and False): up=l1>l2
        elif s1!=s2: up=s1==B_
        elif s1==s2 and s1 in(S_,E_): sgn.append(0);cl.append(0);continue       # flat crossing
        else: up=dzg[i]>0
        sgn.append(1 if up else -1);cl.append(c)
    print('  crossings ordered by known levels',nref); sgn=np.array(sgn);cl=np.array(cl); k=sgn!=0; m=k.sum(); r=np.arange(m)
    Ax=sp.csr_matrix((np.concatenate([-sgn[k]*XU[k,0],-sgn[k]*XU[k,1],sgn[k]*XU[k,2],sgn[k]*XU[k,3]]),(np.tile(r,4),XI[k].T.ravel())),shape=(m,nv))
    A2=sp.vstack([A,Ax]).tocsr(); C2=np.r_[C,-cl[k]]; W2=np.r_[WW,np.full(m,40.)]
    z=solve(A2,C2,W2,z,170); isg=np.zeros(A2.shape[0],bool)
    for a_,b_ in zip(GR[::2],GR[1::2]): isg[a_:b_]=True
    for t_ in range(3):                                       # gradient limits still broken get more weight (always less than the official platform levels, 3e4)
        i=np.flatnonzero(isg&(A2@z-C2>.04)); W2[i]=np.minimum(W2[i]*12.,2e4); print('  gradient rules tightened',len(i)); z=solve(A2,C2,W2,z,70)
    v=Ax@z+cl[k]; print('crossings short of clearance >1 m:',(v>1).sum(),'>3 m:',(v>3).sum(),'of',m)
    r=A@z-C; worst=np.argsort(-r[:A.shape[0]])[:3000]; vc={}
    for c,q in enumerate(CH):
        for i in q['ids']: vc.setdefault(i,c)
    cnt2=collections.Counter()
    for i in worst:
        if r[i]<3: break
        c=vc[A[int(i)].indices[0]]; q=CH[c]; j=int(np.where(q['ids']==A[int(i)].indices[0])[0][0]); u=set().union(*[used.get((min(a,bb),max(a,bb)),set()) for a,bb in zip(chains[c][::20],chains[c][1::20])])
        if cnt2[c]<1: print('   viol %.1f'%r[i],'grade' if len(A[int(i)].indices)>1 else 'bound',sorted(u)[:3],q['k'],'struct',int(q['st'][j]),'g %.0f z %.0f'%(q['gsc'][j],z[q['ids'][j]]),[round(float(v)) for v in pos[c][q['ctl'][j]]])
        cnt2[c]+=1
        if len(cnt2)>25: break
    # ----- back to all nodes
    out=[]
    from scipy.interpolate import PchipInterpolator
    for c,(ch,q) in enumerate(zip(chains,CH)):
        zc=z[q['ids']]; sc=q['sc']; kq=np.r_[True,np.diff(sc)>1e-3]
        zz=PchipInterpolator(sc[kq],zc[kq])(q['s']) if kq.sum()>2 else np.interp(q['s'],sc[kq],zc[kq])
        out.append(zz.astype('f4'))
    pickle.dump(dict(z=out,g=[q['g'] for q in CH],bed=[q['bed'] for q in CH],wat=[q['wat'] for q in CH],stc=[q['stc'] for q in CH],la=[q['la'] for q in CH],est=[q['est'] for q in CH],s=[q['s'] for q in CH],k=[q['k'] for q in CH],serv=[q['serv'] for q in CH],X0=[x[:10] for x in X0],sgn=sgn,cl=cl,xline=[(sorted(x[12]),sorted(x[13])) for x in X0]),open(R+'z.pkl','wb'),4); print(round(time.time()-t0,1),'s')
if __name__=='__main__': main()
