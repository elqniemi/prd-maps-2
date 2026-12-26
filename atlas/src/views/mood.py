"""Camera files with their common night mood. Key "mood": "skyline" sets the values below; keys of the camera itself win.
mood.py views <out.json> | scene <scene.json> <name> | args <name> day|night"""
import json,glob,os,sys
H=os.path.dirname(os.path.abspath(__file__))+'/'
MOOD={'skyline':dict(eve=[.07,0,.55,268],veil=.6,lift_night=.8,lsat_night=1.25,glare_night=.125,con_night=1.08,signgain=3.)}
SCENE=('vis_day','clouds','clouds_night','dusk','skytop','skywarm','veil','eve','vis','ambient','win','water_night','wallk','lampsplat','streetglow','woodnear','airc','wind_night','lit','leaf','lampgain')      # sky and haze: read by the renderer from scene.json
TONE=('exp','ev','con','lift','lsat','glare')                                         # development of the picture: options of "lumen resolve", keys end in _day / _night
def default(): return json.load(open(H+'default.json'))
def cam(n): c=json.load(open(H+f'cams/{n}.json')); return {**MOOD.get(c.get('mood'),{}),**c}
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
