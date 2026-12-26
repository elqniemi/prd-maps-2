"""all Hong Kong stations with surveyed platforms against the finished tracks -> data/raw/rail/hkcheck.json"""
import json,math,sys
import numpy as np, shapely
from shapely.geometry import shape,Point,MultiPolygon,Polygon
from scipy.spatial import cKDTree
sys.path.insert(0,'/home/user/prd-atlas/src/common')
from proj import ll2xy
D='/home/user/prd-atlas/data/derived/'; H=json.load(open(D+'hk_station_levels.json'))['stations']; J=json.load(open(D+'rail.json')); V=np.load(D+'rail_verts.npy')
xy=lambda a:np.c_[ll2xy(np.array(a)[:,0],np.array(a)[:,1])].astype(float)
LT={}
for t in J['tracks']:
    if t['status']!='O': continue
    P=V[t['v0']:t['v0']+t['nv'],:3].astype(float); s=np.r_[0,np.cumsum(np.hypot(*np.diff(P[:,:2],axis=0).T))]; g=np.r_[np.arange(0,s[-1],1.),s[-1]]; LT.setdefault(t['line'],[]).append(np.c_[[np.interp(g,s,P[:,c]) for c in range(3)]].T)
PHV=np.load(D+'rail_phys.npy'); 
for o in J['phys']:                                       # tracks beyond the last stop
    P=PHV[o['v0']:o['v0']+o['nv'],:3].astype(float); s=np.r_[0,np.cumsum(np.hypot(*np.diff(P[:,:2],axis=0).T))]
    if not(12000<P[0,0]<77000 and -85000<P[0,1]<-36000): continue
    g=np.r_[np.arange(0,s[-1],1.),s[-1]]; LT.setdefault('*',[]).append(np.c_[[np.interp(g,s,P[:,c]) for c in range(3)]].T)
LT={k:np.vstack(v) for k,v in LT.items()}; KT={k:cKDTree(v[:,:2]) for k,v in LT.items()}
rows=[];none=[]
NEW={(q['slug'],q['line'],round(q['rail_indoor'],1)):q['rail_new'] for q in json.load(open('/home/user/prd-atlas/data/raw/rail/tilelevels.json')) if q.get('rail_new') is not None}   # indoor level replaced by the official 3D model
for s in H:
    n=0
    for l in s['levels']:
        pp=l.get('platform_polygons'); area=None
        if pp:
            try: area=shapely.union_all([shapely.make_valid(Polygon(xy(r[0]))) for r in pp])
            except Exception: area=None
        for p in l.get('platforms') or []:
            n+=1; ed=xy(p['edge']); tc=xy(p['track_centre_est']); se=np.r_[0,np.cumsum(np.hypot(*np.diff(ed,axis=0).T))]; q=np.linspace(.04,.96,30)*se[-1]; E=np.c_[np.interp(q,se,ed[:,0]),np.interp(q,se,ed[:,1])]; el=shapely.LineString(ed); tl=shapely.LineString(tc); zr=NEW.get((s['slug'],p['line'],round(l['z_msl']-1.1,1)),l['z_msl']-1.1)
            r=[]
            for e in E:
                c=np.array(tl.interpolate(tl.project(Point(e))).coords[0]); best=None
                for k in(p['line'],'*'):
                    if k not in KT: continue
                    ii=KT[k].query_ball_point(c,8.)
                    if ii: 
                        A=LT[k][ii]; w=np.hypot(*(A[:,:2]-c).T)+2*np.abs(A[:,2]-zr); m=A[np.argmin(w)]; best=m; break
                if best is None: continue
                n_=c-e; d=float(np.hypot(*(best[:2]-e))); side=float((best[:2]-e)@n_); r.append((d,best[2]-zr,side<0,area is not None and area.contains(Point(best[:2])),float(np.hypot(*(best[:2]-c)))))
            if len(r)<15: rows.append(dict(st=s['zh'],slug=s['slug'],line=p['line'],no=p['no'],missing=30-len(r),score=99.)); continue
            a=np.array(r,float); rows.append(dict(st=s['zh'],slug=s['slug'],line=p['line'],no=p['no'],edge_dist=[round(float(v),2) for v in np.percentile(a[:,0],[0,50,100])],off=round(float(a[:,4].max()),2),dz=round(float(np.abs(a[:,1]).max()),2),wrong_side=int(a[:,2].sum()),inside=int(a[:,3].sum()),missing=30-len(r),score=float(a[:,4].max()+2*np.abs(a[:,1]).max()+(5 if a[:,2].any() else 0))))
    if not n: none.append(s['zh'])
