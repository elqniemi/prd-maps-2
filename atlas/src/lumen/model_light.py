"""model_light.py: corrections of the baked night light of single models for the views (levels and lamp places by rule).
Futian towers: vertical light strips stay on a few, a lit crown on some; Civic Center: floodlights at the foot of the red and the yellow tower and lamps along the roof edge;
Convention Center: hall light through the glass front and the skylights."""
import numpy as np, shapely, zlib
from bridge_light import lamps,DT
STRIPS={'sz_kerry2','sz_great_china','sz_zhongzhou','sz_cmb_tower'}   # towers that keep their vertical strips
WARM=np.array([1.15,.98,.76])
def axis_names():
    import sys; sys.path.insert(0,'/home/user/prd-atlas/src/landmarks_sz'); s=open('/home/user/prd-atlas/src/landmarks_sz/night.py').read(); i=s.index("AXIS = '")+8; j=s.index("CROWN = '")+9; return {'sz_'+q for q in s[i:s.index("'",i)].split()},{'sz_'+q for q in s[j:s.index("'",j)].split()}
AX,CR=axis_names()
def relight(slug,P,f,c,m,em):
    """P vertices in scene metres, c colours 0..255; returns emission and lamps"""
    none=np.zeros(0,DT)
    if slug in AX or slug in CR or slug.startswith('sz_t_'):
        l=em@np.array([.2126,.7152,.0722]); em=em.copy(); h=zlib.crc32(slug.encode())
        if slug in STRIPS: em[l>1.7]*=.5
        else: em[l>1.7]=0
        if h%3 and slug not in STRIPS: em[(l>.8)&(l<=1.7)]=0
        return em,none
    if slug not in('sz_civic_center','sz_convention_center'): return em,none
    t=P[f]; n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); a=np.linalg.norm(n,axis=1)/2; nz=n[:,2]/2/np.maximum(a,1e-9); em=em.copy(); like=lambda *h: np.any([(np.abs(c.astype(int)-np.array([int(q[i:i+2],16) for i in(0,2,4)]))<=9).all(1) for q in h],axis=0)
    if slug=='sz_convention_center':
        k=(m==1)&(nz>.4); q=t[k]; zt=q[...,2].max(1); lv=np.interp(zt-zt.max(),[-9,-4,-2,-.8,0],[.004,.008,.02,.045,.07]); B=(q[...,0].min(1)//30).astype(int); lv=lv*np.random.default_rng(5).choice([.35,.7,1.,1.25],400)[B%400] # halls glow through the crown of the vault, not all of them in use
        em[k]=WARM*lv[:,None]; em[(m==1)&(np.abs(nz)<=.4)]=WARM*.38; return em,none
    Q=[]; ro_=like('5c8fb6','7aa5c4','7fa9c8','d3dadd')&(nz>.4); from scipy.spatial import cKDTree; RT=cKDTree(t[ro_].reshape(-1,3)[:,:2]); RZ=t[ro_].reshape(-1,3)[:,2]
    for col in('d2301e','eac02a'): # floodlights 5 m in front of the walls, one for every 9 m of the outline
        k=like(col); em[k]=0
        if not k.any(): continue
        hull=shapely.MultiPoint(t[k][...,:2].reshape(-1,2)).convex_hull; z0,z1=t[k][...,2].min(),t[k][...,2].max(); r=hull.buffer(5.).exterior; N=max(6,int(r.length/9))
        for s in np.arange(N)*r.length/N:
            p=r.interpolate(s); q=hull.exterior.interpolate(hull.exterior.project(p)); d=np.array([q.x-p.x,q.y-p.y]); d/=np.hypot(*d); zr=RZ[RT.query((p.x,p.y))[1]]
            for za,zb in((z0,zr-3.),(zr+.5,z1)): # below and above the wave roof
                D,H,W=5.,max(zb-za,8.),9.; Q.append(lamps((p.x,p.y,za+1.),np.array([1.,.96,.88])*1.25,np.array([d[0],d[1],1.])/2**.5,1,.2,int(D*4)|int(H*4)<<10|int(W*2)<<22))
    k=ro_; up=t[k]; pl=shapely.union_all(shapely.buffer(shapely.polygons(up[:,:,:2]),.6)); pl=max(shapely.get_parts(pl),key=lambda g:g.area) if len(up) else None; em[ro_]=WARM*.012; em[like('cfd6d9')&(nz<-.4)]*=.5
    if pl is not None:
        tr=cKDTree(up.reshape(-1,3)[:,:2]); r=shapely.Polygon(pl.exterior).simplify(2.).exterior; 
        for step,dz,E,nz_,k_,r_ in((2.5,1.0,1.05,-1,2,.05),(8.,-3.5,13.,1,1,.2)): # fine line of light on the edge; floodlights below it
            N=int(r.length/step); p=np.array([r.interpolate(s*r.length/N).coords[0] for s in range(N)]); z=up.reshape(-1,3)[tr.query(p)[1],2]; Q.append(lamps(np.c_[p,z+dz],WARM*E,(0,0,nz_),k_,r_))
    Q=np.concatenate(Q); print('model light',slug,len(Q),'lamps'); return em,Q
