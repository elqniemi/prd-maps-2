"""stops against independently mapped station points: edits only stations / paths of rail.json (tracks and npy files stay).
Long straight high-speed tracks have few vertices, so the vertex nearest to a station could lie 1 km away; here the stop goes to the
nearest point of its own track. Usage: stopfix.py [in.json out.json]; report -> data/raw/rail/stopfix.json"""
import sys,os,re,json,pickle,math,collections,copy
import numpy as np, shapely
sys.path.insert(0,'/home/user/prd-atlas/src/common'); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from proj import ll2xy,xy2ll
from linecfg import lines
R='/home/user/prd-atlas/data/raw/rail/'; D='/home/user/prd-atlas/data/derived/'
REMOVE={('s1576','HZZ')}                                # Fozhao lies 22 km from the Zhuhai-Zhaoqing track
SPLIT={('s409','GFW'):'南海大学城',('s1113','FS11'):'碧江'}        # same name, other place: own station record
AT={('s328','FS4'):(135,489)}                              # offset from the station point: mapped platforms of line 4
OFF={('s855','NIL'):'TCL',('s1461','NIL'):None}            # the mapped track begins east of both: stop at the station itself
NEAREST={('s16','GZL'),('s30','GZL'),('s1384','HSJ'),('s1197','GH'),('s1197','FB')}      # track mapped only in part, or station placed by hand: nearest point of the track
KEEP={('s1513','DG2')}                                     # Humen North and Humen Railway Station: one complex, stop kept
norm=lambda s:re.sub(r'(高铁站|火车站|铁路|地铁站|站)$','',re.sub(r'（.*?）|\(.*?\)','',s))
def points():
    OW,ON,_=pickle.load(open(R+'osm.pkl','rb')); G=collections.defaultdict(list)
    def add(t,lo,la):
        if t.get('name') and (t.get('railway') in('station','stop','halt','construction','proposed','tram_stop') or any(t.get(k) for k in('train','subway','construction','station'))):
            G[norm(t.get('name:zh') or t['name'])].append(np.array(ll2xy(lo,la),float).ravel())
    for lo,la,t in ON.values(): add(t,lo,la)
    for nd,t in OW.values():
        if t.get('railway') or t.get('public_transport') or t.get('building'): add(t,*np.mean([(q[1],q[2]) for q in nd],axis=0))
    return G
