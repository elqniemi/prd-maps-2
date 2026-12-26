"""data/derived/bridge_nopier.json: where generic viaduct parts must not be drawn on long-span bridges. usage: nopier.py
One entry per bridge model (index files, kind bridge) and per bridge of bridges.json without a model:
 slug, name, poly [[x,y]…] PRDTM m (outline of the model deck + 3 m, or of the mapped main span), z [lo,hi] m msl, no_pier, no_girder, no_deck, spans [[x,y],[x,y],metres] main spans, model_piers
Only things whose reference height lies in z are affected, so quay roads and streets below a bridge stay."""
import json,glob,os,re,numpy as np,shapely,sys
A='/home/user/prd-atlas'; D=A+'/data/derived/'; sys.path.insert(0,A+'/src/common'); from proj import ll2xy
# main spans from the sources in docs/landmarks_*.md, metres; the mesh gives their position
MAIN=dict(fs_dongping_bridge=300,fs_fulong_xijiang_bridge=580,gz_haixin_bridge=198,gz_haiyin_bridge=175,gz_haizhu_bridge=48,gz_hedong_bridge=360,gz_huangpu_bridge_n=383,gz_huangpu_bridge_s=1108,gz_humen_bridge=888,gz_jiefang_bridge=83.6,gz_liede_bridge=219,gz_mingzhuwan_bridge=436,gz_nansha_bridge_e=1688,gz_nansha_bridge_w=1200,gz_panyu_bridge=380,gz_panzhong_bridge=340,gz_xinguang_bridge=428,gz_yajisha_bridge=360,jm_huangmaohai_bridge=1440,zh_gaolangang_bridge=700,zh_honghe_bridge=500,zh_hzmb_jianghai=516,zh_hzmb_jiuzhou=268,zh_hzmb_qingzhou=458,zh_jinhai_bridge=1020,zs_shenzhong_bridge=1666,zs_zhongshan_bridge=580,hk_kap_shui_mun_bridge=430,hk_stonecutters_bridge=1018,hk_ting_kau_bridge=923,hk_tsing_ma_bridge=1377,mo_sai_van_bridge=180,mo_friendship_bridge=112,mo_macau_bridge=280,mo_nobre_de_carvalho_bridge=73,sz_bay_bridge_hk=210,sz_bay_bridge_sz=180,dg_shiziyang=2180,hk_cross_bay_bridge=200,hk_tko_south_bridge=112,hk_hoi_ying_footbridge=111,hk_artist_square_bridge=75,sz_rainbow_bridge=150,sz_futian_lok_ma_chau_bridge=133.7,gz_luoxi_bridge=305,zh_hengqin2_bridge=400,fs_dongping_rail_bridge=286,zh_hengqin_bridge=120,fs_pingsheng_bridge=350,gz_haixingang_bridge=250,sz_bantian_bridge=132,sz_xinzhou_mouth_bridge=102,sz_xinzhou_river_bridge=93,hk_fo_tan_arch_bridge=103,sz_bay_park_n_footbridge=36)
OWN={'fs_dongping_rail_bridge'}   # the deck with the tracks is drawn by the rail layer; only the generic piers go
def model(e):
    z=np.load(f"{A}/data/models/{e['slug']}.npz"); x,y=map(float,ll2xy(e['lon'],e['lat'])); return (z['v'].astype('f8')+[x,y,float(e.get('z0') or 0)])[z['f']]
def deck(t):
    """deck level band and outline: upward faces wider than cables, joined"""
    n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); a=np.linalg.norm(n,axis=1)/2; up=(n[:,2]>1.6*a)&(a>.05); zc=t[:,:,2].mean(1); up&=zc>3.
    P=t[up]; w=a[up]; L=shapely.polygons(np.concatenate([P[:,:,:2],P[:,:1,:2]],1)); return P,w,L,zc[up]
