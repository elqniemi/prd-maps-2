"""view_tiles.py VIEW SHEET [MB of photographs]: official Lands Department building models of one more sheet for the perspective views only.
Uses the tools of src/landmarks_hk (tilefetch, tiles, dupfaces). Result: data/derived/views_models/hk_tile_<sheet>.npz + texture pages and one entry in data/derived/views_models/index_views.json
(field `rows`: footprints of bld_items.npy that the models replace). data/models and its index stay as they are, so the maps do not change. A camera asks for the tiles with the key `viewtiles`: [sheets].
Photographs: whole facade photographs of the buildings with the largest visible area in VIEW, up to the given number of MB (300); the others get wall colours sampled from the photograph and drawn windows.
Raw files are deleted after the sheet; nothing is fetched while less than 6 GB are free."""
import sys,os,json,shutil,math,glob,fcntl; vn,sh=sys.argv[1:3]; LIM=float(sys.argv[3])*1e6 if len(sys.argv)>3 else 3e8; CAP=9e7; sys.argv=['x']
A='/home/user/prd-atlas/'; sys.path[:0]=[A+'src/landmarks_hk',A+'src/common']; VM=A+'data/derived/views_models/'
from kit import *
import numpy as np,rasterio,pyarrow.parquet as pq
import fetch3d as F,tilefetch as TF,lsd_build as l,tiles,visible as vi,dupfaces as d
A='/home/user/prd-atlas/'     # kit has its own A
s='hk_tile_'+sh.lower().replace('-','_'); ST=A+f'data/tmp_views/vt_{sh}/'; RI=l.IDX; RO=l.OUT
def room(): q=os.statvfs(A); f=q.f_bavail*q.f_frsize/1e9; assert f>6,f'only {f:.1f} GB free'; return f
def seen():
    """picture area (pixels at 7680 px width) of every building outline, hidden by all others and the terrain"""
    V=dict(json.load(open(vi.V_+'default.json')),**json.load(open(f'{vi.V_}cams/{vn}.json'))); C=np.array(ll2xy(V['lon'],V['lat']),float); lk=np.array(ll2xy(*V['look'][:2]),float)-C; R=min(V['range'],7000); W=vi.W
    zc=V['z'] if 'z' in V else V.get('h',30)
    hd=math.atan2(*lk); el=0. if V.get('level') else math.atan2(V['look'][2]-zc,np.hypot(*lk)); f=np.array([math.sin(hd)*math.cos(el),math.cos(hd)*math.cos(el),math.sin(el)]); r=np.array([math.cos(hd),-math.sin(hd),0.]); u=np.cross(r,f); q=W/2/math.tan(math.radians(V['hfov'])/2); H=int(W/V.get('aspect',2.))
    T,I,ids=vi.boxes(l.ld(),C,R); G=vi.ground(C,R); T=np.concatenate([T,G])-[0,0,zc]; I=np.r_[I,np.full(len(G),-1)]; z=T@f; k=(z>8).all(1); T,I,z=T[k],I[k],z[k]
    P=np.stack([W/2+q*(T@r)/z,V.get('cy',.5)*H-q*(T@u)/z,1/z],-1); zb=np.zeros((H,W)); ib=np.full((H,W),-2,np.int64); vi.ras(P,I,H,W,zb,ib); a,n=np.unique(ib[ib>=0],return_counts=True); o={}
    for j,x in zip(a,n): o[ids[j]]=o.get(ids[j],0)+int(x)*4
    return o,C,7680/2/math.tan(math.radians(V['hfov'])/2),{str(i)[:10] for i in ids}
room(); vis,C,fpx,KN=seen(); sel=json.load(open(F.R+'select.json')); skip={q[1] for L in sel.values() for q in L}; PRJ=F.R+'prio.json'; M=F.models('ind',sh)
size={i:sum(m[2] for m in L if m[0].lower().endswith('.jpg')) for i,L in M.items()}; px={i:vis.get(i[1:11],0) if i[1:11] in KN else 100000 for i in M if i[0]=='B' and i not in skip}; print('models without an outline (taken as visible):',[i for i in px if i[1:11] not in KN]); print(sh,len(M),'models, visible',sum(v>0 for v in px.values()),'area',round(sum(px.values())/1e6,2),'Mpx',flush=True)
TF.sheet(sh,skip); pk=F.R+f'pack/{sh}.pkl'; assert os.path.exists(pk); u=0; pick=[]
for i in sorted(px,key=lambda i:-px[i]/(size[i]/1e6+.5)**.35):
    if px[i]<2500 or size[i]>CAP or u+size[i]>LIM: continue
    u+=size[i]; pick.append(i)
