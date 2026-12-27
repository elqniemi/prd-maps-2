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
def lathe(prof,n=20):
    """side and top of a turned body; profile [(r,z)...]; also gives the segment and the height of every face"""
    a=np.linspace(0,2*np.pi,n+1); T=[];S=[];Z=[]
    for (r0,z0),(r1,z1) in zip(prof[:-1],prof[1:]):
        for i in range(n):
            q=[(r0*np.cos(a[i]),r0*np.sin(a[i]),z0),(r0*np.cos(a[i+1]),r0*np.sin(a[i+1]),z0),(r1*np.cos(a[i+1]),r1*np.sin(a[i+1]),z1),(r1*np.cos(a[i]),r1*np.sin(a[i]),z1)]
            for t in((0,1,2),(0,2,3)): T.append([q[k] for k in t]); S.append(i); Z.append((z0+z1)/2)
    return np.array(T,float),np.array(S),np.array(Z)
def draw(c,far=2500.):
    """c: add, pm, LG, ldtype, O, C, zat"""
    import pandas as pd; d=pd.read_parquet(OUT); O,C=c['O'],c['C']; X,Y=d.x.to_numpy()-O[0],d.y.to_numpy()-O[1]; k=np.nonzero(np.hypot(X-C[0],Y-C[1])<far)[0]; L=[]; nb=0
    for i in k:
        r=d.iloc[i]; x,y=X[i],Y[i]; cs=[q for q in r.colour.split(';') if q in COL] or (['yellow'] if r.kind=='mooring' else ['']); land=r.kind.startswith(('light','beacon')); z0=max(float(c['zat'](x,y)[0]),0.) if land else 0.
        if r.kind.startswith('light') and r.kind!='light_float': P=[(.16,0),(.14,3.6),(0,3.62)]; hl=3.9; cs=['white'] if cs==[''] else cs      # post on a pier or breakwater
        elif land: P=[(.35,0),(.28,4.2),(0,4.25)]; hl=4.6
        elif r.kind=='mooring' or r['shape'] in('barrel','super-buoy'): P=[(1.35,-.3),(1.5,.2),(1.5,.95),(1.2,1.25),(0,1.3)]; hl=1.5
        elif r['shape']=='conical': P=[(1.25,-.3),(1.3,.5),(.75,1.4),(.25,3.1),(0,3.2)]; hl=3.5
        elif r['shape']=='can': P=[(1.25,-.3),(1.3,.5),(.9,.9),(.85,2.8),(0,2.85)]; hl=3.2
        else: P=[(1.3,-.3),(1.4,.35),(1.3,.8),(.55,1.0),(.42,3.0),(.5,3.05),(0,3.1)]; hl=3.5                                  # pillar and what is not known
        P2=[P[0]]
        for a,b in zip(P[:-1],P[1:]): m=max(1,int(np.ceil(abs(b[1]-a[1])/.35))); P2+=[(a[0]+(b[0]-a[0])*q/m,a[1]+(b[1]-a[1])*q/m) for q in range(1,m+1)]
        T,S,Z=lathe(P2); top=P[-1][1]; j=((S*len(cs)*3)//20)%len(cs) if r.pattern=='vertical' else np.minimum((Z/top*(len(cs) if r.kind!='buoy_isolated_danger' else 3)).clip(0).astype(int),99)%len(cs)
        parts=[(T,np.array(cs)[j])]
        tc=[q for q in r.topcol.split(';') if q in COL and q] or [cs[0]]
        if r.kind=='buoy_safe_water' or 'sphere' in r.top: parts.append((lathe([(0,hl+.15),(.26,hl+.3),(.36,hl+.5),(.26,hl+.7),(0,hl+.85)],12)[0],'red' if r.kind=='buoy_safe_water' else tc[0]))
        elif 'x-shape' in r.top:
            for s in(-1,1): q=np.array([[-.38,0,hl+.12],[.38,0,hl+.88]])*[s,1,1]; w=np.array([.05,0,-.05*s])+[0,0,0]; a,b=q; parts.append((np.array([[a-w,a+w,b+w],[a-w,b+w,b-w]]),tc[0]))
        for T_,c_ in parts:
            c_=np.broadcast_to(np.asarray(c_),(len(T_),))
            for u in np.unique(c_): c['add']((T_[c_==u]+[x,y,z0]).astype('f4'),0,c['pm'](COL[str(u)],(0,0,0)))
        nb+=1
        for m,q in enumerate([q for q in r.light.split(';') if q in LI][:1]): L.append((x,y,z0+hl-.05,*LI[q]))
    if L: q=np.zeros(len(L),c['ldtype']); L=np.array(L); q['p']=L[:,:3]; q['e']=L[:,3:]; q['n'][:,2]=-1; q['k']=2; q['r']=.12; c['LG'].append(q)
    return nb,len(L)
if __name__=='__main__': make()
