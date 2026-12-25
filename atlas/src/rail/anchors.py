"""Stations on the tracks: chainage per run, platforms, box, levels -> raw/rail/anchors.pkl, raw/rail/stn.pkl"""
import pickle,math,sys,collections,re,json,os
import numpy as np, shapely
from shapely.geometry import Polygon,LineString,Point
sys.path.insert(0,'/home/user/prd-atlas/src/common')
from proj import ll2xy
from linecfg import *
from route import key
try: from depths import DOC,ELEV,STACK
except ImportError: DOC,ELEV,STACK={},{},{}
R='/home/user/prd-atlas/data/raw/rail/'
TRAIN={'metro':140.,'apm':40.,'tram':40.,'lrt':50.,'ic':215.,'hsr':430.}
def depth_n(n): return 2.+6.9*n                 # rail level below ground of a cut-and-cover box with n underground levels
def main():
    g=pickle.load(open(R+'geom.pkl','rb')); ch=g['chains'];pos=g['pos'];ci=g['ci'];ew=g['ew'];WT=g['ways']; net=pickle.load(open(R+'net.pkl','rb'));N=net['nodes'];LN=lines()
    OW,ON,ORL=pickle.load(open(R+'osm.pkl','rb'))
    S=[np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))] for p in pos]
    def loc(a,b):              # edge -> chain, s of node a on that chain, position
        c,i=ci[(min(a,b),max(a,b))]; j=i if ch[c][i]==a else i+1; return c,j
    # ---- platforms
    PL=[]
    def addp(i,poly,t):
        if poly.is_valid and poly.area>8: PL.append(dict(id=i,poly=poly,t=t))
    for i,(n,t) in OW.items():
        r=t.get('railway'); ok=r=='platform' or (t.get('public_transport')=='platform' and any(t.get(k)=='yes' for k in('subway','train','light_rail','tram','monorail'))) or t.get('construction')=='platform'
        if not ok or len(n)<2: continue
        X,Y=ll2xy([a[1] for a in n],[a[2] for a in n]); P=np.c_[X,Y]
        if n[0][0]==n[-1][0] and len(n)>3: addp('w%d'%i,Polygon(P),t)
        elif np.hypot(*np.diff(P,axis=0).T).sum()>12: addp('w%d'%i,LineString(P).buffer(1.6,cap_style=2),dict(t,_line='1'))
    for i,(t,m) in ORL.items():
        if t.get('railway')=='platform' or t.get('public_transport')=='platform':
            rings=[]
            for ty,k,ro in m:
                if ty=='w' and k in OW and ro!='inner': n=OW[k][0]; rings.append(LineString(np.c_[ll2xy([a[1] for a in n],[a[2] for a in n])]) if len(n)>1 else None)
            for p in shapely.polygonize([r for r in rings if r is not None]).geoms: addp('r%d'%i,Polygon(p.exterior),t)
    pt=shapely.STRtree([p['poly'] for p in PL])
    # ---- station boxes
    BX=[]
    for i,(n,t) in OW.items():
        if (t.get('building') in('train_station','station') or t.get('railway')=='station' or t.get('building:levels:underground') and t.get('subway')=='yes' or t.get('construction') in('station',)) and len(n)>3 and n[0][0]==n[-1][0]:
            P=Polygon(np.c_[ll2xy([a[1] for a in n],[a[2] for a in n])]); 
            if P.is_valid: BX.append(('w%d'%i,P,t))
    for i,(t,m) in ORL.items():
        if t.get('type')=='multipolygon' and (t.get('building') in('train_station','station') or t.get('railway')=='station'):
            L=[LineString(np.c_[ll2xy([a[1] for a in OW[k][0]],[a[2] for a in OW[k][0]])]) for ty,k,ro in m if ty=='w' and k in OW and ro!='inner' and len(OW[k][0])>1]
            for p in shapely.polygonize(L).geoms: BX.append(('r%d'%i,Polygon(p.exterior),t))
    bt=shapely.STRtree([b[1] for b in BX])
    print(len(PL),'platform polygons',len(BX),'station boxes')
    ST={}                                                       # (line,node) -> record
    PATHS=[]
    for ri,r in enumerate(g['routes']):
        l=LN[r['line']]; ns=r['nodes']; n=len(ns); recs=[]; hold=[]
        for run in r['runs']:
            path=run['path']; ws=run['ways']; E=[]; x=[]
            for k,(a,b,w) in enumerate(zip(path,path[1:],ws)):
                if w is None: E.append(None); continue
                c,j=loc(a,b); c2,j2=loc(b,a); E.append((c,j,j2))
            Q=np.zeros((len(path),2)); C=[None]*len(path)
            for k,e in enumerate(E):
                if e: Q[k]=pos[e[0]][e[1]]; Q[k+1]=pos[e[0]][e[2]]; C[k]=(e[0],e[1]); C[k+1]=C[k+1] or (e[0],e[2])
            if len(path)<2: continue
            s=np.r_[0,np.cumsum(np.hypot(*np.diff(Q,axis=0).T))]
            ix={}
            seq=ns[::-1] if run['rev'] else list(ns); off=1 if run['rev'] and r['exit'] else 0
            idxof={}
            for k,a in enumerate(path): idxof.setdefault(a,[]).append(k)
            last=0; place={}
            for q,node in enumerate(seq):
                p=run['pick'].get(q+off)
                if p in idxof and (q not in(run.get('skip')or[]) ):
                    c=[k for k in idxof[p] if k>=last]
                    if c: place[q]=(c[0] if q<n-1 or len(c)==1 else c[-1]); last=place[q]
            # skipped stations: nearest point between the neighbours, else proportional
            ks=sorted(place); qn={}
            for q in range(n):
                if q in place: qn[q]=(s[place[q]],0.,'pick'); continue
                lo=max([k for k in ks if k<q],default=None);hi=min([k for k in ks if k>q],default=None)
                a=s[place[lo]] if lo is not None else 0.; b=s[place[hi]] if hi is not None else s[-1]
                if q-1 in qn: a=max(a,qn[q-1][0]+250)
                k=np.where((s>=a)&(s<=max(b-150,a+50)))[0]
                if len(k)==0: qn[q]=((a+b)/2,9e9,'interp'); continue
                d=np.hypot(*(Q[k]-np.array(N[seq[q]]['xy'])).T); m=k[np.argmin(d)]
                if d.min()<700: qn[q]=(s[m],float(d.min()),'proj')
                else: h=(hi if hi is not None else n)-(q-1); qn[q]=(a+(b-a)/max(h,1),float(d.min()),'interp')
            hold.append((run,path,ws,seq,Q,C,s,qn))
        # a stop that breaks the order takes the place opposite the stop of the other direction
        for x_,h in enumerate(hold):
            if len(hold)<2: break
            run,path,ws,seq,Q,C,s,qn=h; o=hold[1-x_]; on={}
            for q,nd in enumerate(o[3]): on.setdefault(nd,o[4][int(np.argmin(abs(o[6]-o[7][q][0])))])
            ring=seq[0]==seq[-1]
            for q in range(1 if ring else 0,n-1 if ring else n):
                a=qn[q-1][0] if q else -1.; b=qn[q+1][0] if q<n-1 else s[-1]+1
                P2=on.get(seq[q])
                if P2 is None or a>b: continue
                if qn[q][0]>a+1 and qn[q][0]<b-1 and np.hypot(*(Q[int(np.argmin(abs(s-qn[q][0])))]-P2))<150: continue
                k=np.where((s>a+1)&(s<b-1))[0]
                if len(k): d=np.hypot(*(Q[k]-P2).T); m=k[np.argmin(d)]; 
                if len(k) and d.min()<60: qn[q]=(s[m],float(d.min()),qn[q][2])
        for run,path,ws,seq,Q,C,s,qn in hold:
            sc=[qn[q][0] for q in range(n)]
            for q in range(n):
                k=int(np.argmin(abs(s-sc[q]))); recs_=ST.setdefault((r['line'],seq[q]),dict(line=r['line'],node=seq[q],status=r['status'],runs=[],how=qn[q][2],off=qn[q][1]))
                c,j=C[k]; recs_['runs'].append(dict(path=ri,rev=run['rev'],k=k,s=float(s[k]),c=c,j=j,xy=Q[k].tolist(),way=ew[(min(path[max(k-1,0)],path[max(k-1,0)+1]),max(path[max(k-1,0)],path[max(k-1,0)+1]))] if ws[max(k-1,0)] is not None else None))
                if r['status']=='O': recs_['status']='O'
            recs.append((Q,s,C,np.array(sc)))
        PATHS.append(recs)
    # ---- match platforms
    used=0; anc=dict(zone=[],node=set(),stopxy=[],stacked=[],sag=collections.defaultdict(list),firm=set())
    def laywy(w):
        try: return int(float(WT[w][2].get('layer','0').split(';')[0]))
        except: return 0
    for (lid,nd),r in ST.items():
        l=LN[lid]; T=TRAIN[l['cls']]; tracks=[]; seen=set()
        for u in r['runs']:
            if (u['c'],u['j']) in seen: continue
            seen.add((u['c'],u['j'])); P=pos[u['c']];s=S[u['c']]; k=(s>s[u['j']]-T*.9-60)&(s<s[u['j']]+T*.9+60)
            if k.sum()<2: k[max(0,u['j']-1):u['j']+2]=True
            tracks.append((u,LineString(P[k])))
        r['tracks']=[(u['c'],u['j'],u['rev']) for u,_ in tracks]; r['plat']=[]; cand={}
        for u,ls in tracks:
            la=laywy(u['way']) if u['way'] else 0
            for i in pt.query(ls.buffer(5.)):
                p=PL[i]; d=p['poly'].distance(ls)
                if d>4.2: continue
                inter=ls.intersection(p['poly'].buffer(d+1.2)); 
                if inter.length<min(12,T*.3): continue
                if ls.intersection(p['poly']).length>.5*inter.length and p['poly'].area/max(inter.length,1)<40: over=1
                else: over=0
                ref=p['t'].get('layer'); 
                try: pl=int(float(ref.split(';')[0])) if ref else None
                except: pl=None
                if pl is not None and pl!=la and abs(pl-la)>=1 and la*pl<=0 and la!=pl and not(la==0): continue
                if Point(u['xy']).distance(p['poly'])>T*.7+20: continue
                c=cand.setdefault(i,dict(t=[],d=9)); c['t'].append((u['c'],u['j'],u['rev'],round(d,2),over)); c['d']=min(c['d'],d); c['lay']=pl; c['same']=pl==la or pl is None
        if any(c['same'] for c in cand.values()): cand={i:c for i,c in cand.items() if c['same']}
        nm=N[nd]['keys']
        for i,c in cand.items():
            p=PL[i]; mr=shapely.minimum_rotated_rectangle(p['poly']); co=np.array(mr.exterior.coords); e=np.hypot(*np.diff(co,axis=0).T)[:2]
            Lc=max(e); wd=p['poly'].area/max(Lc,1)
            r['plat'].append(dict(id=p['id'],i=int(i),tracks=c['t'],length=float(Lc),width=float(wd),layer=c['lay'],level=p['t'].get('level'),ref=p['t'].get('ref'),tags={k:v for k,v in p['t'].items() if k in('ref','name','description','level','layer','bridge','tunnel','covered')}))
            used+=1
        # box / underground levels
        box=None
        for u,ls in tracks[:1]:
            for i in bt.query(Point(u['xy']).buffer(25)):
                b=BX[i]
                if b[1].distance(Point(u['xy']))<25:
                    sc=(key(b[2].get('name','')) in nm)*10+(b[2].get('building:levels:underground') is not None)-b[1].distance(Point(u['xy']))/50
                    if box is None or sc>box[0]: box=(sc,i)
        r['box']=BX[box[1]][0] if box else None; bx=BX[box[1]] if box else None
        try: r['ulev']=int(float(bx[2].get('building:levels:underground'))) if bx else None
        except: r['ulev']=None
        r['lay']=laywy(tracks[0][0]['way']) if tracks and tracks[0][0]['way'] else 0
        r['sgn']=None
    # ---- depth target of every (line,station)
    from collections import defaultdict
    at=defaultdict(list)
    for (lid,nd),r in ST.items(): at[nd].append(r)
    HKL=None
    f='/home/user/prd-atlas/data/derived/hk_station_levels.json'
    for nd,rs in at.items():
        lays=sorted({r['lay'] for r in rs if r['lay']<0},reverse=True)
        for r in rs:
            lid=r['line']; zh=N[nd]['zh']; r['depth']=None; r['zabs']=None; r['qz']=2; r['src']=None
            names=[zh]+[a[0] for a in N[nd]['alt']]
            for nm in names:
                if (lid,nm) in ELEV: r['zabs']=ELEV[(lid,nm)]; r['qz']=0; r['src']='published elevation'
                elif (lid,nm) in DOC: r['depth']=DOC[(lid,nm)]; r['qz']=1; r['src']='documented depth'
            if r['depth'] is None and r['zabs'] is None:
                lv=None
                for p in r['plat']:
                    try: lv=int(float(p['level'].split(';')[0]))
                    except: pass
                tn=r['lay']<0
                if lv is not None and lv<0 and tn: r['depth']=depth_n(-lv); r['qz']=1; r['src']='OSM platform level'
                elif tn and r['ulev']:
                    u=r['ulev'] if r['lay']==lays[-1] or len(lays)==1 else max(1,r['ulev']-(len(lays)-1-lays.index(r['lay']))); r['depth']=depth_n(u); r['qz']=1; r['src']='OSM underground levels'
                elif tn: r['depth']=depth_n({1:2,2:2,3:3,4:3.5,5:4,6:5,7:6}.get(-r['lay'],3)); r['src']='rule from OSM layer'
            T=TRAIN[LN[lid]['cls']]
            for c,j,rev in r['tracks']:
                s=S[c][j]; anc['zone'].append([c,s-T/2,s+T/2,(lid,nd),r]); anc['node'].add(ch[c][j]); anc['stopxy'].append(tuple(pos[c][j]))
    # between-station intervals per chain (for the sag)
    for ri,(r,recs) in enumerate(zip(g['routes'],PATHS)):
        if LN[r['line']]['cls'] not in('metro','ic'): continue
        for run,rc in zip(r['runs'],recs):
            if rc is None: continue
            Q,s,C,order=rc
            for a,b in zip(order,order[1:]):
                k=np.where((s>=a)&(s<=b))[0]
                if len(k)<3: continue
                cs=[C[i] for i in k if C[i]]; by=defaultdict(list)
                for c,j in cs: by[c].append(S[c][j])
                for c,v in by.items():
                    if max(v)-min(v)>.7*(b-a) and b-a>500: anc['sag'][c].append((min(v),max(v)))
    anc['sag']={c:[t for i,t in enumerate(sorted(v)) if i==0 or t[0]>sorted(v)[i-1][0]+200] for c,v in anc['sag'].items()}
    pickle.dump(dict(ST=ST,PL=PL,BX=BX,PATHS=PATHS),open(R+'stn.pkl','wb'),4); pickle.dump(anc,open(R+'anchors_raw.pkl','wb'),4)
    print(len(ST),'line-stations; with platform polygons',sum(bool(r['plat']) for r in ST.values()),'; depth source',collections.Counter(r['src'] for r in ST.values())); print('placement',collections.Counter(r['how'] for r in ST.values()),[ (r['line'],N[r['node']]['zh']) for r in ST.values() if r['how']=='interp'])
if __name__=='__main__': main()
