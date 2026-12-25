"""helper: size/axis of bridge polygons and mapped supports near them"""
from kit import *
import duckdb,sys
P=f"{A}/data/raw/landmarks_gz/infrastructure.parquet"
def geo(i):
    r=duckdb.sql(f"select geometry from '{P}' where id like '{i}%'").fetchall(); return shapely.transform(wkb.loads(bytes(r[0][0])),lambda p:np.c_[ll2xy(p[:,0],p[:,1])])
if __name__=='__main__':
    sup=[(i[:8],c,shapely.transform(wkb.loads(bytes(g)),lambda p:np.c_[ll2xy(p[:,0],p[:,1])])) for i,c,g in duckdb.sql(f"select id,class,geometry from '{P}' where class='bridge_support'").fetchall()]
    for a_ in sys.argv[1:]:
        n,i=a_.split('='); g=geo(i); g0=g if g.geom_type[:5]!='Multi' else max(g.geoms,key=lambda q:q.area+q.length)
        if g0.geom_type=='Polygon':
            q=np.array(g0.minimum_rotated_rectangle.exterior.coords)[:4]; a,b=np.hypot(*(q[1]-q[0])),np.hypot(*(q[2]-q[1])); u=(q[1]-q[0])/a if a>b else (q[2]-q[1])/b
        else: q=np.array(g0.coords); a=np.hypot(*(q[-1]-q[0])); u=(q[-1]-q[0])/a; b=0
        ce=np.array(g0.centroid.coords[0]); near=[(j,round(float((np.array(s.centroid.coords[0])-ce)@u)),round(s.area)) for j,c,s in sup if s.distance(g0)<15]
        print(n,g.geom_type,'L',round(max(a,b)),'W',round(min(a,b)),'az',round(np.degrees(np.arctan2(u[1],u[0]))%180,1),'cen',[round(float(v)) for v in ce],'sup',sorted(near,key=lambda t:t[1]))
