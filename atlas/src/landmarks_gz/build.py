"""build.py [slug-regex ...] [-s sheet-name] : build models, write npz + index_gz.json, contact sheets out/preview/gz_<sheet>.png"""
import sys,re,json,os,time,importlib,glob,numpy as np
from kit import *; import prev
sys.path.append(A+'/src/common'); import nightdoc   # night light described in sources, shared with landmarks_sz
OUT=A+'/data/models/'; IX=OUT+'index_gz.json'
def mods():
    for f in sorted(glob.glob(os.path.dirname(os.path.abspath(__file__))+'/m_*.py')): importlib.import_module(os.path.basename(f)[:-3])
def build(e):
    M=Mesh(int(hashlib.md5(e['slug'].encode()).hexdigest()[:6],16)); c=Ctx(e); e['fn'](M,c); a=M.arrays()
    x=dict(v=a[0],f=a[1],c=a[2],m=a[3])
    import night; M.e,nn=night.apply(e['slug'],a[0],a[1],a[2],a[3],M.e); M.night=getattr(M,'night',None) or nn
    M.e=np.maximum(M.e,0)                       # -1 marks roof surfaces of shell_fine
    if e['slug'] in nightdoc.R: M.e=nightdoc.faces(e['slug'],a[0],a[1],a[2],a[3],M.e); M.night=nightdoc.note(e['slug'])   # lighting described in a source
    if M.e.any(): x['e']=M.e.astype('f2')
    np.savez_compressed(OUT+e['slug']+'.new.npz',**x); os.replace(OUT+e['slug']+'.new.npz',OUT+e['slug']+'.npz');   # new file: snapshots share the old one by hard link
    e['has_e']=bool(M.e.any()); e['night']=getattr(M,'night',None); return a,c
if __name__=='__main__':
    av=sys.argv[1:]; sh=None; cols=4; W=460
    if '-c' in av: i=av.index('-c'); cols=int(av[i+1]); del av[i:i+2]
    if '-w' in av: i=av.index('-w'); W=int(av[i+1]); del av[i:i+2]
    if '-s' in av: i=av.index('-s'); sh=av[i+1]; del av[i:i+2]
    mods(); idx={d['slug']:d for d in (json.load(open(IX)) if os.path.exists(IX) else [])}; items=[]
    for s,e in REG.items():
        if av and not any(re.search(p,s) for p in av): continue
        t=time.time()
        try: a,c=build(e)
        except Exception as x:
            import traceback; print('FAIL',s,repr(x)); traceback.print_exc(limit=-3); continue
        old=idx.get(s,{}); rep=sorted(set(c.full))
        idx[s]=dict(slug=s,id=0,zh=e['zh'],en=e['en'],lon=round(e['lon'],7),lat=round(e['lat'],7),rot=0,height_m=round(float(e['height'] or a[0][:,2].max()),1),replaces=rep,q=e['q'],sources=e['src'],zref=e['zref'],auto=e['auto'],tris=len(a[1]))
        if e['zref']=='msl': idx[s]['kind']='bridge'
        if e['has_e']: idx[s]['night']=dict(dict(mode='static',palette='',description='accent lighting as designed for the map; extent estimated',sources='',q=2),**(e['night'] or {}))
        print(s,'tris',len(a[1]),'z',a[0][:,2].min().round(1),a[0][:,2].max().round(1),'ext',np.ptp(a[0][:,:2],axis=0).round(),'back %.1f%%'%(100*prev.bad(a[0],a[1])),'%.1fs'%(time.time()-t),flush=True)
        items.append((f"{s}  {e['zh']}  {idx[s]['height_m']} m  {len(a[1])} tris",a,e['view'] if e['view'] is not None else 12))
    json.dump([idx[k] for k in sorted(idx) if k in REG or not REG],open(IX+'.new','w'),ensure_ascii=False,indent=0); os.replace(IX+'.new',IX)
    if sh: prev.sheet(items,A+f'/out/preview/gz_{sh}.png',cols,W,W)
