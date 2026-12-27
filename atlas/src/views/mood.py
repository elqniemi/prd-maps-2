"""Camera files with their common night mood. Key "mood": "skyline" sets the values below; keys of the camera itself win.
mood.py views <out.json> | scene <scene.json> <name> | args <name> day|night"""
import json,glob,os,sys
H=os.path.dirname(os.path.abspath(__file__))+'/'
MOOD={'skyline':dict(eve=[.07,0,.55,268],veil=.6,lift_night=.8,lsat_night=1.25,glare_night=.125,con_night=1.08,signgain=3.,signcap=.8)}
# common night of all views without a photo to compare with, learnt from those that have one: darker walls, fewer lit rooms, light of the streets on the lower walls, calm boards. hk warmer, mainland with neutral white street lamps
REG={'hk':dict(city_night=.75,modelgain={'*':.7,'hk_icc':.22,'hk_the_center':.06,'hk_central_plaza':.4,'hk_hkcec':.35,'hk_m_plus':.03,'hk_boc_tower':.4,'hk_2ifc':.3,'hk_1ifc':.3,'hk_hsbc':.5,'hk_cheung_kong_center':.165,'hk_ifc_mall':.35,'hk_star_ferry_central':.45,'hk_standard_chartered':.042,'hk_observation_wheel':1.},hkwalls=1,lit=.6,wallk=.75,win=[.72,.73,.74],whiteboards=.55,adverts=900,farboards=700,neon=1.2,streetglow=.2,streetglow_near=.5,streetglow_col=[1.25,.93,.68],lampgain=1.5,lamphead=.15,accents=dict(share=.3,range=5000,level=20.)),
     'cn':dict(city_night=.75,modelgain={'*':.7,'sz_pingan':.35,'sz_pingan_south':.25,'sz_honkwok':.1,'sz_huanggang_center':.2,'sz_xiandai':.2,'sz_t_145f2b79':.2},lit=.6,wallk=.72,win=[.72,.74,.76],whiteboards=.55,adverts=900,farboards=700,neon=1.2,streetglow=.2,streetglow_near=.5,streetglow_col=[1.05,1.,.9],lampgain=1.6,lamphead=.15,lamptone=dict(col=[1.,.97,.80],park=.25,parkshare=.4,crown=.7),accents=dict(share=.15,range=5000,level=12.))}
SCENE=('vis_day','air_day','clouds','clouds_night','dusk','skytop','skywarm','veil','eve','vis','ambient','win','water_night','wallk','lampsplat','streetglow','woodnear','airc','wind_night','lit','leaf','lampgain','lamphead','hkwalls','wallfall','signcap')      # sky and haze: read by the renderer from scene.json
TONE=('exp','ev','con','lift','lsat','glare','near','soft','city')                                         # development of the picture: options of "lumen resolve", keys end in _day / _night
def default(): return json.load(open(H+'default.json'))
def cam(n):
    c=json.load(open(H+f'cams/{n}.json')); b={} if 'skytab' in c else REG['hk' if n.startswith(('hk_','mo_')) else 'cn']; r={**b,**MOOD.get(c.get('mood'),{}),**c}
    if 'modelgain_add' in c: r['modelgain']={**b.get('modelgain',{}),**c['modelgain_add']}      # single models on top of the common list
    return r
def views(names=None): return {'default':default(),**{n:cam(n) for n in names or sorted(os.path.basename(p)[:-5] for p in glob.glob(H+'cams/*.json'))}}
def scene(p,n):
    v={**default(),**cam(n)}; d=json.load(open(p)); d.update({k:v[k] for k in SCENE if k in v}); d.pop('skytab',None)
    if 'skytab' in v: d['skytab']=json.load(open(H+'skies/'+v['skytab']+'.json'))   # measured evening sky
    json.dump(d,open(p,'w')); return d
def args(n,m): c=cam(n); return [s for k in TONE if k+'_'+m in c for s in('--'+k,str(c[k+'_'+m]))]
if __name__=='__main__':
    a=sys.argv[1:]
    if a[0]=='views': json.dump(views(),open(a[1],'w'),ensure_ascii=False,indent=1)
    elif a[0]=='scene': scene(a[1],a[2])
    else: print(*args(a[1],a[2]))
