"""surveyed street levels of the Hong Kong station exits (hk_station_levels.json) against the terrain model -> data/raw/rail/hk_exits.json"""
import json,re,sys,math
import numpy as np
sys.path.insert(0,'/home/user/prd-atlas/src/common')
from proj import ll2xy
D='/home/user/prd-atlas/data/derived/'
def exits(s):
    """[(exit letters, z msl)] at street level; falls back to the ground-level concourse"""
    out=[]
    for l in s['levels']:
        z,n=l['zh'],l.get('en') or ''
        if '出口' in z and ('地面' in z or 'Ground' in n or 'Street' in n) or ('出口' in z and str(l['ordinal'])=='0'):
            for k in re.findall(r'[A-Z]\d{0,2}',z.split('出口')[0]) or ['?']: out.append((k,l['z_msl']))
    if out: return out,'exit'
    g=[l for l in s['levels'] if str(l['ordinal'])=='0' and '月台' not in l['zh'] and l['z_msl']>1]
    return ([(g[0]['zh'],g[0]['z_msl'])],'ground level') if g else ([],None)
def main():
    from zsolve import Raster
    h=Raster('dem_hk5.tif'); f=Raster('dem_30.tif'); J=json.load(open(D+'hk_station_levels.json')); RJ=json.load(open(D+'rail.json')); S=[s for s in RJ['stations'] if s.get('entrances')]
    rows=[]
    for s in J['stations']:
        ex,kind=exits(s)
        if not ex: rows.append(dict(slug=s['slug'],zh=s['zh'],exits=[],kind=None)); continue
        x,y=map(float,ll2xy(s['lon'],s['lat'])); near=[a for a in S if math.dist(a['xy'],(x,y))<600 and a['zh']==s['zh']]; E={}
        for a in near:
            for e in a['entrances']: 
                if e['ref']: E.setdefault(e['ref'],e['xy'])
        d=[]
        for k,z in ex:
            if k in E: p=E[k]; d.append((k,z,round(float(h(p[0],p[1])),1),round(float(f(p[0],p[1])),1),[round(v) for v in p]))
        med=float(np.median([z for _,z in ex])); rows.append(dict(slug=s['slug'],zh=s['zh'],xy=[round(x),round(y)],kind=kind,exits=ex,median=round(med,2),dem_centre=round(float(h(x,y)),1),at_exits=d))
    json.dump(rows,open('/home/user/prd-atlas/data/raw/rail/hk_exits.json','w'),ensure_ascii=False)
    bad=[]
    for r in rows:
        if not r['exits']: continue
        w=[(a[0],a[1],a[2],round(a[2]-a[1],1),a[4]) for a in r['at_exits'] if abs(a[2]-a[1])>2]; c=r['dem_centre']-r['median']
        if w or (not r['at_exits'] and abs(c)>2): bad.append((r['slug'],r['zh'],w or [('station point',r['median'],r['dem_centre'],round(c,1),r['xy'])]))
    n=sum(len(r.get('at_exits',[])) for r in rows); dd=np.array([a[2]-a[1] for r in rows for a in r.get('at_exits',[])]); print('exits compared',n,'median %.2f p10 %.2f p90 %.2f'%(np.median(dd),*np.percentile(dd,[10,90])),'stations with >2 m',len(bad),'none',[r['zh'] for r in rows if not r['exits']])
    for b in bad: print(b[0],b[1],'; '.join('%s survey %.1f DEM %.1f (%+.1f) @%s'%(a[0],a[1],a[2],a[3],a[4]) for a in sorted(b[2],key=lambda a:-abs(a[3]))))
if __name__=='__main__': main()