ok=[r for r in rows if 'off' in r]; off=np.array([r['off'] for r in ok]);dz=np.array([r['dz'] for r in ok]); med=np.array([r['edge_dist'][1] for r in ok])
print(len(H),'stations',len(rows),'platforms, without platforms:',none); print('track centre to platform edge (target 1.62 m): median %.2f, p5 %.2f, p95 %.2f'%(np.median(med),*np.percentile(med,[5,95]))); print('largest offset from surveyed track centre: median %.2f p95 %.2f max %.2f m; largest dz: median %.2f p95 %.2f max %.2f m'%(np.median(off),np.percentile(off,95),off.max(),np.median(dz),np.percentile(dz,95),dz.max())); print('wrong side',[(r['st'],r['line'],r['no'],r['wrong_side']) for r in ok if r['wrong_side']],'track inside platform',[(r['st'],r['line'],r['no'],r['inside']) for r in ok if r['inside']],'not covered',[(r['st'],r['line'],r['no']) for r in rows if 'off' not in r])
print('worst ten'); [print('  ',r) for r in sorted(rows,key=lambda r:-r['score'])[:10]]
G={}
for t in J['tracks']:
    if t['status']!='O': continue
    P=V[t['v0']:t['v0']+t['nv'],:3].astype(float); s=np.r_[0,np.cumsum(np.hypot(*np.diff(P[:,:2],axis=0).T))]
    if s[-1]<120: continue
    g=np.arange(0,s[-1],20.); z=np.interp(g,s,P[:,2]); a=np.abs(z[5:]-z[:-5]); i=int(np.argmax(a)) if len(a) else 0
    if len(a) and a[i]>G.get(t['line'],(0,))[0]: G[t['line']]=(round(float(a[i]),2),[round(float(np.interp(g[i],s,P[:,c]))) for c in(0,1)])
sy={l['id']:l['system'] for l in J['lines']}; print('steepest 100 m per line, %',{k:v for k,v in sorted(G.items(),key=lambda k:-k[1][0]) if sy[k]=='HK'}); print('other lines above 3.5 %',{k:v for k,v in G.items() if sy[k]!='HK' and v[0]>3.5})
# viaduct spans between surveyed stations: deviation from the straight line
import pickle
Z=pickle.load(open('/home/user/prd-atlas/data/raw/rail/z.pkl','rb')); XC=np.array([x[8:10] for x in Z['X0']],float); XL=Z['xline']; XS=np.array([x[4:6] for x in Z['X0']]); KX=cKDTree(XC); A=np.load(D+'rail_vattr.npy'); SI={s['id']:s for s in J['stations']}; spans=[]
for p in J['paths']:
    if p['status']!='O' or sy[p['line']]!='HK': continue
    for j,d in enumerate(p['dirs']):
        if not d: continue
        X=[];W=[]
        for ti,rv in d['tracks']:
            t=J['tracks'][ti]; x=V[t['v0']:t['v0']+t['nv']].astype(float); a=A[t['v0']:t['v0']+t['nv'],0]; X.append(x[::-1] if rv else x); W.append(a[::-1] if rv else a)
        X=np.vstack(X); W=np.concatenate(W); s=np.r_[0,np.cumsum(np.hypot(*np.diff(X[:,:2],axis=0).T))]
        q=sorted((v,i) for i,v in d.get('s',{}).items() if i in SI and any(l['line']==p['line'] and l['qz']==0 for l in SI[i]['lines']))
        for (a,i),(b,k) in zip(q,q[1:]):
            m=(s>a+90)&(s<b-90)
            if m.sum()<5 or np.isin(W[m],(2,4)).mean()<.3: continue
            za,zb=np.interp([a,b],s,X[:,2]); line=za+(zb-za)*(s-a)/(b-a); e=np.where(m&np.isin(W,(2,4)),X[:,2]-line,0.); n=int(np.argmax(abs(e))); why='smooth curve between the stations'
            if abs(e[n])>4:
                c=[c for c in KX.query_ball_point(X[n,:2],220) if p['line'] in XL[c][0] or p['line'] in XL[c][1]]; tun=np.isin(W[m],(1,)).mean()
                up=X[n,3]+4.5-line[n]
                why='bridge deck level (Tsing Ma, Kap Shui Mun)' if p['line'] in('TCL','AEL') and {SI[i]['zh'],SI[k]['zh']}&{'欣澳','機場','東涌'} and '青衣' in (SI[i]['zh'],SI[k]['zh']) else ('crosses '+'/'.join(sorted({l for q_ in c for l in XL[q_][0]+XL[q_][1]}-{p['line']}) or ['other tracks'])) if c else 'ground under the deck needs it (%.1f m)'%X[n,3] if e[n]>0 and up>1 else 'joins a tunnel portal' if tun>.05 else 'short tunnel through a ridge' if (W[(abs(s-s[n])<150)]==1).any() else 'NO REASON'
            spans.append(dict(line=p['line'],dir=j,a=SI[i]['zh'],b=SI[k]['zh'],za=round(float(za),1),zb=round(float(zb),1),dev=round(float(e[n]),1),at=round(float(s[n]-a)),xy=[round(v) for v in X[n,:2]],ground=round(float(X[n,3]),1),why=why))
print('viaduct spans',len(spans),'deviation from the straight line: median %.1f max %.1f m, over 4 m:'%(np.median([abs(q['dev']) for q in spans]),max(abs(q['dev']) for q in spans)))
for q in sorted(spans,key=lambda q:-abs(q['dev'])):
    if abs(q['dev'])>4: print('  ',q['line'],q['dir'],q['a'],q['za'],'-',q['b'],q['zb'],'dev %+.1f at %d m'%(q['dev'],q['at']),'ground',q['ground'],q['why'],q['xy'])
json.dump(dict(platforms=rows,grades=G,spans=spans),open('/home/user/prd-atlas/data/raw/rail/hkcheck.json','w'),ensure_ascii=False)
