"""Official platform roofs of elevated Hong Kong stations for the views -> data/derived/views_models/cover_<name>.npz
station_cover.py NAME SHEET MODEL_ID BUILDING_ROW
station_cover.py NAME SHEET MODEL_ID BUILDING_ROW whole ROOF_FROM   the whole model, for stations that are modelled open under the roof (Sha Tin Wai); ROOF_FROM = height above mean sea level from which faces count as roof
Source: building model of the station in the LandsD 3D Visualisation Map. Taken unchanged: every face of the roof slab (top, fascia, underside of the overhang, raised strip). The model fills the room under the roof
with a solid body, so the inner part of the underside is closed here at the height of the overhang, and the edge at both ends. Faces below the roof are not used: tracks and platforms come from the rail module."""
import sys,os,numpy as np,shapely,tempfile; A='/home/user/prd-atlas/'; sys.path[:0]=[A+'src/landmarks_hk',A+'src/common']; import fetch3d as F, gltf, mapbox_earcut as earcut
def main(name,sheet,mid,row):
    F.index('nt')
    with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as T:
        import shutil; F.R=T+'/'; os.makedirs(T+'/nt'); d=A+f'data/raw/rail/lsd3d/nt/{sheet}.dir'; shutil.copy(d,T+'/nt/') if os.path.exists(d) else None
        F.get('nt',sheet,[mid]); t=np.concatenate([gltf.toprd(q['v'])[q['f']] for q in gltf.read(T+f'/nt/{sheet}/{mid}')]).astype(float); t[...,2]-=1.23
    zt=t[...,2].max(); n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); a=np.linalg.norm(n,axis=1); t,n,a=t[a>1e-6],n[a>1e-6],a[a>1e-6]; dn=(n[:,2]<-.9*a)&(t[...,2].min(1)>zt-2.5); under=float(np.median(t[dn][...,2]))
    r=t[t[...,2].min(1)>under-.12]; up=r[np.abs(np.cross(r[:,1]-r[:,0],r[:,2]-r[:,0])[:,2])>1e-4]; g=shapely.polygons(np.concatenate([up[:,:,:2],up[:,:1,:2]],1)); P=shapely.unary_union(shapely.buffer(g[shapely.area(g)>1e-3],.02)).buffer(-.02); P=max(P.geoms,key=lambda k:k.area) if hasattr(P,'geoms') else P; P=shapely.Polygon(P.exterior).simplify(.03)
    v=np.array(shapely.geometry.polygon.orient(P).exterior.coords)[:-1]; k=np.asarray(earcut.triangulate_float64(v,np.array([len(v)],'u4'))).reshape(-1,3); lid=np.c_[v,np.full(len(v),under-.01)][k[:,::-1]]
    ua=n[:,2]>.9*a; ua&=t[...,2].min(1)>under+.1; hz=t[ua][...,2].mean(1); o_=np.argsort(hz); e=float(hz[o_][np.searchsorted(np.cumsum(a[ua][o_]),a[ua].sum()/2)]); q=np.array(P.buffer(-.01,join_style=2).exterior.coords); L=lambda k,h: np.c_[k,np.full(len(k),h)]; b0,b1,c0,c1=L(q[:-1],under),L(q[1:],under),L(q[:-1],e-.01),L(q[1:],e-.01); lid=np.concatenate([lid,np.stack([b0,b1,c1],1),np.stack([b0,c1,c0],1)])     # edge closed all round: at the ends the solid body of the model takes its place
    o=A+f'data/derived/views_models/cover_{name}.npz'; np.savez(o,t=np.concatenate([r,lid]),ring=v,under=under,top=zt,bld=int(row),src=f'LandsD 3D Visualisation Map, sheet {sheet}, model {mid}'); print(name,'faces',len(r),'area',round(P.area),'underside',round(under,2),'top',round(zt,2),'z in m above mean sea level')
def whole(name,sheet,mid,row,zr):
    F.index('nt'); zr=float(zr)
    with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as T:
        import shutil; F.R=T+'/'; os.makedirs(T+'/nt'); d=A+f'data/raw/rail/lsd3d/nt/{sheet}.dir'; shutil.copy(d,T+'/nt/') if os.path.exists(d) else None
        F.get('nt',sheet,[mid]); t=np.concatenate([gltf.toprd(q['v'])[q['f']] for q in gltf.read(T+f'/nt/{sheet}/{mid}')]).astype(float); t[...,2]-=1.23
    n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); a=np.linalg.norm(n,axis=1); t,n,a=t[a>1e-6],n[a>1e-6],a[a>1e-6]; r=t[...,2].min(1)>zr; k=r&(np.abs(n[:,2])>.5*a); P=shapely.unary_union(shapely.buffer(shapely.polygons(t[k][:,:,:2]),.05)); P=max(P.geoms,key=lambda q:q.area) if hasattr(P,'geoms') else P; v=np.array(shapely.Polygon(P.exterior).simplify(.05).exterior.coords)[:-1]; dn=r&(n[:,2]<-.9*a); under=float(np.sort(t[dn][...,2].mean(1))[int(.1*dn.sum())])
    o=A+f'data/derived/views_models/cover_{name}.npz'; np.savez(o,t=t,roof=r,whole=1,ring=v,under=under,top=t[...,2].max(),bld=int(row),src=f'LandsD 3D Visualisation Map, sheet {sheet}, model {mid}'); print(name,'faces',len(t),'roof area',round(P.area),'underside',round(under,2),'top',round(t[...,2].max(),2),'z in m above mean sea level')
if __name__=='__main__': whole(*sys.argv[1:5],sys.argv[6]) if sys.argv[5:6]==['whole'] else main(*sys.argv[1:5])
