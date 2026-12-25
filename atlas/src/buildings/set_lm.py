"""Sets bld_items.lm (atomic): items named in a landmark's `replaces` (Overture id / LandsD CSUID) and items whose footprint is >=70 % covered by the landmark mesh.
Uses data/models/index.json, else all index_*.json. Entries with id 0 get 3001.. in slug order. Writes data/derived/bld_lm.json {slug:id} . Rerun after index changes."""
import json,glob,os,numpy as np,pyarrow.parquet as pq,pyarrow as pa,pyarrow.compute as pc,sys
from PIL import Image,ImageDraw
A='/home/user/prd-atlas'; D=A+'/data/derived/'; sys.path.insert(0,A+'/src/common'); from proj import ll2xy
def entries():
    ps=[A+'/data/models/index.json'] if os.path.exists(A+'/data/models/index.json') else sorted(glob.glob(A+'/data/models/index_*.json')); E={}
    for p in ps:
        J=json.load(open(p)); 
        for e in (J if isinstance(J,list) else list(J.values())): E[e['slug']]=e
    n=3000; o={}
    for s in sorted(E):
        i=int(E[s].get('id') or 0)
        if not i: n+=1; i=n
        o[s]=i
    return E,o
def run():
    E,ID=entries(); I=np.load(D+'bld_items.npy'); R=np.load(D+'bld_rings.npy',mmap_mode='r'); V=np.load(D+'bld_verts.npy',mmap_mode='r'); T=np.load(D+'bld_tiles.npy'); T_=pq.read_table(D+'bld_ids.parquet',columns=['oid','csuid']); I['lm']=0; a=b=0
    keys=[];vals=[]
    for s,e in E.items():
        for k in(e.get('replaces') or []): keys.append(str(k)); vals.append(ID[s])
    vals=np.array(vals)
    for c in('oid','csuid'):
        ix=pc.index_in(T_[c],pa.array(keys,pa.string())); m=pc.is_valid(ix).to_numpy(zero_copy_only=False); I['lm'][m]=vals[ix.filter(ix.is_valid()).to_numpy()]; a+=int(m.sum())
    for s,e in E.items():
        p=f'{A}/data/models/{s}.npz'
        if not os.path.exists(p): continue
        try: z=np.load(p); v,f=z['v'].astype(float),z['f']
        except Exception: continue
        if not len(f) or e.get('kind')=='bridge' or 'bridge' in s: continue
        x,y=map(float,ll2xy(e['lon'],e['lat'])); lo=v[:,:2].min(0)-2; hi=v[:,:2].max(0)+2; g=max(0.5,float((hi-lo).max())/3000); w,h=((hi-lo)/g).astype(int)+1; im=Image.new('1',(int(w),int(h)),0); d=ImageDraw.Draw(im); t=v[f][:,:,:2]; t=(t-lo)/g
        for q in t.reshape(-1,6).tolist(): d.polygon(q,fill=1)
        M=np.asarray(im); top=v[:,2].max(); bx=(x+lo[0],y+lo[1],x+hi[0],y+hi[1]); i0,i1=[int(np.clip((c+150000)//2000,0,142)) for c in(bx[0]-400,bx[2]+400)]; j0,j1=[int(np.clip((c+120000)//2000,0,119)) for c in(bx[1]-400,bx[3]+400)]
        for j in range(j0,j1+1):
            st=T[j,i0,0]; en=T[j,i1].sum(); q=I[st:en]; 
            for k in st+np.nonzero((q['lm']==0)&(q['x1']>bx[0])&(q['x0']<bx[2])&(q['y1']>bx[1])&(q['y0']<bx[3])&(q['h']<=top*1.15+15))[0]:
                r=R[I['ring0'][k]]; c=(np.asarray(V[r[0]:r[0]+r[1]],float)-[x+lo[0],y+lo[1]])/g; a0=np.floor(c.min(0)).astype(int); a1=np.ceil(c.max(0)).astype(int)+1; w1=Image.new('1',tuple((a1-a0).tolist()),0); ImageDraw.Draw(w1).polygon([tuple(u) for u in (c-a0).tolist()],fill=1); B=np.asarray(w1); n=B.sum()
                s0=np.maximum(a0,0); s1=np.minimum(a1,[M.shape[1],M.shape[0]])
                if (s1<=s0).any() or not n: continue
                if (B[s0[1]-a0[1]:s1[1]-a0[1],s0[0]-a0[0]:s1[0]-a0[0]]&M[s0[1]:s1[1],s0[0]:s1[0]]).sum()>=0.7*n: I['lm'][k]=ID[s]; b+=1
    with open(D+'bld_items.npy.tmp','wb') as fo: np.save(fo,I)
    os.replace(D+'bld_items.npy.tmp',D+'bld_items.npy'); json.dump(ID,open(D+'bld_lm.json','w'),indent=0); got=set(np.unique(I['lm']).tolist()); print('landmarks',len(E),'items by id',a,'by overlap',b,'landmarks without any item',[s for s in E if ID[s] not in got][:60])
if __name__=='__main__': run()