print('photographs of',len(pick),'buildings',round(u/1e6),'MB,',round(100*sum(px[i] for i in pick)/max(sum(px.values()),1)),'% of the visible area; too large:',[(i,round(size[i]/1e6),px[i]) for i in px if size[i]>CAP and px[i]>2500],flush=True)
for i in pick:
    room(); p=f'{F.R}photo/{sh}/{i}'; os.makedirs(p,exist_ok=True)
    if os.path.exists(p+'/ok'): continue
    try:
        for m in M[i]:
            if m[0].lower().endswith('.jpg'): e=m[4]+30+len(m[0].encode())+64+m[2]; r=TF.rng('ind',sh,m[4],e); open(f'{p}/{os.path.basename(m[0])}','wb').write(TF.member(r,m[4],m))
        open(p+'/ok','w').close()
    except Exception as x: print('SKIP',i,type(x).__name__,str(x)[:60],flush=True); shutil.rmtree(p,ignore_errors=True)
print('photographs loaded',flush=True)
if os.environ.get('LOAD'): sys.exit()     # LOAD=1: only the downloads (light, waits for the net); the second call builds
# ---- build in a staging folder; density of the texture pages after this camera
import official; official.EXACT=True; shutil.rmtree(ST,ignore_errors=True); os.makedirs(ST); os.makedirs('/tmp/prd/lhk',exist_ok=True); l.OUT=tiles.OUT=d.O=ST; l.IDX=ST+'index_hk.json'; json.dump([],open(l.IDX,'w')); tiles.CM[:]=[{i:{vn:v} for i,v in px.items()},(vn,C,fpx)]
tiles.build(sh); e=json.load(open(l.IDX))[0]; J=[x for x in json.load(open(RI)) if x['slug']!=s]; VI=VM+'index_views.json'; JV=[x for x in (json.load(open(VI)) if os.path.exists(VI) else []) if x['slug']!=s]
g=d.geo(e); n=len(g[0]); q=np.round(np.c_[g[0]*20,g[2]*4]).astype(np.int64); po=np.argsort(~g[3],kind='stable'); _,first=np.unique(q[po],axis=0,return_index=True); k=np.ones(n,bool); k[po[first]]=False; rm=k&(g[1]>.005); lo,hi=g[0].min(0)-.1,g[0].max(0)+.1
for L,R_ in((J,RO),(JV,VM)):
    d.O=R_
    for x in L:
        o=np.array(ll2xy(x['lon'],x['lat'])); b=x['bbox']
        if o[0]+b[0]>hi[0] or o[0]+b[3]<lo[0] or o[1]+b[1]>hi[1] or o[1]+b[4]<lo[1]: continue
        h=d.geo(x); i=np.nonzero(~rm)[0]; w=d.same([a[i] for a in g[:3]],h[:3],.08); m=i[w>=0]; rm[m]=True; print('neighbour',x['slug'],'equal faces',len(m))
d.O=ST; e['tris']=d.drop(e,rm) if rm.any() else e['tris']; own={r for f in glob.glob(RO+'index*.json') for x in json.load(open(f)) for r in x.get('replaces') or []}; e['replaces']=[r for r in e['replaces'] if r not in own]
t=pq.read_table(A+'data/derived/bld_ids.parquet',columns=['oid','i']); S=set(e['replaces']); oi=t['oid'].to_pylist(); ii=t['i'].to_pylist(); e['rows']=[int(b) for a,b in zip(oi,ii) if a in S]; e['view']=vn; e['kind']='tile'
z=np.load(ST+s+'.npz'); T=z['v'][z['f']][:,:,:2].mean(1)+np.round(ll2xy(e['lon'],e['lat']),1); b=tiles.ll_box(sh); out=np.maximum.reduce([b[0]-T[:,0],T[:,0]-b[2],b[1]-T[:,1],T[:,1]-b[3]]); print('CHECK finite',bool(np.isfinite(z['v']).all()),'faces outside the sheet',int((out>5).sum()),'most',round(float(out.max()),1),'m, faces',len(z['f']),'footprints replaced',len(e['rows']),'of',len(e['replaces']),flush=True)
for i in range(e['tex']): shutil.copy(f'{ST}{s}_t{i}.jpg',VM)
shutil.copy(ST+s+'.npz',VM+s+'.npz.tmp'); os.replace(VM+s+'.npz.tmp',VM+s+'.npz'); json.dump(JV+[e],open(VI+'.tmp','w'),ensure_ascii=False); os.replace(VI+'.tmp',VI)
shutil.rmtree(ST); shutil.rmtree(f'{F.R}photo/{sh}',ignore_errors=True); os.remove(pk); print('VIEWTILE',s,'free',round(room(),1),'GB')
