"""ghostrun.py KEY SHEET [full] c_r ...|day   scene gh_KEY: only the arrow and tunnel layers of the base for these tiles (or the platform tiles of the sheet that have such layers in the released place), into merge/gh_KEY"""
import sys,os,json
A='/home/user/prd-atlas/'; T=A+'data/tmp_renderer/'; key,sh=sys.argv[1:3]; r=sys.argv[3:]; full='full' in r; r=[t for t in r if t!='full']; W=sh=='wall'
if r==['day']: r=[f'{c}_{q}' for c,q in json.load(open(A+'data/derived/platform_tiles.json'))['tiles'][sh]['day']]
if W: r=[t for t in r if any(os.path.exists(A+f'out/tiles/wall/base/{l}_{t}.png') for l in('ghost','ghost_uc','ghost_planned'))]
s=json.load(open(T+('dk_sl_w4b.json' if W else 'dk_m_guangzhou_b.json'))); g=json.load(open(T+('dk_sl_w4b_t.json' if W else 'dk_m_guangzhou_b_t.json')))['grids']['part']; t=T+f'dk_gh_{key}_t.json'
json.dump(dict(grids=dict(part=dict(g,runs=[[y,x,x] for x,y in sorted({tuple(map(int,q.split('_'))) for q in r},key=lambda q:q[::-1])],tiles=len(r)))),open(t,'w'))
s['out'].update(tiles=t,set=['part'],dir=A+f'out/tiles/merge/gh_{key}/base',symbols=['ghost','ghost_uc','ghost_planned','bare','bare_uc','bare_planned'],jpeg=60); s['data']['models']=T+'snap/models'; s['look'].pop('untint',None); s['look']['light']=['day']
if not full: s['layers'].update({k:False for k in('shadows','ao','outline','contours','points')}); 
json.dump(s,open(T+f'dk_gh_{key}.json','w')); print(key,len(r),s['layers'],s['out'].get('aux'))
