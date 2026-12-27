"""noshop.py: areas whose buildings never get shop fronts by rule: government, courts, police, fire, military, religious, schools, hospitals, museums, libraries, theatres, historic monuments, villas.
Run once: python3 src/lumen/noshop.py  reads the OpenStreetMap extract and writes data/derived/noshop.parquet (polygon as WKB in map metres, name, reason). Rows with the reason 'mall' are shopping centres and department stores, for signs_inside.py. Rows 'utility' are ventilation buildings, substations, pumping and sewage works: no shops and no rooms, plain walls with louvres. Only polygons count: a chapel or a clinic
mapped as a point may be a flat above real shops. mask(x, y) = number of the area at each point or -1."""
import os,re,numpy as np
A='/home/user/prd-atlas/'; F=A+'data/derived/noshop.parquet'
GROUNDS=[(47140.,-68734.,120.,'Government House')]
BL={'government','public','civic','church','cathedral','chapel','temple','mosque','synagogue','shrine','monastery','religious','school','university','college','kindergarten','hospital','museum','palace','villa','detached','bungalow','dormitory','barracks','fire_station','military','pagoda','fort','castle','gatehouse','courthouse','prison','police','library'}
AM={'courthouse','townhall','place_of_worship','school','kindergarten','university','college','hospital','police','fire_station','prison','library','embassy','monastery','theatre','arts_centre','public_building','community_centre','music_school','crematorium','grave_yard'}
UT=re.compile(r'ventilation|sub-?station|pumping|sewage|waste ?water|water (treatment|works)|switching station|通風|通风|變電|变电|配電|配电|泵房|泵站|抽水|污水|濾水|水厂|水廠',re.I)
def why(t):
    g=t.get; b=g('building'); n=(g('name') or '')+' '+(g('name:en') or '')
    if g('power') in('substation','plant') and not(b in('office','commercial','residential','apartments')) or g('man_made') in('pumping_station','wastewater_plant','water_works') or g('man_made')=='shaft' and b or b and (g('service') in('ventilation','power') or b in('transformer_tower','substation','electricity','power_substation') or g('pumping_station')=='yes' or g('substance')=='sewage'): return 'utility'
    if b and b not in('office','commercial','residential','apartments') and UT.search(n): return 'utility'
    if g('building') in BL: return 'building='+g('building')
    if g('amenity') in AM: return 'amenity='+g('amenity')
    if g('office') in('government','diplomatic','consulate','military'): return 'office='+g('office')
    if g('government') or g('diplomatic'): return 'government'
    if g('tourism') in('museum','gallery'): return 'tourism='+g('tourism')
    if g('historic') and g('historic') not in('district','city_gate'): return 'historic='+g('historic')
    if g('heritage') and g('building'): return 'heritage'
    if g('military') or g('landuse') in('military','religious','education'): return 'landuse/military'
def write():
    import osmium,shapely,sys,pandas as pd; sys.path.insert(0,A+'src/common'); from proj import ll2xy
    fab=osmium.geom.WKBFactory(); R=[]
    class H(osmium.SimpleHandler):
        def area(s,a):
            t=dict(a.tags); w='mall' if t.get('shop') in('mall','department_store') or t.get('building') in('mall','department_store') or t.get('amenity')=='marketplace' and t.get('building') else why(t)
            if not w or t.get('building')=='no': return
            try: g=shapely.from_wkb(bytes.fromhex(fab.create_multipolygon(a)))
            except Exception: return
            g=shapely.transform(g,lambda q: np.stack(ll2xy(q[:,0],q[:,1]),1))
            if g.area<4e6: R.append((shapely.to_wkb(g),t.get('name:en') or t.get('name') or '',t.get('name') or '',w,g.area))
    H().apply_file(A+'data/raw/osm/prd.osm.pbf',locations=True); pd.DataFrame(R,columns=['wkb','en','name','why','area']).to_parquet(F); print(len(R))
class Mask:
    def __init__(s,x0,y0,x1,y1,only=None):
        import shapely,pandas as pd; d=pd.read_parquet(F); g=shapely.from_wkb(d['wkb'].values); b=shapely.bounds(g); k=(d['why'].values!='mall' if only is None else np.isin(d['why'].values,[only] if isinstance(only,str) else list(only))&(d['area'].values<4e5))&(b[:,0]<x1)&(b[:,2]>x0)&(b[:,1]<y1)&(b[:,3]>y0); s.d=d[k].reset_index(drop=True); s.g=shapely.buffer(shapely.make_valid(g[k]),np.where(d['area'].values[k]>800,7.,3.))   # models reach beyond the mapped outline: verandas, steps
        for (px,py,r,nm) in GROUNDS if only is None else ():       # grounds with several houses, only the main one is mapped by name
            if x0<px<x1 and y0<py<y1: s.g=np.append(s.g,shapely.Point(px,py).buffer(r)); s.d=pd.concat([s.d,pd.DataFrame([dict(en=nm,name=nm,why='grounds',area=0.)])],ignore_index=True)
        s.t=shapely.STRtree(s.g); s.hit={}
    def __call__(s,x,y):
        import shapely; o=np.full(len(x),-1)
        if len(s.g) and len(x): p,q=s.t.query(shapely.points(x,y),predicate='within'); o[p]=q
        return o
    def note(s,i):
        for k in np.unique(i[i>=0]): s.hit[int(k)]=s.hit.get(int(k),0)+int((i==k).sum())
    def names(s): return sorted({(s.d['en'][k] or s.d['name'][k] or '(without name)')+' ['+s.d['why'][k]+']' for k in s.hit})
if __name__=='__main__': write()
