"""bridgecheck.py [slug-regex]: model deck against the road and rail layers for every bridge model -> table (markdown), data/raw/landmarks_gz/bridgecheck.json.
z: road or rail height minus model deck surface at points every 8 m (ideal 0-0.35: the girder lies just under the ribbon). axis: middle of the road ribbons minus middle of the model deck, stations every 20 m."""
import sys,re,json,numpy as np,shapely
A='/home/user/prd-atlas'; sys.path[:0]=[A+'/src/views',A+'/src/common']; import nopier as N, pyarrow.parquet as pq
ROAD=(1,2,3,4); FOOT=(10,11,13); LOWER=dict(hk_tsing_ma_bridge=(5,6,7),hk_kap_shui_mun_bridge=(5,6,7),mo_sai_van_bridge=())   # through carriageways; service lanes inside double-deck girders
LOW_IDS=(404512917,404563703)
def main(rx):
    LI,LV,ids=N.lines(); K={k:np.asarray(LI[k])[ids] for k in('x0','y0','x1','y1','cls')}; RP=np.load(A+'/data/derived/rail_phys.npy',mmap_mode='r'); RX=np.asarray(RP[:,:3]); O=[]
    N.MAIN={k:v for k,v in N.MAIN.items() if re.search(rx,k)}
    BB={x['name']:x for x in json.load(open(A+'/data/derived/bridges.json'))}; BY={}
    for sl,n in dict(hk_tsing_ma_bridge='青馬大橋',hk_kap_shui_mun_bridge='汲水門大橋',hk_ting_kau_bridge='汀九橋',hk_stonecutters_bridge='昂船洲大橋',mo_sai_van_bridge='西灣大橋',mo_nobre_de_carvalho_bridge=None).items():
        if n: P0=np.array([[p['x'],p['y']] for p in BB[n]['pylons']]); c0=(P0[0]+P0[-1])/2; L0=np.hypot(*(P0[-1]-P0[0])); BY[sl]=(-L0/2,L0/2,c0,(P0[-1]-P0[0])/L0)
    OID=pq.read_table(A+'/data/derived/ln_names.parquet',columns=['osm_way_id'])['osm_way_id'].to_numpy()
    for q in N.main():
        c,d=q['c'],q['d']; nn=np.array([-d[1],d[0]]); t=q['t']; F,w,L,zc=N.deck(t); tr=shapely.STRtree(L); (a,b),how=N.spans(q); pb=BY.get(q['slug'])
        if pb: a,b,c,d=pb; nn=np.array([-d[1],d[0]]); ut=(t.reshape(-1,3)[:,:2]-c)@d; q['lo'],q['hi']=ut.min(),ut.max()
        U=shapely.union_all(q['P']); shapely.prepare(U); x0,y0,x1,y1=U.bounds
        def surf(p):                                               # model height under/over points p [n,3], nearest upward face
            i,j=tr.query(shapely.points(p[:,:2]),predicate='intersects'); T=F[j]; n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); z=T[:,0,2]-((p[i,0]-T[:,0,0])*n[:,0]+(p[i,1]-T[:,0,1])*n[:,1])/n[:,2]; e=np.abs(z-p[i,2]); o=np.full(len(p),np.nan); s=np.argsort(-e); o[i[s]]=z[s]; return o
        foot=q['slug']=='gz_haixin_bridge'; S=[]; k=np.nonzero((K['x0']<x1)&(K['x1']>x0)&(K['y0']<y1)&(K['y1']>y0)&np.isin(K['cls'],FOOT if foot else ROAD))[0]
        for i in ids[k]:
            if OID[i] in LOW_IDS: continue
            v=np.asarray(LV[LI['v0'][i]:LI['v0'][i]+LI['nv'][i]]).astype('f8'); v=v[np.isfinite(v[:,2])]
            if len(v)<2: continue
            s=np.r_[0,np.cumsum(np.hypot(*np.diff(v[:,:2],axis=0).T))]; g=np.arange(0,s[-1],8.); p=np.c_[np.interp(g,s,v[:,0]),np.interp(g,s,v[:,1]),np.interp(g,s,v[:,2])]; j=np.clip(np.searchsorted(s,g,'right')-1,0,len(v)-2); e=(v[j+1]-v[j])[:,:2]; e/=np.maximum(np.hypot(*e.T),1e-6)[:,None]; m=np.abs(e@d)>(.7 if foot else .93); S.append(np.c_[p[m],np.full(m.sum(),float(LI['width'][i])/2)])
        S=np.concatenate(S) if S else np.zeros((0,4)); S=S[shapely.contains_xy(U,S[:,0],S[:,1])] if len(S) else S; r=dict(slug=q['slug'],name=q['name'])
        def stat(P,tag):
            z=surf(P); e=P[:,2]-z; u=(P[:,:2]-c)@d; ok=np.isfinite(e)&(np.abs(e)<45)
            ms=ok&(u>a)&(u<b)
            for nme,m in(('main',ms),('all',ok)):
                if m.any(): r[f'{tag}_{nme}']=[round(float(v),2) for v in(np.median(e[m]),np.percentile(e[m],2),np.percentile(e[m],98))]
            if ms.any(): r[f'{tag}_z']=round(float(np.median(P[ms,2])),1); r['model_z']=round(float(np.median(z[ms])),1)
            return u,z,e,ok
        if len(S):
            u,z,e,ok=stat(S,'road'); D=[]
            for g in np.arange(a+10,b,20.):
                m=ok&(np.abs(u-g)<4.1)&(np.abs(e)<3)
                if not m.any(): continue
                v=(S[m,:2]-c)@nn; x=U.intersection(shapely.LineString([c+d*g-nn*60,c+d*g+nn*60])); 
                if x.is_empty: continue
                y=(shapely.get_coordinates(x)-c)@nn; D.append(((v-S[m,3]).min()+(v+S[m,3]).max())/2-(y.min()+y.max())/2)
            if D and not foot: r['axis']=[round(float(np.median(D)),2),round(float(np.percentile(np.abs(D),90)),2)]
        m=(RX[:,0]>x0)&(RX[:,0]<x1)&(RX[:,1]>y0)&(RX[:,1]<y1); R=RX[m].astype('f8'); R=R[shapely.contains_xy(U,R[:,0],R[:,1])] if len(R) else R; R=R[R[:,2]>3] if len(R) else R
        if len(R)>10: stat(np.c_[R,np.zeros(len(R))],'rail')
        O.append(r)
    return O
if __name__=='__main__':
    O=main(sys.argv[1] if len(sys.argv)>1 else '.'); f=lambda v:'-' if v is None else f'{v[0]:+.2f} ({v[1]:+.2f} … {v[2]:+.2f})'
    print('| bridge | deck z model | road z | road - deck, main span | whole model | rail - deck | axis offset median / 90 % |\n|---|---|---|---|---|---|---|')
    for r in O: print(f"| {r['name']} `{r['slug']}` | {r.get('model_z','-')} | {r.get('road_z','-')} | {f(r.get('road_main'))} | {f(r.get('road_all'))} | {f(r.get('rail_main') or r.get('rail_all'))} | {'-' if 'axis' not in r else '%+.1f / %.1f'%tuple(r['axis'])} |")
    if len(sys.argv)<2: json.dump(O,open(A+'/data/raw/landmarks_gz/bridgecheck.json','w'),ensure_ascii=False,indent=0)
