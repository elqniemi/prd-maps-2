"""How surely a photographed wall of the official Hong Kong meshes is a curtain wall, 0..255 per face.
Rule: only glass is dark over whole fields of 12 x 8 m; between windows in masonry there is always wall. Dark is meant against the bright parts of the strip, wall or mirrored sky. The share of such fields counts for a
whole strip of a facade (same direction and plane, 40 m wide, full height), so that clouds and neighbours mirrored elsewhere in the glass do not matter.
Tall strips that are rather dark and neutral to bluish count as well (rule chosen by eye on 86 strips from 12 map tiles). Buildings classed as homes never count."""
import numpy as np,os,glob
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
BI='/home/user/prd-atlas/data/derived/bld_items.npy'; CD='/home/user/prd-atlas/data/tmp_lumen/cache/'
# named landmarks whose photographed windows stay as they are: homes, masonry or concrete with single windows, halls, bridges
KEEP={'hk_'+q for q in 'the_summit highcliff peninsula mandarin_oriental jardine_house star_house observation_wheel happy_valley sha_tin_racecourse sogo museum_of_art cultural_centre city_hall tsing_ma_bridge stonecutters_bridge clock_tower hku_main hkust cuhk_mall po_lin chi_lin disney_castle stadium xiqu_centre hkcec wong_tai_sin big_buddha legco ocean_terminal'.split()}
# homes that the building data class as commercial: Union Square (Harbourside, Sorrento, Arch, Waterfront, Cullinan), all but the office tower; centre lon, lat and radius
HOMES=((114.1610,22.3040,430.),)
def lin(c): c=c/255.; return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def sm(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def curtain(path,z,x,y,rot=0.):
    """path of the npz, position of the model (PRDTM) -> u1 per face, kept in the cache until the model changes"""
    slug=os.path.basename(path)[:-4]; f=f'{CD}glz5_{slug}_{int(os.path.getmtime(path))}.npy'
    if os.path.exists(f): return np.load(f)
    F=z['f']; ti=z['ti'].astype(int); t=z['v'].astype('f8')[F]; nq=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); a2=np.linalg.norm(nq,axis=1); n=nq/np.maximum(a2,1e-9)[:,None]; w=(ti>=0)&(np.abs(n[:,2])<.3)&(a2>.02); out=np.zeros(len(F),'u1')
    ii=np.nonzero(w)[0]
    if len(ii):
        r=np.random.default_rng(1); k=np.clip(np.ceil(a2[ii]/2/3),1,3000).astype(int); q=np.repeat(ii,k); u=r.random(len(q)); v=r.random(len(q)); m=u+v>1; u[m]=1-u[m]; v[m]=1-v[m]; g=1-u-v
        p=t[q,0]*g[:,None]+t[q,1]*u[:,None]+t[q,2]*v[:,None]; uv=z['uv'].reshape(-1,3,2)[q]; uv=uv[:,0]*g[:,None]+uv[:,1]*u[:,None]+uv[:,2]*v[:,None]; L=np.zeros(len(q)); Q=np.zeros((len(q),2))
        for j in range(ti.max()+1):
            s=ti[q]==j; jp=path[:-4]+f'_t{j}.jpg'
            if not s.any() or not os.path.exists(jp): continue
            im=Image.open(jp); im.draft('RGB',(im.width//4,im.height//4)); A=np.asarray(im.convert('RGB')); h_,w_=A.shape[:2]; o=uv[s]%1.; C_=lin(A[(o[:,1]*h_).astype(int).clip(0,h_-1),(o[:,0]*w_).astype(int).clip(0,w_-1)].astype(float)); L[s]=C_@[.2126,.7152,.0722]; Q[s]=C_[:,[0,2]]; del A,im
        an=np.round(np.arctan2(n[:,1],n[:,0])/(np.pi/12)).astype(int)%24; th=an*np.pi/12; nx,ny=np.cos(th),np.sin(th)
        def key(i,P): # facade strip
            s_=-P[:,0]*ny[i]+P[:,1]*nx[i]; d_=P[:,0]*nx[i]+P[:,1]*ny[i]; return s_,np.stack([an[i],np.floor(d_/8+.5),np.floor(s_/40)],1).astype(np.int64)
        def one(K): return (K[:,0]*4096+K[:,1]+2048)*4096+K[:,2]+2048
        s_,K=key(q,p); K=one(K); uK,iK=np.unique(K,return_inverse=True); o=np.lexsort((L,iK)); c0=np.bincount(iK); e0=np.cumsum(c0); L0=np.maximum(L[o][(e0-c0+.88*(c0-1)).astype(int)],.03); dk=sm(.62,.40,L/L0[iK]); fi=iK.astype(np.int64)*(1<<20)+(np.floor(s_/12).astype(np.int64)%1024)*1024+(np.floor(p[:,2]/8).astype(np.int64)%1024); uf,jf,cn=np.unique(fi,return_inverse=True,return_counts=True); mean=np.bincount(jf,dk)/cn; st=(uf>>20).astype(int); ok=cn>=6
        nf=np.bincount(st[ok],minlength=len(uK)); nd=np.bincount(st[ok],mean[ok]>.72,minlength=len(uK)); zl=np.full(len(uK),1e9); zh=np.full(len(uK),-1e9); np.minimum.at(zl,iK,p[:,2]); np.maximum.at(zh,iK,p[:,2])
        R=sm(.06,.18,nd/np.maximum(nf,1))*((nf>5)&(zh-zl>24)); md=L[o][(e0-c0+.5*(c0-1)).astype(int)]; br=np.bincount(iK,Q[:,1])/np.maximum(np.bincount(iK,Q[:,0]),1e-6)
        R=np.maximum(R,(sm(.90,.98,br)*sm(.33,.27,md)*sm(45,65,zh-zl) if 'tile' in slug else sm(.44,.36,md)*sm(28,40,zh-zl))*(nf>5)) # second sign of glass: tall, darkish and not warmer than grey; for the named office landmarks not pale is enough (gold and silver glass)
        mx,my=np.bincount(iK,p[:,0]-6*nx[q])/c0,np.bincount(iK,p[:,1]-6*ny[q])/c0; mx,my=mx*np.cos(rot)-my*np.sin(rot)+x,mx*np.sin(rot)+my*np.cos(rot)+y; B=np.load(BI,mmap_mode='r'); b=np.nonzero((B['x1']>x-900)&(B['x0']<x+900)&(B['y1']>y-900)&(B['y0']<y+900)&(B['h']>30))[0]; b=np.asarray(B[b])
        if slug in KEEP: R[:]=0
        import sys; sys.path.insert(0,'/home/user/prd-atlas/src/common'); from proj import ll2xy; b['cls']=b['cls'].copy()
        for lo_,la_,r_ in HOMES: hx_,hy_=ll2xy(lo_,la_); b['cls'][(np.hypot((b['x0']+b['x1'])/2-hx_,(b['y0']+b['y1'])/2-hy_)<r_)&(b['cls']!=4)]=1
        for i in np.nonzero(R>0)[0] if 'tile' in slug else (): # homes keep the windows of the photograph
            dx=np.maximum(np.maximum(b['x0']-mx[i],mx[i]-b['x1']),0); dy=np.maximum(np.maximum(b['y0']-my[i],my[i]-b['y1']),0); d=np.hypot(dx,dy)+.02*np.hypot((b['x0']+b['x1'])/2-mx[i],(b['y0']+b['y1'])/2-my[i]); j=d.argmin() if len(d) else 0
            if len(d) and d[j]<15 and b['cls'][j]==1: R[i]=0
        c_=t[ii].mean(1); _,Kf=key(ii,c_); Kf=one(Kf); j=np.searchsorted(uK,Kf).clip(0,len(uK)-1); out[ii]=np.where(uK[j]==Kf,R[j]*255,0)
    os.makedirs(CD,exist_ok=True)
    for o in glob.glob(f'{CD}glz5_{slug}_*.npy'): os.remove(o)
    np.save(f+'.tmp.npy',out); os.replace(f+'.tmp.npy',f); return out