def main():
    B=json.load(open(D+'bridges.json')); I=[e for p in sorted(glob.glob(A+'/data/models/index*.json')) for e in json.load(open(p)) if e['slug'] in MAIN]; miss=[e['slug'] for p in glob.glob(A+'/data/models/index*.json') for e in json.load(open(p)) if e.get('kind')=='bridge' and not e['slug'].endswith('_cableway') and e['slug'] not in MAIN]; print('bridge models',len(I),'without main span',miss); out=[]; used=set()
    for e in I:
        t=model(e); P,w,L,zc=deck(t); c=np.average(P.mean(1)[:,:2],axis=0,weights=w); q=P.mean(1)[:,:2]-c; ev,V=np.linalg.eigh((q*w[:,None]).T@q); d=V[:,1]; u=q@d; lo,hi=u.min(),u.max()
        # deck level = level with the largest upward area in slices along the bridge
        g=np.arange(lo,hi+20,20.); lev=np.full(len(g),np.nan); 
        for i,s in enumerate(g):
            k=(P[:,:,:2]-c)@d; m=(k.min(1)<=s)&(k.max(1)>=s)
            if m.any(): h,b=np.histogram(zc[m],bins=np.arange(2,120,2.),weights=np.minimum(w[m],400)); lev[i]=b[h.argmax()]+1
        dz=np.interp(((P.mean(1)[:,:2]-c)@d),g[np.isfinite(lev)],lev[np.isfinite(lev)]); near=(zc>dz-14)&(zc<dz+4)
        U=shapely.union_all(shapely.set_precision(L[near],.01)).buffer(3.5,join_style=2).buffer(-5,join_style=2).buffer(4.5,join_style=2); 
        if U.geom_type=='MultiPolygon': U=shapely.MultiPolygon([p for p in U.geoms if p.area>200])
        U=shapely.make_valid(U.simplify(.6)); parts=[shapely.Polygon(p.exterior) for p in (U.geoms if hasattr(U,'geoms') else [U]) if p.geom_type=='Polygon' and p.area>100]; tot=sum(p.area for p in parts)
        out.append(dict(slug=e['slug'],name=e.get('zh') or e.get('name') or e['slug'],len=round(hi-lo),lev=[float(v) for v in np.nanpercentile(lev,[8,97])],parts=len(parts),width=round(tot/(hi-lo),1),P=parts,c=c,d=d,lo=lo,hi=hi,t=t))
    return out
def lines():
    LI=np.load(D+'ln_items.npy',mmap_mode='r'); LV=np.load(D+'ln_verts.npy',mmap_mode='r'); return LI,LV,np.nonzero((np.asarray(LI['flags'])&1)>0)[0]
def spans(q):
    """main span(s): towers = highest places of the mesh along the axis"""
    t,c,d,n=q['t'],q['c'],q['d'],MAIN[q['slug']]; v=t.reshape(-1,3); u=(v[:,:2]-c)@d; top=v[:,2].max(); lev=np.median(q['lev']); pk=np.sort(u[v[:,2]>lev+.86*(top-lev)]); g=np.split(pk,np.nonzero(np.diff(pk)>25)[0]+1); m=np.array([a.mean() for a in g]); wd=max(a.max()-a.min() for a in g)
    if len(m)>1:
        D_=np.abs(np.abs(m[:,None]-m)-n); i,j=np.unravel_index(D_.argmin(),D_.shape)
        if D_[i,j]<.06*n+6: return sorted((float(m[i]),float(m[j]))),'towers'
    if len(m)==1 and wd<40: s=1 if q['hi']-m[0]>m[0]-q['lo'] else -1; return sorted((float(m[0]),float(m[0]+s*n))),'one tower'
    o=(q['lo']+q['hi'])/2; return [o-n/2,o+n/2],'middle of the model'
