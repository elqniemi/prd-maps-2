"""holescan.py KEY PRODUCT(wall|city) SHEET c_r...  scene dk_hs_KEY.json: counts what covers the openings (ATLASR_HOLELOG=1, draws nothing useful)"""
import sys,json
T='/home/user/prd-atlas/data/tmp_renderer/'; k,sh=sys.argv[1:3]; L=[tuple(map(int,t.split('_'))) for t in sys.argv[3:]]
s=json.load(open(T+('s2c.json' if sh=='wall' else 'dk_c_guangzhou.json'))); g=json.load(open('/home/user/prd-atlas/src/carto/products/tiles.json'))['grids'][sh]
json.dump(dict(grids=dict(part=dict(g,runs=[[r,c,c] for c,r in L],tiles=len(L)))),open(T+f'dk_hs_{k}_t.json','w')); s['ss']=1; s['look']['light']=['day']
s['out'].update(tiles=T+f'dk_hs_{k}_t.json',set=['part'],dir=f'/home/user/prd-atlas/out/tiles/merge/hs_{k}/cut',symbols=[],aux=False); json.dump(s,open(T+f'dk_hs_{k}.json','w'))