def main(fi=D+'rail.json',fo=D+'rail.json'):
    J=json.load(open(fi)); V=np.load(D+'rail_verts.npy',mmap_mode='r'); A=np.load(D+'rail_vattr.npy',mmap_mode='r'); T=J['tracks']; LN=lines(); G=points(); N={n['sid']:n for n in pickle.load(open(R+'net.pkl','rb'))['nodes']}; ST={s['id']:s for s in J['stations']}; rep=[]; memo={}
    def run(pi,dr):
        if (pi,dr) not in memo:
            X=[];B=[]
            for i,r in J['paths'][pi]['dirs'][dr]['tracks']:
                k=slice(T[i]['v0'],T[i]['v0']+T[i]['nv']); X.append(np.asarray(V[k],float)[::-1 if r else 1]); B.append(np.asarray(A[k,0])[::-1 if r else 1])
            X=np.vstack(X); memo[pi,dr]=(X,np.r_[0,np.cumsum(np.hypot(*np.diff(X[:,:2],axis=0).T))],np.concatenate(B))
        return memo[pi,dr]
    def at(X,s,q): return np.array([np.interp(q,s,X[:,k]) for k in range(4)])
    def near(X,s,e,lo,hi):
        q=np.r_[np.arange(lo,hi,5.),hi]; P=np.column_stack([np.interp(q,s,X[:,k]) for k in(0,1)]); d=np.hypot(*(P-e).T); i=int(d.argmin()); return q[i],float(d[i])
    def move(s,l,e,why,sid,keep=False):
        old=copy.deepcopy(l['stops']); gs=[]; res=[]
        for t in l['stops']:
            p=J['paths'][t['path']]; gap=300 if LN[l['line']]['cls'] in('hsr','ic','metro') else 10; X,cs,B=run(t['path'],t['dir']); m=p['dirs'][t['dir']]['s']; me=m.get(sid,t['s']); o=[v for k,v in m.items() if k!=sid]; lo=max([v+gap for v in o if v<me],default=0.); hi=min([v-gap for v in o if v>me],default=cs[-1])
            if hi<=lo: lo=hi=me
            q,d=near(X,cs,e,max(lo,0),min(hi,cs[-1])); a,b,c=at(X,cs,max(q-10,0)),at(X,cs,min(q+10,cs[-1])),at(X,cs,q); u=b-a; gs.append(c[3]); res.append(d)
            t.update(xy=[round(float(c[0]),2),round(float(c[1]),2)],z=round(float(c[2]),2),s=round(float(q),1),brg=round(math.degrees(math.atan2(u[0],u[1]))%360,1),struct=['surface','tunnel','viaduct','embankment','viaduct'][int(B[min(np.searchsorted(cs,q),len(B)-1)])]); m[sid]=round(float(q),1)
        k=int(np.argmin(res))                                                # a direction whose mapped track ends short of the station: same place as the other one
        for t,d in zip(l['stops'],res):
            if d>res[k]+150: t.update(xy=list(l['stops'][k]['xy']),z=l['stops'][k]['z'],off_track=True)
        res=[res[k]]; gs=[gs[k]]
        dz=float(np.mean([t['z'] for t in l['stops']])-np.mean([t['z'] for t in old])); l['z_rail']=round(float(np.mean([t['z'] for t in l['stops']])),2); l['qxy']=1 if max(res)<150 else 3; g=float(np.median(gs)); l['depth']=round(g-l['z_rail'],2)
        a,b=old[0],l['stops'][0]; w=math.radians(b['brg']-a['brg']); w=(w+math.pi/2)%math.pi-math.pi/2; c_,s_=math.cos(w),math.sin(w); O=np.array(a['xy']); Q=np.array(b['xy']); mv=float(np.hypot(*(Q-O))); tr=lambda p:[round(float(v),2) for v in (Q+np.array([(p[0]-O[0])*c_+(p[1]-O[1])*s_,-(p[0]-O[0])*s_+(p[1]-O[1])*c_]))]
        if not keep and mv>60:
            l['platforms']=[p for p in l['platforms'] if p.get('q',3)>=2 or np.hypot(*(np.mean(p['poly'],0)-Q))<200]
            for p in l['platforms']:
                if p.get('q',3)>=2: p['poly']=[tr(x) for x in p['poly']]; p['z']=round(p['z']+dz,2)
            if l.get('box') and shapely.Polygon(l['box']['poly']).distance(shapely.Point(Q))>60: l.pop('box'); l['ulev']=None
        for o in l.get('leaving',[]):
            X,cs,_=run(o['path'],o['dir']); q=J['paths'][o['path']]['dirs'][o['dir']]['s'][sid]; a,b=at(X,cs,q),at(X,cs,min(q+160,cs[-1])); o.update(xy=[round(float(v),2) for v in a[:2]],ahead=[round(float(v),2) for v in b[:3]]); 
            if q+20<cs[-1]: o['brg']=round(math.degrees(math.atan2(b[0]-a[0],b[1]-a[1]))%360,1)
        rep.append(dict(id=sid,zh=s['zh'],en=s['en'],line=l['line'],status=l['status'],moved=round(mv),left=round(max(res)),why=why,xy=l['stops'][0]['xy'])); return g
    touched=set(); grounds={}
    new=max(int(k[1:]) for k in ST)+1; add=[]
    for s in list(J['stations']):
        sid=s['id']; n=N.get(sid); base=np.array(s['xy'])
        E=[np.array(n['xy'])] if n and n['src'] in('O','stop','manual') else []
        for k in {norm(q) for q in [s['zh']]+list(n['keys'] if n else [])}: E+=[x for x in G.get(k,[]) if np.hypot(*(x-base))<9000]
        for l in list(s['lines']):
            key=(sid,l['line'])
            if not l['stops']: continue
            if key in KEEP: continue
            if key in REMOVE:
                for p in J['paths']:
                    if p['line']!=l['line'] or sid not in p['stations']: continue
                    k=p['stations'].index(sid); nb={0:p['stations'][k+1] if k+1<len(p['stations']) else None,1:p['stations'][k-1] if k else None}; p['stations'].remove(sid); [d['s'].pop(sid,None) for d in p['dirs'] if d]
                    for q in ST.values():
                        for m in q['lines']:
                            if m['line']==l['line']:
                                for o in m.get('leaving',[]):
                                    if o['next']==sid: z=ST.get(nb[o['dir']]); o.update(next=z and z['id'],next_zh=z and z['zh'],next_en=z and z['en'])
                s['lines'].remove(l); rep.append(dict(id=sid,zh=s['zh'],en=s['en'],line=l['line'],status=l['status'],removed=True,why='the line does not pass here')); touched.add(sid); continue
            if key in OFF:
                o=next((m for m in s['lines'] if m['line']==OFF[key]),None); old=np.mean([t['xy'] for t in l['stops']],0); g=np.array(o['stops'][0]['xy'] if o else n['xy'])
                for t in l['stops']: t.update(xy=[round(float(v),2) for v in g],off_track=True)
                if o: [t.update(z=o['stops'][0]['z']) for t in l['stops']]; l['z_rail']=o['stops'][0]['z']
                for p in l['platforms']: p['poly']=[[round(float(x[0]+g[0]-old[0]),2),round(float(x[1]+g[1]-old[1]),2)] for x in p['poly']]; p['z']=round(l['z_rail']+.9,2)
                l['qxy']=3; touched.add(sid); rep.append(dict(id=sid,zh=s['zh'],en=s['en'],line=l['line'],status=l['status'],moved=round(float(np.hypot(*(g-old)))),off_track=True,why='mapped track begins farther east',xy=l['stops'][0]['xy'])); continue
            if key in AT: E_=[base+np.array(AT[key])]
            elif key in NEAREST: E_=[np.array(n['xy'])]
            else: E_=E
            if not E_: continue
            F=np.array(E_); off=max(float(np.hypot(*(F-np.array(t['xy'])).T).min()) for t in l['stops']); cl=LN[l['line']]['cls']; t0=l['stops'][0]; X=shapely.LineString(run(t0['path'],t0['dir'])[0][:,:2]); dd=[X.distance(shapely.Point(x)) for x in F]; e=F[int(np.argmin(dd))]; lim=120 if cl in('hsr','ic') else 250
            if key not in AT and key not in NEAREST and (off<lim or min(dd)>(450 if key in SPLIT else 150) or off-min(dd)<80): continue
            why='mapped station point' if key not in NEAREST else 'nearest point of the track'
            g=move(s,l,e,why,sid)
            if g is None: rep.append(dict(id=sid,zh=s['zh'],line=l['line'],failed=True)); continue
            touched.add(sid); grounds.setdefault(sid,{})[l['line']]=g
            if key in SPLIT:
                nid='s%d'%new; new+=1; s['lines'].remove(l); r={k:copy.deepcopy(v) for k,v in s.items() if k in('zh','en','alt')}; xy=np.mean([t['xy'] for t in l['stops']],0); lo,la=xy2ll(*xy); r=dict(id=nid,**r,position='osm',lon=round(float(lo),6),lat=round(float(la),6),xy=[round(float(v),2) for v in xy],status=l['status'],ground=round(g,1),lines=[l],ground_q=2,entrances=[],passages=[]); add.append(r); ST[nid]=r; rep[-1]['split_to']=nid
                for p in J['paths']:
                    if p['line']==l['line']:
                        p['stations']=[nid if q==sid else q for q in p['stations']]
                        for d in p['dirs']:
                            if d and sid in d['s']: d['s'][nid]=d['s'].pop(sid)
                for q in ST.values():
                    for m in q['lines']:
                        if m['line']==l['line']:
                            for o in m.get('leaving',[]):
                                for k in('next','term'):
                                    if o[k]==sid: o[k]=nid
    J['stations']+=add; left={(r['id'],r['line']):r.get('left',0) for r in rep}
    for sid in touched:
        s=ST[sid]; P=[];W=[]
        for l in s['lines']:
            for t in l['stops']: P.append(t['xy']); W.append((1. if l['status']=='O' else .01)*(1e-4 if left.get((sid,l['line']),0)>400 else 1))
        W=np.array(W); xy=(np.array(P)*W[:,None]).sum(0)/W.sum(); lo,la=xy2ll(*xy); s.update(xy=[round(float(v),2) for v in xy],lon=round(float(lo),6),lat=round(float(la),6)); st=[l['status'] for l in s['lines']]; s['status']='O' if 'O' in st else 'U' if 'U' in st else 'P'
        if sid in grounds and set(grounds[sid])==set(l['line'] for l in s['lines']) and 'ground_ref' not in s: s['ground']=round(float(np.median(list(grounds[sid].values()))),1)
        if 'ground_ref' in s:
            for l in s['lines']: l['depth']=round(s['ground']-l['z_rail'],2)
    json.dump(rep,open(R+'stopfix.json','w'),ensure_ascii=False,indent=0); json.dump(J,open(fo+'.tmp','w'),ensure_ascii=False,separators=(',',':')); os.replace(fo+'.tmp',fo)
    for r in sorted(rep,key=lambda r:('OUP'.index(r.get('status','P')),-r.get('moved',0))): print(r)
if __name__=='__main__': main(*sys.argv[1:3])
