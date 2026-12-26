"""geom + z + stations -> data/derived/rail.json, rail_verts.npy, rail_vattr.npy, station_candidates.json"""
import gc,pickle,json,math,sys,collections,re,os,time
import numpy as np, shapely
from shapely.geometry import Polygon,LineString,Point
sys.path.insert(0,'/home/user/prd-atlas/src/common')
from proj import ll2xy,xy2ll,EXTENT
from linecfg import *
from anchors import TRAIN,depth_n
import hk
FOREIGN=[]
def foreign(P,p,cls,pos):
    """platform of another railway above or below: its long axis crosses the own track, or a metro platform of main line length"""
    if cls=='metro' and p['length']>400: return True
    c=np.array(P.minimum_rotated_rectangle.exterior.coords); e=np.diff(c[:3],axis=0); h=np.hypot(*e.T); k=int(h.argmax())
    if h[k]<3*h[1-k]: return False
    an=[]
    for q in p['tracks']:
        X=LineString(pos[q[0]][max(0,q[1]-14):q[1]+15,:2]); t=X.project(P.centroid); u=np.subtract(X.interpolate(t+8).coords[0],X.interpolate(max(0,t-8)).coords[0]); an.append(math.degrees(math.acos(min(1,abs(float(u@e[k]))/(math.hypot(*u)*h[k]+1e-9)))))
    return bool(an) and min(an)>60
