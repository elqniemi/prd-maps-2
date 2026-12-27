"""lamp_tiles.py [MIN]: night tiles that lose more than MIN (3) lamps by lights_rural_dropped_rows.npy -> data/derived/lights_rural_tiles.json {sheet: {row_col: lamps gone}}; keys row_col as in bld_hidden_tiles.json (tile files are named col_row).
A lamp counts for every tile that its pool of light touches (12 m on the ground); wall_s1…s5 = sections of the wall, wall = each tile once."""
import sys,json,numpy as np,rasterio
A='/home/user/prd-atlas/'; MIN=int(sys.argv[1]) if sys.argv[1:] else 3; r=np.load(A+'data/derived/lights_rural_dropped_rows.npy'); L=np.load(A+'data/staging_edge/lights.npy',mmap_mode='r')[r]; z=np.array([q[0] for q in rasterio.open(A+'data/staging_edge/dem_30.tif').sample(np.c_[L['x'],L['y']].astype(float))],float); z=np.clip(np.nan_to_num(z),0,2000)
a,b=np.radians(12),np.radians(55); x,y=L['x'].astype(float),L['y'].astype(float); U=x*np.cos(a)-y*np.sin(a)+157286.4; V=104857.6-((x*np.sin(a)+y*np.cos(a))*np.sin(b)+z*np.cos(b)); G=json.load(open(A+'src/carto/products/tiles.json')); H=G['grids']; H.update({k:v for k,v in json.load(open(A+'src/renderer/scenes/tiles_wall.json'))['grids'].items() if k!='wall_whole'}); out={}; one={}
for n,g in H.items():
    s=G['tile_px']*g['m_per_px']; run={(q,c) for q,c0,c1 in g['runs'] for c in range(c0,c1+1)}; T={}
    for i in range(len(x)):
        for q in range(int((V[i]-10)//s),int((V[i]+10)//s)+1):
            for c in range(int((U[i]-12)//s),int((U[i]+12)//s)+1):
                if (q,c) in run: T[q,c]=T.get((q,c),0)+1
    k=sorted(t for t,m in T.items() if m>MIN); out[n]={f'{q}_{c}':T[q,c] for q,c in k}; v=[T[t] for t in k]; print(f'{n:12s} tiles {len(k):4d} of {len(run):4d}, more than 10 lamps {sum(m>10 for m in v):4d}, more than 30 {sum(m>30 for m in v):4d}, lamps on the sheet {sum(T.values()):6d}')
json.dump(out,open(A+'data/derived/lights_rural_tiles.json','w'))