def build():
    LI,LV,ids=lines(); lx=[np.asarray(LI[k])[ids] for k in('x0','y0','x1','y1')]; out=[]; B=json.load(open(D+'bridges.json')); PP=np.load(D+'hks_piers.npy') if os.path.exists(D+'hks_piers.npy') else None; rep=[]
    for q in main():
        c,d=q['c'],q['d']; nn=np.array([-d[1],d[0]]); (a,b),how=spans(q); by=[[float((np.array([p['x'],p['y']])-c)@d) for p in b_['pylons']] for b_ in B if len(b_['pylons'])>1 and np.hypot(*(np.mean([[p['x'],p['y']] for p in b_['pylons']],0)-c))<400 and '辅' not in b_['name']]
        if how!='towers' and by: a,b,how=min(by[0]),max(by[0]),'bridges.json'
        n=MAIN[q['slug']]; site=q['slug']=='dg_shiziyang'
        if site: P=shapely.LineString([c+d*q['lo'],c+d*q['hi']]).buffer(25,cap_style=2); lo,hi=2.,120.
        else:
            P=shapely.union_all(q['P']).buffer(30,join_style=2).buffer(-30,join_style=2).simplify(.6)
            if P.geom_type!='Polygon': P=max(P.geoms,key=lambda g: g.area)
            P=shapely.Polygon(P.exterior); lo,hi=q['lev'][0]-7,q['lev'][1]+7
        shapely.prepare(P); x0,y0,x1,y1=P.bounds; k=np.nonzero((lx[0]<x1)&(lx[2]>x0)&(lx[1]<y1)&(lx[3]>y0))[0]; ways=[]; zs=[]; side=0; np_=0; mp=0
        for i in ids[k]:
            v=np.asarray(LV[LI['v0'][i]:LI['v0'][i]+LI['nv'][i]]).astype('f8'); v=v[np.isfinite(v[:,2])]
            if len(v)<2: continue
            l=shapely.LineString(v[:,:2]); s=np.arange(4,l.length,8.)
            if not len(s): s=np.array([l.length/2])
            w=shapely.get_coordinates(shapely.line_interpolate_point(l,s)); z=np.interp(s,np.r_[0,np.cumsum(np.hypot(*np.diff(v[:,:2],axis=0).T))],v[:,2]); e=(v[-1]-v[0])[:2]; e/=max(np.hypot(*e),1e-6); r=shapely.contains_xy(P,w[:,0],w[:,1]); par=abs(e@d)>.9
            ud=(w-c)@d; off=np.abs((w-c)@nn); sd=int((par&~r&(off<45)&(ud>a)&(ud<b)&(z>lo)).sum())*8; side+=sd
            if sd>30: print('   beside',q['slug'],'cls',int(LI['cls'][i]),'width',float(LI['width'][i]),'offset',round(float(off[par&~r].min() if np.ndim(par) else off[~r].min())),'z',z[~r].round(1)[:3],sd)
            if par and r.sum()*8>min(40,.5*l.length) and z[r].max()>q['lev'][0]-9 : ways.append(int(LI['osm_id'][i]) if 'osm_id' in LI.dtype.names else int(i)); zs+=[z[r].min(),z[r].max()]
        if zs and not site: lo,hi=min(lo,min(zs)-3),max(hi,max(zs)+4)
        lo=max(lo,2.5)
        v=q['t'].reshape(-1,3); bl=v[(v[:,2]<3)]; pier=0
        if len(bl): g=shapely.union_all([shapely.Point(p).buffer(4) for p in np.unique(np.round(bl[:,:2]/3)*3,axis=0)]); pier=len(g.geoms) if hasattr(g,'geoms') else 1
        S=[[round(float(z),1) for z in c+d*a],[round(float(z),1) for z in c+d*b],round(b-a,1)]
        out.append(dict(slug=q['slug'],name=q['name'],poly=[[round(float(x),1),round(float(y),1)] for x,y in P.exterior.coords[:-1]],z=[round(float(lo),1),round(float(hi),1)],no_pier=True,no_girder=q['slug'] not in OWN,no_deck=q['slug'] not in OWN,status='construction' if site else 'open',spans=[S],main_span_m=n,span_from=how,model_piers=pier,ways_n=len(set(ways)),deck_model_z=q['lev'],deck_road_z=[round(float(min(zs)),1),round(float(max(zs)),1)] if zs else None)); q['side']=side; rep.append(q)
    for b in B:                                                       # bridges without a model: only the piers inside the mapped main span go
        for s in b['spans']:
            l=shapely.LineString(s['axis_xy']); m=l.interpolate(.5,normalized=True)
            if any(shapely.Polygon(o['poly']).buffer(60).contains(m) for o in out): continue
            out.append(dict(slug=None,name=b['name'],poly=[[round(float(x),1),round(float(y),1)] for x,y in l.buffer(26,cap_style=2).exterior.coords[:-1]],z=[4.,float(s['deck_z'])+12],no_pier=True,no_girder=False,no_deck=False,spans=[[*[[round(float(k),1) for k in p] for p in(s['axis_xy'][0],s['axis_xy'][-1])],round(l.length,1)]],main_span_m=b.get('main_span'),span_from='bridges.json',model_piers=0))
    json.dump(out,open(D+'bridge_nopier.json.new','w'),ensure_ascii=False); os.replace(D+'bridge_nopier.json.new',D+'bridge_nopier.json'); return out,rep