R='/home/user/prd-atlas/data/raw/rail/'; D='/home/user/prd-atlas/data/derived/'; O=os.environ.get('RAIL_OUT',D)      # RAIL_OUT: trial export into another folder
TL={'SZ11':186,'SZ14':186,'SZ13':186,'SZ20':186,'SZ16':120,'SZ12':140,'SZ3':118,'SZ6B':140,'GZ4':72,'GZ5':107,'GZ6':72,'GZ3':118,'GZ7':118,'GZ9':118,'GZ14':118,'GZ21':118,'GZ18':186,'GZ22':186,'GZ18S':186,'GH':186,'FB':186,'GF':78,'GZ12':120,'GZ10':118,'GZ13':186,'GZ11':186,'FS2':118,'FS3':118,'DG1':118,'DG2':120,'MOT':46,'MOH':46,'MOSP':46,'APM':40,'QYM':45,'SKY':30,'DRL':95,'SIL':68,'HKT':20,'LR':40,'PEAK':40,'GZH':215,'EKL':40,'KTG':40}
HEIGHT=lambda l: .9 if l['cls'] in('metro','ic','hsr','apm') else .3
def main():
    t0=time.time(); g=pickle.load(open(R+'geom.pkl','rb')); g.pop('xy',None); g.pop('adjn',None); Z=pickle.load(open(R+'z.pkl','rb')); SS=pickle.load(open(R+'stn.pkl','rb')); net=pickle.load(open(R+'net.pkl','rb')); N=net['nodes']
    OW,ON,ORL=pickle.load(open(R+'osm.pkl','rb')); del OW,ORL; ON={i:v for i,v in ON.items() if 'entrance' in str(v[2].get('railway','')) or v[2].get('entrance') or v[2].get('construction:railway')=='subway_entrance'}; gc.collect(); LN=lines(); WT=g['ways'];ch=g['chains'];pos=g['pos'];ci=g['ci'];ew=g['ew'];used=g['used']
    V=[];VA=[];nv=0
    def emit(P,A):
        nonlocal nv
        V.append(np.asarray(P,'f4'));VA.append(np.asarray(A,'u1')); v0=nv; nv+=len(P); return v0,len(P)
    def nodes3(path,ws):
        """per node: x y z ground, per edge: struct, q"""
        n=len(path); X=np.zeros((n,4)); st=np.zeros(n-1,int); q=np.ones(n-1,int); have=np.zeros(n,bool)
        for k,(a,b) in enumerate(zip(path,path[1:])):
            e=(min(a,b),max(a,b))
            if ws[k] is None or e not in ci: st[k]=-1; continue
            c,i=ci[e]; j,j2=(i,i+1) if ch[c][i]==a else (i+1,i)
            for kk,jj in((k,j),(k+1,j2)):
                if not have[kk]: X[kk]=(*pos[c][jj],Z['z'][c][jj],Z['g'][c][jj]); have[kk]=True
            st[k]=Z['stc'][c][i]; w=WT[ws[k]]; q[k]=3 if w[2].get('est') else 1
            if Z['wat'][c][i] and st[k]==2: st[k]=4                      # bridge over water
        return X,st,q
    def dense(X,st,q):
        """subdivide: <=10 m on curves, <=40 m on straights; returns verts [x y z ground], attr, index of node k"""
        n=len(X); d=np.maximum(np.hypot(*np.diff(X[:,:2],axis=0).T),1e-6); T=np.zeros_like(X)
        for c in range(4):
            m=np.diff(X[:,c])/d; T[1:-1,c]=(m[:-1]*d[1:]+m[1:]*d[:-1])/(d[:-1]+d[1:]); T[0,c]=m[0];T[-1,c]=m[-1]
        u=T[:,:2]/np.maximum(np.hypot(T[:,0],T[:,1]),1e-9)[:,None]; th=np.arccos(np.clip((u[:-1]*u[1:]).sum(1),-1,1)); th[d<3]=0
        sharp=np.zeros(n,bool); du=np.diff(X[:,:2],axis=0)/d[:,None]; ca=(du[:-1]*du[1:]).sum(1); sharp[1:-1]=ca<.9
        out=[];att=[];idx=np.zeros(n,int); k0=0
        for i in range(n-1):
            k=max(1,int(math.ceil(d[i]/(9. if th[i]>.006 else 42.)))); 
            if sharp[i] or sharp[i+1]: k=1
            t=np.arange(k)[:,None]/k; h=d[i]
            out.append((2*t**3-3*t**2+1)*X[i]+(t**3-2*t**2+t)*h*T[i]+(-2*t**3+3*t**2)*X[i+1]+(t**3-t**2)*h*T[i+1]); idx[i]=k0; k0+=k
            att.append(np.tile([max(st[i],0),q[i],0],(k,1)))
        out.append(X[-1:]); att.append(att[-1][-1:]); idx[-1]=k0; return np.vstack(out),np.vstack(att),idx
    LINES={}; TR=[]; PATH=[]; runinfo={}
    sig=collections.defaultdict(set); eq={}
    for ri,r in enumerate(g['routes']):
        for j,run in enumerate(r['runs']):
            for a,b,w in zip(run['path'],run['path'][1:],run['ways']):
                if w is not None: sig[(r['line'],min(a,b),max(a,b))].add((ri,j))
    it_={}; sig={k:it_.setdefault(frozenset(v),frozenset(v)) for k,v in list(sig.items())}; gc.collect()
    brk=collections.defaultdict(set)         # nodes where a run of the line starts, ends, jumps or passes twice
    for ri,r in enumerate(g['routes']):
        for j,run in enumerate(r['runs']):
            p=run['path']; 
            if len(p)<2: continue
            brk[r['line']]|={p[0],p[-1]}; brk[r['line']]|={a for a,b,w in zip(p,p[1:],run['ways']) if w is None}|{b for a,b,w in zip(p,p[1:],run['ways']) if w is None}
            c_=collections.Counter((min(a,b),max(a,b)) for a,b in zip(p,p[1:])); tw=[c_[(min(a,b),max(a,b))]>1 for a,b in zip(p,p[1:])]
            brk[r['line']]|={p[i] for i in range(1,len(p)-1) if tw[i]!=tw[i-1]}
    done={}                                  # (line,edge) -> (track, position in track)
    def qz_of(line,c,s): return 2
    for ri,r in enumerate(g['routes']):
        lid=r['line']; l=LN[lid]; pr=[]
        for j,run in enumerate(r['runs']):
            path,ws=run['path'],run['ways']
            if len(path)<2: pr.append(None); continue
            X,st,q=nodes3(path,ws); D3,A3,idx=dense(X,st,q); segs=[]; k=0; n=len(path)
            while k<n-1:
                e=(lid,min(path[k],path[k+1]),max(path[k],path[k+1]))
                if ws[k] is None: k+=1; continue
                if e in done:
                    t,m0=done[e]; k1=k
                    while k1<n-1 and ws[k1] is not None and done.get((lid,min(path[k1],path[k1+1]),max(path[k1],path[k1+1])),(None,))[0]==t: k1+=1
                    m1=done[(lid,min(path[k1-1],path[k1]),max(path[k1-1],path[k1]))][1]; rv=m1<m0
                    if k1==k+1: q_=TR[t]; e0=np.vstack(V[t:t+1])[:,:2]; rv=math.dist(e0[0],X[k,:2])>math.dist(e0[-1],X[k,:2])
                    segs.append([t,int(rv)]); 
                    for q_ in range(k,k1+1): runinfo.setdefault((ri,j),{}).setdefault(q_,(t,None))
                    k=k1; continue
                s0=sig[e]; k1=k
                while k1<n-1 and ws[k1] is not None and sig[(lid,min(path[k1],path[k1+1]),max(path[k1],path[k1+1]))]==s0 and (lid,min(path[k1],path[k1+1]),max(path[k1],path[k1+1])) not in done and st[k1]>=0 and (k1==k or path[k1] not in brk[lid]): 
                    done[(lid,min(path[k1],path[k1+1]),max(path[k1],path[k1+1]))]=(len(TR),k1); k1+=1
                P=D3[idx[k]:idx[k1]+1].copy();A=A3[idx[k]:idx[k1]+1].copy(); L=np.hypot(*np.diff(P[:,:2],axis=0).T).sum()
                both=len({b for a,b in s0})==2 and len(s0)%2==0
                two=both and lid not in NOTWO and L>250 and (r['status']!='O' or any(WT[w][2].get('tracks')=='2' for w in ws[k:k1] if w))
                base=dict(line=lid,status=r['status'],len=round(float(L),1),runs=sorted(map(list,s0)))
                if two:
                    s=np.r_[0,np.cumsum(np.hypot(*np.diff(P[:,:2],axis=0).T))]; hs=2.45 if l['cls'] in('hsr','ic') else 2.1 if l['cls'] in('tram','lrt','apm') else np.where((A[:,0]==1),5.5,2.2)
                    t=np.gradient(P[:,:2],axis=0);t/=np.maximum(np.hypot(*t.T),1e-9)[:,None]; nrm=np.c_[t[:,1],-t[:,0]]; w=np.ones(len(P)); 
                    if k>0: w=np.minimum(w,s/150)
                    if k1<n-1: w=np.minimum(w,(s[-1]-s)/150)
                    w=w*w*(3-2*w); sg=-1 if l['sys'] in LEFT else 1; hs=np.convolve(np.pad(np.broadcast_to(hs,len(P)),6,mode='edge'),np.ones(13)/13,'valid'); A[:,1]=np.maximum(A[:,1],2)
                    for side in(1,-1):
                        Q=P.copy(); Q[:,:2]+=nrm*(w*hs*sg*side)[:,None]; v0,m=emit(Q,A); TR.append(dict(base,id=len(TR),v0=v0,nv=m,dir=0 if side==1 else 1,twin=1))
                    a=len(TR)-2; segs.append([a if j==0 else a+1,0])
                    for q_ in range(k,k1): done[(lid,min(path[q_],path[q_+1]),max(path[q_],path[q_+1]))]=(a+(1-j),q_)
                else:
                    v0,m=emit(P,A); segs.append([len(TR),0]); TR.append(dict(base,id=len(TR),v0=v0,nv=m,dir=j if not both else 2))
                k=k1
            runinfo[(ri,j)]=(D3,A3,idx,X); s=np.hypot(*np.diff(D3[:,:2],axis=0).T).sum(); pr.append(dict(tracks=segs,len=round(float(s),1)))
        PATH.append(dict(line=lid,status=r['status'],stations=[N[i]['sid'] for i in r['nodes'] if not N[i].get('via')],exit=r['exit'],dirs=pr))
    print(len(TR),'line tracks',nv,'vertices',round(time.time()-t0,1))
    nline=nv; VL,VLA=np.vstack(V),np.vstack(VA); V.clear(); VA.clear(); sig=None; gc.collect(); V=[];VA=[];nv=0
    # ---- physical tracks: every rail track once (running lines, crossovers, sidings, yards, freight)
    OT=[]; twe=collections.defaultdict(set)
    for (lid,a,b),(t,_) in done.items():
        if TR[t].get('twin'): twe[(a,b)].add(t)
    first=set()
    for (lid,a,b),(t,_) in done.items():
        if TR[t].get('twin') and (a,b) in twe and t==min(twe[(a,b)]): first.add(t)
    for t in sorted(first):
        for tt in((t,t^1) if False else (t,t+1 if t+1<len(TR) and TR[t+1].get('twin') and TR[t+1]['runs']==TR[t]['runs'] else t-1)):
            if any(o.get('src')==tt for o in OT): continue
            q=TR[tt]; v0,m=emit(VL[q['v0']:q['v0']+q['nv']],VLA[q['v0']:q['v0']+q['nv']]); OT.append(dict(kind='main',status=q['status'],rail={'hsr':'rail','ic':'rail','lrt':'light_rail','tram':'tram'}.get(LN[q['line']]['cls'],'subway'),lines=[q['line']],name=None,el=None,gauge=None,v0=v0,nv=m,len=q['len'],twin=1,src=tt))
    for c,cc in enumerate(ch):
        k=0;n=len(cc); e=[(min(a,b),max(a,b)) for a,b in zip(cc,cc[1:])]
        def attr(x):
            w=WT[ew[x]]; t=w[2]; return (t.get('service') or 'main',w[0],w[1],tuple(sorted(used.get(x,()))),t.get('name'),t.get('electrified'),t.get('gauge'),t.get('voltage'),t.get('highspeed'),x in twe)
        sv=[attr(x) for x in e]
        while k<n-1:
            k1=k
            while k1<n-1 and sv[k1]==sv[k]: k1+=1
            q=sv[k]
            if not q[9]:
                X=np.c_[pos[c][k:k1+1],Z['z'][c][k:k1+1],Z['g'][c][k:k1+1]]; st=np.array(Z['stc'][c][k:k1]); wt=np.array(Z['wat'][c][k:k1]); st=np.where((st==2)&wt,4,st); L=np.hypot(*np.diff(X[:,:2],axis=0).T).sum()
                if L>.5 and len(X)>1:
                    D3,A3,_=dense(X,st,np.full(k1-k,3 if WT[ew[e[k]]][2].get('est') else 1)); v0,m=emit(D3,A3); OT.append(dict(kind=q[0],status={'O':'O','C':'U','P':'P'}[q[1]],rail=q[2],lines=list(q[3]),name=q[4],el=q[5],gauge=q[6],volt=q[7],hs=1 if q[8]=='yes' else 0,v0=v0,nv=m,len=round(float(L),1),ends=[int(cc[k]),int(cc[k1])]))
            k=k1
    PV,PA=np.vstack(V),np.vstack(VA); V.clear(); VA.clear(); V.append(PV); VA.append(PA); pos_keep=pos; done=twe=None; gc.collect(); print(len(OT),'physical tracks',round(sum(o['len'] for o in OT)/1000),'km',len(PV),'vertices')
    DK,DQ=decks(OT,PV,PA)
    # ---- stations
    STR=SS['ST'];PL=SS['PL'];BX={}
    for i,p,t in SS['BX']: BX.setdefault(i,(p,t))
    HKs=collections.defaultdict(list)
    import tiledeck; tiledeck.override(g.get('hk',[]))
    for h in g.get('hk',[]): h['node'] is not None and HKs[(h['line'],h['node'])].append(h)
    S=[np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))] for p in pos]
    byn=collections.defaultdict(list)
    for (lid,nd),r in STR.items(): byn[nd].append(r)
    r1=lambda a:[round(float(v),2) for v in a]; poly=lambda P:[r1(p) for p in np.asarray(P.exterior.coords)[:-1]]
    ST=[]; import hkground; HX={}
    for q in json.load(open(D+'hk_station_levels.json'))['stations']:
        ex,kind=hkground.exits(q)
        if ex: HX[q['slug']]=(ex,kind)
    for nd in sorted(byn):
        if N[nd].get('via'): continue
        a=N[nd]; rs=byn[nd]; pts=np.array([u['xy'] for r in rs for u in r['runs']]); w=np.array([1. if r['status']=='O' else .01 for r in rs for u in r['runs']]); 
        xy=(pts*w[:,None]).sum(0)/w.sum(); lo,la=xy2ll(*xy); rec=dict(id=a['sid'],zh=a['zh'],en=a['en'],alt=a['alt'],position={'O':'osm','stop':'osm','name:':'osm-place','interp':'interpolated'}.get(a['src'],a['src']),lon=round(float(lo),6),lat=round(float(la),6),xy=r1(xy),status='O' if any(r['status']=='O' for r in rs) else 'U' if any(r['status']=='U' for r in rs) else 'P',ground=round(float(np.median([r['ground'] for r in rs])),1),lines=[])
        for r in rs:
            lid=r['line'];l=LN[lid]; stops=[]; seen=set()
            for u in r['runs']:
                c,jn=u['c'],u['j']; ty=0
                if PATH[u['path']]['dirs'][u['rev']]: PATH[u['path']]['dirs'][u['rev']].setdefault('s',{})[N[nd]['sid']]=round(u['s'],1)
                if (c,jn) in seen: continue
                seen.add((c,jn)); P=pos[c]; i=min(max(jn,1),len(P)-2) if len(P)>2 else 0; h=P[min(i+1,len(P)-1)]-P[max(i-1,0)]; e=min(max(jn-0,0),len(Z['stc'][c])-1)
                D3=runinfo[(u['path'],u['rev'])]; stops.append(dict(dir=u['rev'],xy=r1(P[jn]),z=round(float(Z['z'][c][jn]),2),brg=round(float(np.degrees(np.arctan2(*h))%360),1),struct=['surface','tunnel','viaduct','embankment'][int(Z['stc'][c][e])],s=round(u['s'],1),path=u['path'],_c=c,_j=jn))
            z=float(np.mean([s['z'] for s in stops])); L=dict(line=lid,status=r['status'],z_rail=round(z,2),depth=round(rec['ground']-z,2),qxy=3 if r['how']=='interp' else 2 if r['how']=='proj' else 1,qz=r['qz'],z_src=r['src'] or 'structure rule',ulev=r['ulev'],stops=stops,platforms=[]); (lid,nd) in net.get('closed',()) and L.__setitem__('in_service',False)
            hp=HKs.get((lid,nd)); trs=[(s,LineString(pos[s['_c']][max(0,s['_j']-9):s['_j']+10]) if len(pos[s['_c']])>1 else None) for s in stops]
            if hp:
                L['qz']=0; L['z_src']='LandsD 3D indoor map (platform level)'; L['qxy']=0; L['slug']=hp[0]['slug']
                for h in hp: 
                    L['platforms'].append(dict(track_centre=[r1(p_) for p_ in np.array(shapely.simplify(LineString(h['tce']),.05).coords)],ref=h['no'],q=0,type='edge',edge=[r1(p) for p in h['edge']],length=h['len'],z=round(h['zp'],2),level=h['lev'],dir=h['rev'],doors=h['doors']))
                    if 'zp_indoor' in h: L['platforms'][-1].update(z_indoor=round(h['zp_indoor'],2),z_src=h['fsrc'],qz=h['fq']); L['z_src']=h['fsrc']; L['qz']=h['fq']
                L['z_rail']=round(float(np.mean([h['z'] for h in hp])),2); L['depth']=round(rec['ground']-L['z_rail'],2)
            for p in ([] if hp else r['plat']):
                P=PL[p['i']]['poly']; zt=[]; ed=[]
                if foreign(P,p,l['cls'],pos): FOREIGN.append((rec['zh'],lid,p['id'],round(p['length']))); continue
                for c,jn,rv,d,ov in p['tracks']:
                    ls=LineString(pos[c][max(0,jn-14):jn+15]); co=np.array(P.exterior.coords); pr=hk.proj(np.array(ls.coords),co); near=pr[:,1]<d+1.6
                    # platform edge = part of the outline running along the track
                    seg=[]; best=[]
                    for a_,b_,na,nb in zip(co[:-1],co[1:],near[:-1],near[1:]):
                        if na and nb and np.hypot(*(b_-a_))>.1: seg+= [a_,b_] if not seg else [b_]
                        else: best=max(best,seg,key=len); seg=[]
                    best=max(best,seg,key=len); zz=float(np.interp(pr[:,0].mean(),np.r_[0,np.cumsum(np.hypot(*np.diff(np.array(ls.coords),axis=0).T))],Z['z'][c][max(0,jn-14):jn+15])); zt.append(zz); ed.append(dict(dir=rv,gap=d,line=[r1(x) for x in best]))
                dirs={e['dir'] for e in ed}; L['platforms'].append(dict(id=p['id'],ref=p['ref'],q=1,type='island' if len(p['tracks'])>1 and p['width']>2 else 'side',poly=poly(P),edges=ed,length=round(p['length'],1),width=round(p['width'],1),z=round(float(np.mean(zt))+HEIGHT(l),2),qz=L['qz'],level=p['level'],layer=p['layer'],dir=sorted(dirs)))
            if not L['platforms'] and stops:
                TLn=TL.get(lid,TRAIN[l['cls']] if l['cls']!='metro' else 140); s=stops[0]; b=math.radians(s['brg']); f=np.array([math.sin(b),math.cos(b)]); rt=np.array([f[1],-f[0]]); p0=np.array(s['xy']); add=lambda c0,wd,z,ty,dr:L['platforms'].append(dict(q=2 if r['how']=='pick' else 3,type=ty,poly=[r1(c0+f*sx*TLn/2+rt*sy*wd/2) for sx,sy in((-1,-1),(1,-1),(1,1),(-1,1))],length=TLn,width=round(wd,1),z=round(z+HEIGHT(l),2),dir=dr))
                o=[t for t in stops[1:] if t['dir']!=s['dir']]
                if o:
                    v=np.array(o[0]['xy'])-p0; dx=float(v@rt); dz=o[0]['z']-s['z']; mid=p0+rt*dx/2
                    if abs(dz)>3.5: add(p0+rt*(np.sign(dx) or 1)*5.2,7.,s['z'],'stacked',[s['dir']]); add(p0+rt*(np.sign(dx) or 1)*5.2,7.,o[0]['z'],'stacked',[o[0]['dir']])
                    elif 7<abs(dx)<34: add(mid,abs(dx)-3.3,z,'island',[0,1])
                    elif abs(dx)<=7: 
                        wd=2.5 if l['cls'] in('tram','lrt') else 5.; sd=np.sign(dx) or 1; add(p0-rt*sd*(1.65+wd/2),wd,z,'side',[s['dir']]); add(p0+rt*(dx+sd*(1.65+wd/2)),wd,z,'side',[o[0]['dir']])
                else: wd=2.5 if l['cls'] in('tram','lrt') else 5.; add(p0+rt*(1.65+wd/2),wd,z,'side',[0,1])
            bx=r['box'] and BX.get(r['box'])
            if bx: L['box']=dict(id=r['box'],poly=poly(bx[0]),levels_underground=r['ulev'],levels=bx[1].get('building:levels'))
            for s in stops: s.pop('_c');s.pop('_j')
            rec['lines'].append(L)
        sl=next((L['slug'] for L in rec['lines'] if 'slug' in L),None)
        if sl in HX:                                               # depth from surveyed exits, not from the terrain model
            ex,kind=HX[sl]; zs=np.array([z for _,z in ex]); med=float(np.median(zs)); i=int(np.argmin(abs(zs-med))); rec['ground_model']=rec['ground']; rec['ground']=round(float(zs[i]),2); rec['ground_ref']=('Exit '+ex[i][0]) if kind=='exit' and ex[i][0]!='?' else kind; rec['ground_q']=0; rec['ground_range']=[round(float(zs.min()),2),round(float(zs.max()),2)]; rec['exit_levels']=[[k_,z_] for k_,z_ in ex]
            for L in rec['lines']: L['depth']=round(rec['ground']-L['z_rail'],2); L['depth_range']=[round(rec['ground_range'][0]-L['z_rail'],2),round(rec['ground_range'][1]-L['z_rail'],2)]
        else: rec['ground_q']=2
        ST.append(rec)
    # leaving directions: where the line goes from each station
    SI={x['id']:x for x in ST}; nmz=lambda i:(SI[i]['zh'],SI[i]['en']) if i in SI else (None,None)
    for pi,p in enumerate(PATH):
        ring=p['stations'][0]==p['stations'][-1]
        for j,d in enumerate(p['dirs']):
            if not d: continue
            X=runinfo[(pi,j)][0]; ss=np.r_[0,np.cumsum(np.hypot(*np.diff(X[:,:2],axis=0).T))]; sq=p['stations'] if j==0 else p['stations'][::-1]; sm=d.get('s',{}); at=lambda v:np.array([np.interp(v,ss,X[:,c]) for c in range(3)])
            for q,sid in enumerate(sq):
                if sid not in sm or sid not in SI: continue
                if q==len(sq)-1 and not p['exit'] : continue
                if q==len(sq)-1 and (ring or (p['exit'] and j==1)): continue
                if q==0 and p['exit'] and j==1 and False: continue
                nx=next((z_ for z_ in sq[q+1:] if z_ in SI),None); v=sm[sid]; e=min(v+160,ss[-1]); 
                if e-v<20: continue
                A_,B_=at(v),at(e); tm=None if ring or (p['exit'] and j==0) else sq[-1]; L=next((l for l in SI[sid]['lines'] if l['line']==p['line']),None)
                if not L: continue
                o=dict(path=pi,dir=j,status=p['status'],next=nx,next_zh=nmz(nx)[0],next_en=nmz(nx)[1],term=tm,term_zh=nmz(tm)[0],term_en=nmz(tm)[1],beyond=p['exit'] if tm is None and not ring else None,ring=ring,brg=round(float(np.degrees(np.arctan2(B_[0]-A_[0],B_[1]-A_[1]))%360),1),xy=r1(A_[:2]),ahead=r1(B_))
                L.setdefault('leaving',[]).append(o)
    # entrances
    from scipy.spatial import cKDTree
    from route import key
    E=[];
    for i,(lo,la,t) in ON.items():
        if t.get('railway') in('subway_entrance','train_station_entrance') or (t.get('entrance') and t.get('subway')=='yes') or t.get('construction:railway')=='subway_entrance': E.append((i,*map(float,ll2xy(lo,la)),t))
    T=cKDTree([s['xy'] for s in ST]); ne=0
    KS=[{key(s['zh'])}|{key(a[0]) for a in s['alt']} for s in ST]
    for i,x,y,t in E:
        d,ii=T.query((x,y),k=6); nm=key(re.sub(r'(地铁)?站?\s*[A-Z]?\d*\s*(出入口|出口|入口|口).*$','',t.get('name') or '')); b=None
        for dd,j in zip(d,ii):
            if dd<900 and nm and nm in KS[j]: b=j;break
        if b is None and d[0]<(420 if ST[ii[0]]['lines'][0]['stops'][0]['struct']!='x' else 0): b=ii[0]
        if b is None: continue
        ref=t.get('ref') or (re.search(r'([A-Z]\d{0,2})\s*(号)?(出入口|出口|口)?$',t.get('name') or '') or [None,None])[1]
        ST[b].setdefault('entrances',[]).append(dict(ref=ref,xy=r1((x,y)),name=t.get('name'),level=t.get('level'),q=1)); ne+=1
    print(len(ST),'stations',ne,'entrances of',len(E))
    # passages mapped in OSM
    f=R+'passages.pkl'; PS=[]
    if os.path.exists(f):
        for P,t in pickle.load(open(f,'rb')):
            d,j=T.query(P.mean(0))
            if d<350: ST[j].setdefault('passages',[]).append(dict(kind=t.get('highway'),level=t.get('level'),layer=t.get('layer'),name=t.get('name'),line=[r1(p) for p in P]))
    # depots: clusters of yard tracks
    DEP=depots(OT,V,ST)
    # lines
    LL=[]; 
    order=[];[order.append(p['line']) for p in PATH if p['line'] not in order]
    for lid in order:
        l=LN[lid]; ps=[i for i,p in enumerate(PATH) if p['line']==lid]; ts=[t for t in TR if t['line']==lid]; stt=[p['status'] for p in PATH if p['line']==lid]
        LL.append(dict(id=lid,badge=l['badge'],zh=l['zh'],en=l['en'],system=l['sys'],cls=l['cls'],colour=l['col'],status='O' if 'O' in stt else 'U' if 'U' in stt else 'P',paths=ps,tracks=[t['id'] for t in ts],track_km={s:round(sum(t['len'] for t in ts if t['status']==s)/1000,2) for s in('O','U','P') if any(t['status']==s for t in ts)}))
    # extra lines mapped in OSM but absent from the schematic list
    EX=collections.defaultdict(list)
    for i,o in enumerate(OT):
        n=o['name'] or ''
        for rx,(id_,zh,en,sy,co,cl) in EXTRA.items():
            if re.search(rx,n) and (o['status']!='O' or 'APM' in id_ or id_ in('SSLT',)) and o['kind'] in('main',) and not o['lines']: EX[id_].append(i); o['lines']=[id_]
    for rx,(id_,zh,en,sy,co,cl) in EXTRA.items():
        if EX.get(id_): LL.append(dict(id=id_,badge='',zh=zh,en=en,system=sy,cls=cl,colour=co,status=min((OT[i]['status'] for i in EX[id_]),key='OUP'.index),extra=True,phys=EX[id_],km=round(sum(OT[i]['len'] for i in EX[id_])/1000,1)))
    J=dict(meta=dict(crs='PRDTM',verts='rail_verts.npy f4 [K,4]: x y z_rail ground (m msl)',attr='rail_vattr.npy u1 [K,3]: struct (0 surface 1 tunnel 2 viaduct 3 embankment/cutting 4 bridge over water), q_xy, q_z',phys_verts='rail_phys.npy f4 [K,6]: x y z_rail ground deck_left deck_right (m from the track centre to the deck or ballast edge, left/right of travel; neighbouring tracks on one deck meet at the midline)',phys_attr='rail_phys_attr.npy u1 [K,4]: struct, q_xy, q_z, q_deck',q='0 official 1 OSM/mapped/documented 2 rule/offset 3 estimated alignment',generated=time.strftime('%F %T')),lines=LL,paths=PATH,tracks=TR,phys=OT,depots=DEP,stations=ST,walking_links=[[N[a_]['sid'],N[b_]['sid']] for a_,b_ in net.get('links',[])])
    # z quality along tracks from the stations at both ends
    A=VLA; pa=np.array([t['xy'] for s_ in ST for L in s_['lines'] for t in L['stops']]); own=[(L['line'],L['qz']) for s_ in ST for L in s_['lines'] for t in L['stops']]
    byl=collections.defaultdict(list); [byl[l].append(i) for i,(l,q) in enumerate(own)]; qa=np.array([q for _,q in own]); KD={l:(cKDTree(pa[i]),np.array(i)) for l,i in byl.items()}
    def qz(ls,P):
        q=np.full(len(P),2)
        for l in ls:
            if l in KD: dd,k=KD[l][0].query(P); q=np.minimum(q,np.where(dd<150,qa[KD[l][1][k]],2))
        return q
    for t in TR: sl=slice(t['v0'],t['v0']+t['nv']); A[sl,2]=qz([t['line']],VL[sl,:2])
    for o in OT: sl=slice(o['v0'],o['v0']+o['nv']); PA[sl,2]=qz(o['lines'],PV[sl,:2])
    out={'rail_verts.npy':VL,'rail_vattr.npy':A,'rail_phys.npy':np.c_[PV,DK].astype('f4'),'rail_phys_attr.npy':np.c_[PA,DQ].astype('u1')}   # all files are swapped together
    for f_,a_ in out.items():
        with open(O+f_+'.tmp','wb') as h_: np.save(h_,a_)
    print('platforms of another railway left out',len(FOREIGN),FOREIGN)
    json.dump(J,open(O+'rail.json.tmp','w'),ensure_ascii=False,separators=(',',':'),default=lambda o:int(o) if isinstance(o,np.integer) else float(o))
    for f_ in(*out,'rail.json'): os.replace(O+f_+'.tmp',O+f_)
    import resource; print('peak MB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024); print('rail.json',round(os.path.getsize(O+'rail.json')/1e6,1),'MB',round(time.time()-t0,1),'s')
def decks(OT,PV,PA):
    """lateral distance from each track centre to the edge of its deck / track bed"""
    from scipy.spatial import cKDTree
    n=len(PV); own=np.zeros(n,int); H=np.zeros((n,2)); C=np.zeros(n)
    W=dict(subway=2.9,rail=3.3,light_rail=2.2,tram=1.9,monorail=1.1)
    S=[];SO=[];SH=[];SZ=[];SC=[]
    for i,o in enumerate(OT):
        sl=slice(o['v0'],o['v0']+o['nv']); P=PV[sl,:2].astype(float); t=np.gradient(P,axis=0) if len(P)>1 else np.ones((1,2)); t/=np.maximum(np.hypot(*t.T),1e-9)[:,None]; H[sl]=t; own[sl]=i; c=W.get(o['rail'],2.9)+(.4 if o.get('hs') or set(o['lines'])&HS else 0); C[sl]=c
        s_=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; g=np.arange(0,s_[-1]+4,8.); g[-1]=min(g[-1],s_[-1]); S.append(np.c_[np.interp(g,s_,P[:,0]),np.interp(g,s_,P[:,1])]); SZ.append(np.interp(g,s_,PV[sl,2])); SO.append(np.full(len(g),i)); SC.append(np.full(len(g),c))
    S=np.vstack(S);SO=np.concatenate(SO);SZ=np.concatenate(SZ);SC=np.concatenate(SC); T=cKDTree(S); X=PV[:,:2].astype(float); dl=C.copy();dr=C.copy(); DQ=np.full(n,2)
    todo=np.where(PA[:,0]!=1)[0]
    for a in range(0,len(todo),40000):
        ii=todo[a:a+40000]; dd,kk=T.query(X[ii],k=24,distance_upper_bound=14.)
        ok=np.isfinite(dd); kk=np.where(ok,kk,0); v=S[kk]-X[ii][:,None]; lat=v[...,0]*-H[ii][:,None,1]+v[...,1]*H[ii][:,None,0]; lon=np.abs(v[...,0]*H[ii][:,None,0]+v[...,1]*H[ii][:,None,1])
        ok&=(SO[kk]!=own[ii][:,None])&(lon<6)&(np.abs(SZ[kk]-PV[ii,2][:,None])<1.5)
        lim=C[ii][:,None]+SC[kk]+1.2
        for sg,arr in((1,dl),(-1,dr)):
            g=np.where(ok&(lat*sg>1.2)&(lat*sg<lim),lat*sg,np.inf); m=g.min(1); arr[ii]=np.where(np.isfinite(m),m/2,arr[ii])
    f=R+'bridgepoly.pkl'                                             # mapped bridge outlines
    if os.path.exists(f):
        BP=[shapely.make_valid(Polygon(p)) for p,_ in pickle.load(open(f,'rb')) if len(p)>3]; tr=shapely.STRtree(BP); vi=np.where((PA[:,0]==2)|(PA[:,0]==4))[0]; q=tr.query(shapely.points(X[vi]),predicate='within')
        for a,bq in zip(*q):
            i=vi[a]; b=BP[bq].boundary
            for sg,arr in((1,dl),(-1,dr)):
                if arr[i]<C[i]-1e-6: continue                       # shared deck: midline to the neighbour
                h=np.array([-H[i,1],H[i,0]])*sg; I=shapely.intersection(b,LineString([X[i],X[i]+h*9.])); 
                if not I.is_empty:
                    d=I.distance(Point(X[i])); 
                    if d>1.2: arr[i]=d; DQ[i]=1
    print('deck edges mapped at',int((DQ==1).sum()),'of',int(((PA[:,0]==2)|(PA[:,0]==4)).sum()),'viaduct vertices'); return np.c_[dl,dr],DQ
HS={'GSR','JGH','GGH','GZJ','JZH','XSH','GSH','GST','XRL','HSJ','SSH','HZZ','HGH','HGZA'}
EXTRA={'广州地铁8号线$':('GZ8E','8号线东延段','Line 8 East Ext.','GZ','#008C95','metro'),'佛山地铁13号线':('FS13','佛山13号线','Foshan Line 13','FS','#B07AA1','metro'),
 '佛山地铁3号线':('FS3E','佛山3号线东延/预留','Foshan Line 3 Ext.','FS','#002F87','metro'),'南珠高速':('NZH','南珠高铁','Nanning–Zhuhai HSR','HSR','#3C4650','hsr'),'中山轨道交通1号线':('ZS1','中山1号线','Zhongshan Line 1','ZS','#D98880','metro'),
 '黄埔有轨电车2号线':('THP2E','黄埔有轨2号线延伸','Huangpu Tram 2 Ext.','GZ','#E2725B','tram'),'黄埔有轨电车5':('THP5','黄埔有轨5号线','Huangpu Tram 5','GZ','#C39BD3','tram'),'广州地铁24号线':('GZ24','24号线','Line 24','GZ','#7E5AA6','metro'),
 '深圳宝安国际机场旅客':('SZAPM','深圳机场APM','Shenzhen Airport APM','SZ','#5B7FBF','apm'),'香港國際機場旅客|APM T1':('HKAPM','香港國際機場旅客捷運','HKIA Automated People Mover','HK','#5F7A8A','apm'),'华为松山湖':('SSLT','华为松山湖有轨电车','Huawei Songshan Lake Tram','DG','#A33','tram'),'深圳北联络线':('SZBL','深圳北联络线','Shenzhen North Link','HSR','#3C4650','hsr'),'中山站联络线':('ZSL','中山站联络线','Zhongshan Link','IC','#5F7A8A','ic'),'京港高速线':('GSHX','西丽—光明城联络','Xili HSR Link','HSR','#3C4650','hsr')}
def depots(OT,V,ST):
    from scipy.spatial import cKDTree
    from scipy.sparse.csgraph import connected_components
    import scipy.sparse as sp
    cum=np.cumsum([0]+[len(v) for v in V]); VV=np.vstack(V)[:,:3]; idx=[i for i,o in enumerate(OT) if o['kind'] in('yard',) or (o['kind']=='siding' and o['len']<900)]
    mid=np.array([VV[OT[i]['v0']+OT[i]['nv']//2,:2] for i in idx]); T=cKDTree(mid); pr=T.query_pairs(150,output_type='ndarray'); n,lab=connected_components(sp.coo_matrix((np.ones(len(pr)),(pr[:,0],pr[:,1])),shape=(len(idx),)*2)); out=[]
    NM=json.load(open('/home/user/metro-map/data/names.json')); nn=[];nx=[]
    for k,v in NM.items():
        if re.search('车辆段|停车场|車廠|车辆基地|动车|客整所|编组|车辆综合',k) and not re.search('地下停车|停车场出|公共停车',k):
            for lo,la,kd in v[:6]:
                if kd.startswith(('landuse','railway','name')) or '车辆' in k or '車廠' in k or '动车' in k: nn.append(k);nx.append(tuple(map(float,ll2xy(lo,la))))
    KN=cKDTree(nx)
    for c in range(n):
        m=[idx[i] for i in np.where(lab==c)[0]]; L=sum(OT[i]['len'] for i in m)
        if len(m)<8 or L<2000: continue
        P=np.vstack([VV[OT[i]['v0']:OT[i]['v0']+OT[i]['nv']] for i in m]); hull=shapely.concave_hull(shapely.MultiPoint(P[:,:2]),.25); d,j=KN.query(P[:,:2].mean(0)); 
        for i in m: OT[i]['depot']=len(out)
        out.append(dict(id=len(out),name=nn[j] if d<500 else None,n_tracks=len(m),km=round(L/1000,1),z=round(float(np.median(P[:,2])),1),rail=collections.Counter(OT[i]['rail'] for i in m).most_common(1)[0][0],hull=[[round(a,1) for a in p] for p in hull.exterior.coords] if hull.geom_type=='Polygon' else None))
    print(len(out),'depots/yards',[d['name'] for d in out if d['name']][:40]); return out
if __name__=='__main__': main()
