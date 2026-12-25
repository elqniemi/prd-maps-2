"""q.py 'name-regex' [lon lat r] : look up footprints"""
import duckdb,sys,re,numpy as np
from shapely import wkb
sys.path.insert(0,"/home/user/prd-atlas/src/common"); from proj import ll2xy
import shapely
def _tr(g): return shapely.transform(g,lambda p:np.c_[ll2xy(p[:,0],p[:,1])])
A="/home/user/prd-atlas/data/raw/landmarks_gz/"
c=duckdb.connect()
def show(w,n=80):
    for r in c.execute(f"select id,name,height,num_floors,class,has_parts,rid,g from '{A}gz_bld.parquet' where {w} limit {n}").fetchall():
        g=_tr(wkb.loads(bytes(r[7]))); lo=wkb.loads(bytes(r[7])).centroid
        m=np.array(g.minimum_rotated_rectangle.exterior.coords); e=np.diff(m[:3],axis=0); L=np.hypot(*e.T); k=L.argmax()
        print(r[0][:8],r[1],'h',r[2],r[3],(r[4] or '')[:6],'P' if r[5] else '',f"{lo.x:.5f},{lo.y:.5f} A{g.area:.0f} {L[k]:.0f}x{L[1-k]:.0f}@{np.degrees(np.arctan2(*e[k][::-1]))%180:.0f} n{len(g.exterior.coords) if g.geom_type=='Polygon' else g.geom_type}")
if __name__=="__main__":
    a=sys.argv
    if len(a)==2: show(f"regexp_matches(name,'{a[1]}')")
    else:
        lo,la,r=map(float,a[2:5]); d=r/111000
        w=f"x1>{lo-d*1.08} and x0<{lo+d*1.08} and y1>{la-d} and y0<{la+d}"
        if a[1]!='.': w+=f" and regexp_matches(name,'{a[1]}')"
        show(w,300)