def generic():
    """positions of all generic piers: 32 m rule along bridge ways (as in the renderers) and the fitted Hong Kong piers"""
    LI,LV,ids=lines(); G=[]
    w=np.asarray(LI['width']); cl=np.asarray(LI['cls'])
    for i in ids:
        if w[i]<4 and cl[i]>6: continue
        v=np.asarray(LV[LI['v0'][i]:LI['v0'][i]+LI['nv'][i]]).astype('f8'); v=v[np.isfinite(v[:,2])]
        if len(v)<2: continue
        s=np.r_[0,np.cumsum(np.hypot(*np.diff(v[:,:2],axis=0).T))]
        if s[-1]>25: g=np.arange(14,s[-1]-6,32); G.append(np.c_[np.interp(g,s,v[:,0]),np.interp(g,s,v[:,1]),np.interp(g,s,v[:,2])])
    G=np.concatenate(G); P=np.load(D+'hks_piers.npy'); return G,np.c_[P['x'],P['y'],P['z_top']].astype('f8')
if __name__=='__main__':
    out,rep=build(); import importlib,bridge_spans as bs; G,H=generic(); R={r['slug']:r for r in rep}; print('generic piers',len(G),'rule',len(H),'fitted HK'); print('| bridge | main span m | model/outline m | deck z model | z range | generic piers in main span before | after | in whole outline before | after | model piers | parallel deck beside outline m |')
    for o in out:
        (a,b,n)=o['spans'][0]; a,b=np.array(a),np.array(b); d=(b-a)/np.hypot(*(b-a)); r=[]
        for S in(G,H):
            u=(S[:,:2]-a)@d; v=np.abs((S[:,:2]-a)@np.array([-d[1],d[0]])); k=(u>0)&(u<n)&(v<45)&(S[:,2]>o['z'][0]); P=shapely.Polygon(o['poly']); w=shapely.contains_xy(P,S[:,0],S[:,1])&(S[:,2]>o['z'][0])&(S[:,2]<o['z'][1]); gone=bs.inspan(S[:,0],S[:,1],S[:,2]); r.append((k.sum(),(k&~gone).sum(),w.sum(),(w&~gone).sum()))
        r=np.array(r).sum(0); q=R.get(o['slug'],{}); print(f"| {o['slug'] or o['name']} | {n} ({o['main_span_m']}) {o['span_from']} | {q.get('len','-')} | {q.get('lev','-')} | {o['z']} | {r[0]} | {r[1]} | {r[2]} | {r[3]} | {o['model_piers']} | {q.get('side','-')} | road deck z {o.get('deck_road_z')}")
