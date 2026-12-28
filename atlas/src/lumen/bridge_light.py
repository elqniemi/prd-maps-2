"""bridge_light.py: night lighting of suspension and cable-stayed bridges for the views. The models carry an even glow for the map; here that glow is taken away and
real lamps are set by rule: a floodlight at deck level in front of every side of every tower leg and between the legs (cross beams), a second group at the foot,
a chain of small warm-white lamps exactly on the main cables. Stays and hangers only keep a weak light that fades upwards from the deck."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.ndimage import label
BR=set('hk_tsing_ma_bridge hk_ting_kau_bridge hk_kap_shui_mun_bridge hk_stonecutters_bridge mo_sai_van_bridge mo_friendship_bridge gz_haiyin_bridge gz_hedong_bridge gz_huangpu_bridge_n gz_huangpu_bridge_s gz_humen_bridge gz_liede_bridge gz_nansha_bridge_e gz_nansha_bridge_w gz_panyu_bridge gz_panzhong_bridge fs_fulong_xijiang_bridge jm_huangmaohai_bridge zh_gaolangang_bridge zh_honghe_bridge zh_jinhai_bridge zs_shenzhong_bridge zs_zhongshan_bridge sz_bay_bridge_hk sz_bay_bridge_sz'.split())
WARM=np.array([1.12,1.,.80]); DT=[('p','f4',3),('e','f4',3),('n','f4',3),('k','u4'),('r','f4'),('x','u4')]
def lamps(p,e,n,k,r,x=0):
    p=np.atleast_2d(p); q=np.zeros(len(p),DT); q['p']=p; q['e']=e; q['n']=n; q['k']=k; q['r']=r; q['x']=x; return q
def relight(slug,P,f,m,ti,em,zat):
    """P = vertices in scene metres; returns the remaining emission and the lamps"""
    t=P[f]; n=len(f); ar=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)/2; mt=np.nonzero((m==2)&(ti<0))[0]; part=np.full(n,-1); em=em.copy(); Q=[]
    u,iv=np.unique(np.round(P,2),axis=0,return_inverse=True); g=iv.ravel()[f]; h=g[mt]; nc,l=connected_components(coo_matrix((np.ones(2*len(h)),(np.r_[h[:,0],h[:,1]],np.r_[h[:,1],h[:,2]])),(len(u),len(u))),directed=False); _,l=np.unique(l[h[:,0]],return_inverse=True); l=l.ravel(); N=l.max()+1
    lo=np.full((N,3),1e9); hi=-lo; np.minimum.at(lo,l,t[mt].min(1)); np.maximum.at(hi,l,t[mt].max(1)); ln=np.linalg.norm(hi-lo,axis=1); rad=np.bincount(l,ar[mt],N)/(2*np.pi*np.maximum(ln,.1)); big=rad>.8; part[mt]=np.where(big[l],-1,l)
    main=(rad>.4)&(rad<.8)&(ln>60)&(hi[:,2]-lo[:,2]>15)&(not slug.startswith('sz_bay')); stay=~big&~main&(ln>4); cab=part>=0
    if not stay.any(): return em,np.zeros(0,DT)
    c0=(lo[stay][:,:2]+hi[stay][:,:2])/2; ax=np.linalg.svd(c0-c0.mean(0),full_matrices=False)[2][0]; nn=np.array([-ax[1],ax[0]]); fl=np.c_[c0@ax,lo[stay][:,2]]
    deck=lambda s: float(np.median(fl[np.argsort(abs(fl[:,0]-s))[:24],1]))+1.
    keep=em.max(1)>2.; glow=em[~keep&(em.max(1)>0)]; hue=np.median(glow,axis=0) if len(glow) else WARM; hue=hue/max(hue@np.array([.2126,.7152,.0722]),1e-6); hue=.5*hue+.5*WARM; em[~keep]=0
    k=np.nonzero(cab&stay[np.maximum(part,0)])[0]; zc=t[k].mean(1); dz=np.interp(zc[:,:2]@ax,*(lambda o:(fl[o,0],fl[o,1]))(np.argsort(fl[:,0]))); fall=18. if main.any() else 55.; em[k]=hue*((.030 if main.any() else .075)*np.exp(-np.maximum(zc[:,2]-dz,0)/fall))[:,None]
    for i in np.nonzero(main)[0]: # rings of the tube: centre line, lamps on top of it
        p=np.unique(np.round(t[mt[l==i]].reshape(-1,3),3),axis=0); s=p[:,:2]@ax; o=np.argsort(s); p=p[o]; s=s[o]; cut=np.nonzero(np.diff(s)>1.6)[0]+1; c=np.array([q.mean(0) for q in np.split(p,cut)]); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]; a=np.arange(20.,d[-1]-14,18.); q=np.stack([np.interp(a,d,c[:,j]) for j in range(3)],1); q[:,2]+=rad[i]+.22; Q.append(lamps(q,WARM*22.,(0,0,1),2,.16))
    # towers: everything that is no cable and stands high above the deck
    rg=np.random.default_rng(5); b=np.nonzero(~cab&(t[...,2].max(1)>fl[:,1].min()+6))[0]; cnt=np.clip((ar[b]/3).astype(int)+1,1,80); r1,r2=rg.random((2,cnt.sum())); w=r1+r2>1; r1[w],r2[w]=1-r1[w],1-r2[w]; T=np.repeat(t[b],cnt,0); S=T[:,0]+(T[:,1]-T[:,0])*r1[:,None]+(T[:,2]-T[:,0])*r2[:,None]
    s=S[:,:2]@ax; v=S[:,:2]@nn; dk=np.interp(s,*(lambda o:(fl[o,0],fl[o,1]))(np.argsort(fl[:,0]))); up=S[:,2]>dk+22
    if not up.any(): return em,np.concatenate(Q) if Q else np.zeros(0,DT)
    hs=np.sort(s[up]); C=np.split(hs,np.nonzero(np.diff(hs)>25)[0]+1); nt=0
    for i,c in enumerate(C): # official meshes carry other tall things beside the tower: only what stands at its top counts
        if len(c)>30 and c[-1]-c[0]>60: q=up&(s>=c[0])&(s<=c[-1]); zt=S[q,2]; C[i]=np.sort(s[q][zt>zt.max()-15])
    def flood(sv,z,to,D,H,W,E): # sv = place along and across the bridge, to = direction towards the wall in the same frame
        p=ax*sv[0]+nn*sv[1]; d=ax*to[0]+nn*to[1]; x=int(np.clip(D*4,1,1023))|int(np.clip(H*4,1,4095))<<10|int(np.clip(W*2,1,1023))<<22; a=np.array([d[0],d[1],1.])/2**.5; Q.append(lamps((p[0],p[1],z),hue*E,a,1,.30,x))
    for c in C:
        if len(c)<30 or c[-1]-c[0]>60: continue
        sc=np.median(c); d0=deck(sc); k=abs(s-sc)<30; ss,vv,zz=s[k],v[k],S[k,2]; top=zz.max(); H=top-d0
        if H<25: continue
        nt+=1
        def legs(z0,z1): # plan of the tower between two heights, in cells of 2 m across the bridge
            q=(zz>z0)&(zz<z1)&(abs(ss-sc)<18)
            if q.sum()<12: return []
            y=np.floor(vv[q]/2).astype(int); o=y.min(); hst=np.bincount(y-o); la,m_=label(hst>=max(2,.06*hst.max())); return [(ss[q][la[y-o]==j].min(),ss[q][la[y-o]==j].max(),vv[q][la[y-o]==j].min(),vv[q][la[y-o]==j].max()) for j in range(1,m_+1) if (la[y-o]==j).sum()>8]
        foot=float(max(zat(np.array([ax[0]*sc+nn[0]*np.median(vv)]),np.array([ax[1]*sc+nn[1]*np.median(vv)]))[0],2.))+2.
        L=legs(d0+.10*H,d0+.22*H) or legs(d0+3,d0+.3*H)
        if len(L)>3: L=[min(L,key=lambda a:a[2]),max(L,key=lambda a:a[3])]
        E=.52 if slug=='hk_tsing_ma_bridge' else .72
        if slug=='hk_tsing_ma_bridge': H-=19.     # the light runs out below the saddle housings: their sides lean outwards and would shine like discs
        for a0,a1,b0,b1 in L:
            for sg in(-1,1): flood(((a1 if sg>0 else a0)+sg*9.,(b0+b1)/2),d0+1.5,(-sg,0),9.,H,b1-b0+4,E); flood(((a0+a1)/2,(b1 if sg>0 else b0)+sg*7.),d0+1.5,(0,-sg),7.,H,a1-a0+4,E)
        if len(L)>1:
            i0,i1=min(a[3] for a in L),max(a[2] for a in L); a0,a1=min(a[0] for a in L),max(a[1] for a in L)
            if i1-i0>4:
                for sg in(-1,1): flood(((a1 if sg>0 else a0)+sg*12.,(i0+i1)/2),d0+1.5,(-sg,0),12.,H,i1-i0-6,E*.9)
        G=legs(foot,d0-8) if d0-foot>18 else []
        D=float(np.clip((d0-foot)*.35,8,22))      # close under a leg the light runs almost along the wall and every bend of it shows as a hard edge
        for a0,a1,b0,b1 in G[:4]:
            for sg in(-1,1): flood(((a1 if sg>0 else a0)+sg*D,(b0+b1)/2),foot,(-sg,0),D,d0-foot-3,b1-b0+3,E*.55); flood(((a0+a1)/2,(b1 if sg>0 else b0)+sg*D),foot,(0,-sg),D,d0-foot-3,a1-a0+3,E*.55)
    Q=np.concatenate(Q) if Q else np.zeros(0,DT); print('bridge light',slug,'towers',nt,'floodlights',int((Q['k']==1).sum()),'cable lamps',int((Q['k']==2).sum())); return em,Q
if __name__=='__main__':
    import json,glob
    D='/home/user/prd-atlas/data/models/'
    for s in sorted(BR):
        z=np.load(D+s+'.npz'); f=z['f']; ti=z['ti'] if 'ti' in z.files and len(z['ti'])==len(f) else np.full(len(f),-1); e,q=relight(s,z['v'].astype(float),f,z['m'].astype(int),ti,z['e'].astype(float),lambda x,y:np.zeros(len(x)))
        w=q[q['k']==1]; print('   ',(np.unique(np.round(w['p'][:,2])).tolist()),'H',sorted(set(((w['x']>>10&4095)/4).round().tolist())))
