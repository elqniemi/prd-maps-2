"""sec.py N  scenes s{N}b, s{N}c, s{N}f of a wall section (near, openings, far) without the tiles that its neighbours have drawn already; sections in the order 4 2 3 5 1"""
import json,sys
T='/home/user/prd-atlas/data/tmp_renderer/'; N=int(sys.argv[1]); O=[4,2,3,5,1]; S=json.load(open('/home/user/prd-atlas/src/renderer/scenes/tiles_wall.json'))['grids']
def runs(g): return {(c,r) for r,a,b in g['runs'] for c in range(a,b+1)}
done=set().union(*[runs(S[f'wall_s{k}']) for k in O[:O.index(N)]]); far=lambda k: runs(json.load(open(T+f'wf{k}_tiles.json'))['grids']['part']); fd=set().union(*[far(k) for k in O[:O.index(N)]])
def put(n,src,q,g,part):
    s=json.load(open(T+src+'.json')); t=T+n+'_t.json'; json.dump(dict(grids=dict(part=dict(g,runs=[[r,c,c] for c,r in sorted(q,key=lambda t:t[::-1])],tiles=len(q)))),open(t,'w')); s['out'].update(tiles=t,set=['part']); s['look']['pitch']=True; s['window']=['fuhai-west','tanwei'] if n[-1]=='c' else []; json.dump(s,open(T+n+'.json','w')); print(n,len(q),'columns',min(q)[0],max(q)[0])
a=runs(S[f'wall_s{N}'])-done; put(f's{N}b',f'w{N}_b',a,S[f'wall_s{N}'],0); put(f's{N}c',f'w{N}_c',a,S[f'wall_s{N}'],0); b=far(N)-fd; put(f's{N}f',f'wf{N}',b,json.load(open(T+f'wf{N}_tiles.json'))['grids']['part'],0)
print('left out: near',len(runs(S[f'wall_s{N}'])&done),'far',len(far(N)&fd))
