"""Complete redraw of city sheets: day and night for every tile (open water without anything on it keeps its old pictures if there are any), middle of the sheet first, tone on. Scenes T/s2_<sheet>_{b,c}.json -> out/tiles/city_new"""
import json,sys,subprocess,os
A='/home/user/prd-atlas/'; T=A+'data/tmp_renderer/'; sys.path.insert(0,A+'src/renderer'); import part
G=json.load(open(A+'src/carto/products/tiles.json'))['grids']; N=A+'out/tiles/city_new/'; O=A+'out/tiles/city/base/'; res=json.load(open(T+'sheets2.json')) if os.path.exists(T+'sheets2.json') else {}
def scene(sc,out,tiles,dir):
    s=part.make(sc,out,tiles,dir); f=out.replace('.json','_tiles.json'); J=json.load(open(f)); g=J['grids']['part']; cx=sum(c for c,r in tiles)/len(tiles); cy=sum(r for c,r in tiles)/len(tiles); q=sorted(tiles,key=lambda t:max(abs(t[0]-cx)*.8,abs(t[1]-cy))); n=max(1,len(q)//4); parts=[q[:n],q[n:2*n],q[2*n:]]; sets=[]
    for i,p in enumerate(parts):
        if p: J['grids'][f'part{i}']=dict(g,runs=[[r,c,c] for c,r in p],tiles=len(p)); sets.append(f'part{i}')
    json.dump(J,open(f,'w')); s['out']['set']=sets; s['look']['tone']=1.0; json.dump(s,open(out,'w')); return q[:6]
for g in sys.argv[1:]:
    al=[(c,r) for r,a,b in G[g]['runs'] for c in range(a,b+1)]; w=json.load(open(T+'open_water.json')) if os.path.exists(T+'open_water.json') else []; w={tuple(t) for t in w}; e=[t for t in al if t in w and os.path.exists(O+f'base_{t[0]}_{t[1]}.jpg') and os.path.exists(O+f'basen_{t[0]}_{t[1]}.jpg')]
    b=[t for t in al if t not in set(e)]; first=scene(f'{g}_base',T+f's2_{g}_b.json',b,N+'base'); c=[]
    subprocess.run(['python3',A+'src/renderer/cut_tiles.py',g,T+'snap/mesh','@'+T+'all_slugs.txt','--out',T+'ct.json'],capture_output=True)
    if os.path.exists(T+f'ct_{g}.json'): c=[(k,r) for r,a,b2 in json.load(open(T+f'ct_{g}.json'))['grids']['part']['runs'] for k in range(a,b2+1)]
    if c: scene(f'{g}_cut',T+f's2_{g}_c.json',c,N+'cut')
    res[g]=dict(base=len(b),cut=len(c),empties=e); print(g,'base',len(b),'cut',len(c),'open water kept',len(e),'first',first)
json.dump(res,open(T+'sheets2.json','w'))
