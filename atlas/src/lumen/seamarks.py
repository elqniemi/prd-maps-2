"""seamarks.py: buoys, beacons and small harbour lights from OpenStreetMap (seamark:*, q 1 place, type, colours, light colour).
python3 seamarks.py writes data/derived/seamarks.parquet; draw() puts them into a scene: body after the mapped shape and colours, size by rule (q 3), light in its mapped colour."""
import numpy as np,sys
A='/home/user/prd-atlas/'; OUT=A+'data/derived/seamarks.parquet'
def make():
    import osmium,pandas as pd,subprocess,tempfile,os; sys.path.insert(0,A+'src/common'); from proj import ll2xy
    f=tempfile.mktemp(suffix='.osm.pbf'); subprocess.run(['osmium','tags-filter',A+'data/raw/osm/prd.osm.pbf','n/seamark:type','-o',f],check=True); R=[]
    class H(osmium.SimpleHandler):
        def node(s,n):
            t={k.k:k.v for k in n.tags}; k=t.get('seamark:type','')
            if not k.startswith(('buoy','beacon','light','mooring')) or k=='light_major': return      # lighthouses stand in the point layer
            g=lambda a:t.get(f'seamark:{k}:{a}',''); x,y=ll2xy(n.location.lon,n.location.lat); R.append(dict(x=float(x),y=float(y),kind=k,colour=g('colour'),pattern=g('colour_pattern'),shape=g('shape') or (t.get('seamark:mooring:category','') if k=='mooring' else ''),category=g('category'),top=t.get('seamark:topmark:shape',''),topcol=t.get('seamark:topmark:colour',''),light=t.get('seamark:light:colour',''),lh=t.get('seamark:light:height',''),name=t.get('seamark:name','')))
    H().apply_file(f); os.remove(f); d=pd.DataFrame(R).drop_duplicates(['x','y','kind']); d.to_parquet(OUT); print(len(d),d.kind.value_counts().to_dict())
COL=dict(red=(.55,.03,.025),green=(.02,.26,.10),yellow=(.75,.50,.03),white=(.78,.78,.76),black=(.03,.03,.032),orange=(.70,.22,.03)); COL['']=(.62,.40,.05)
LI=dict(red=(1.9,.12,.05),green=(.10,1.45,.55),yellow=(1.45,.95,.15),white=(1.1,1.0,.86),blue=(.15,.4,1.9))
def draw(c,far=2500.):
    """c: add, pm, LG, ldtype, O, C, zat"""
    import vessels,pandas as pd; d=pd.read_parquet(OUT); O,C=c['O'],c['C']; X,Y=d.x.to_numpy()-O[0],d.y.to_numpy()-O[1]; k=np.nonzero(np.hypot(X-C[0],Y-C[1])<far)[0]; L=[]; nb=0
    for i in k:
        r=d.iloc[i]; x,y=X[i],Y[i]; cs=[q for q in r.colour.split(';') if q in COL] or (['yellow'] if r.kind=='mooring' else ['']); land=r.kind.startswith(('light','beacon')); z0=max(float(c['zat'](x,y)[0]),0.) if land else c.get('sea',.35)      # floats on the water plane of the scene
        T_,K_,hl=vessels.buoy(c['pm'],r); c['add']((np.asarray(T_)+[x,y,z0]).astype('f4'),0,np.asarray(K_)); lx=.55 if r.kind=='mooring' or r['shape'] in('barrel','super-buoy') else 0.
        nb+=1
        for m,q in enumerate([q for q in r.light.split(';') if q in LI][:1]): L.append((x+lx,y,z0+hl,*LI[q]))
    if L: q=np.zeros(len(L),c['ldtype']); L=np.array(L); q['p']=L[:,:3]; q['e']=L[:,3:]; q['n'][:,2]=-1; q['k']=2; q['r']=.12; c['LG'].append(q)
    return nb,len(L)
if __name__=='__main__': make()
