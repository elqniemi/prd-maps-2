"""Railways above ground for perspective scenes: viaducts, ballast and slab track, rails, sleepers, masts and wires, platforms, trains.
rail_scene(ctx) is called by src/lumen/build_scene.py (keys of ctx: see docs/views.md). Only tracks in operation (status O).
Real: track position, level, structure, deck width, platform outline. By rule (q 2): girder shape, pier spacing, masts, train position and livery."""
import json,numpy as np
A='/home/user/prd-atlas'; D=A+'/data/derived/'
def lin(h): c=np.array([h>>16&255,h>>8&255,h&255])/255.; return tuple(np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4))
def quads(a,b,c,d): return np.concatenate([np.stack([a,b,c],1),np.stack([a,c,d],1)])
def box(x0,y0,z0,x1,y1,z1,i=0.,o=0.):
    """box, top narrower by i (x) and o (y), as quads [6,4,3]"""
    b=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0)]; t=[(x0+i,y0+o,z1),(x1-i,y0+o,z1),(x1-i,y1-o,z1),(x0+i,y1-o,z1)]
    return [[t[0],t[1],t[2],t[3]],[b[0],b[1],t[1],t[0]],[b[1],b[2],t[2],t[1]],[b[2],b[3],t[3],t[2]],[b[3],b[0],t[0],t[3]],[b[3],b[2],b[1],b[0]]]
# length, width, height of a car, doors per side: the same figures as src/renderer/src/dress.rs, so that map and views agree
KIND={'subway_hk':(22.8,3.1,3.7,5),'subway':(20.,2.9,3.8,4),'rail':(24.5,3.3,3.8,2),'hs':(25.,3.35,3.8,2),'light_rail':(20.2,2.65,3.4,3),'tram':(33.,2.65,3.5,5),'tram_hk':(8.6,2.,4.7,1),'monorail':(15.,2.9,3.6,2),'funicular':(18.,2.6,3.4,2),'apm':(11.8,2.8,3.5,2)}
def ncars(l,sys,hs):
    n=8 if l in('TKL','KTL','TWL','ISL','TCL','AEL','TML','GZ13','GZ18','GZ22','SZ11','SZ13','SZ14','SZ20') else 9 if l=='EAL' else 4 if l in('DRL','GZ4','GZ6','GF') else 3 if l=='SIL' else 2 if l=='LR' else 1 if l in('HKT','PEAK') else {'subway':6,'rail':8,'light_rail':2,'tram':1,'funicular':1,'monorail':4}.get(sys,2); return max(n,8) if hs else n
GAP={'subway':2300.,'rail':5200.,'light_rail':700.,'tram':900.,'monorail':1100.,'funicular':1e9}
def car(kind,end,M,rich):
    """one car, x along the track, z above top of rail -> quads, materials"""
    L,W,H,nd=KIND[kind]; h=W/2; l=L/2-.25; Q=[];P=[]
    def add(q,m): Q.extend(q); P.extend([m]*len(q))
    nose=(3.6 if kind=='hs' else .55) if end else 0.; x1=l-nose
    add(box(-l,-h,.95,x1,h,H-.45,0,.05),M['body']); rp=np.array([(-h+.05+.62*(1-np.cos(t)),H-.45+.36*np.sin(t)) for t in np.linspace(0,np.pi/2,6)]+[(y*(h-.67),H-.09+.09*(1-y*y)) for y in(-.6,-.2)]); rp=np.r_[rp,rp[::-1]*[-1,1]]; add([[(-l,*b),(x1,*b),(x1,*a),(-l,*a)][::-1] for a,b in zip(rp[:-1],rp[1:])],M['roof']); add([[(x_,*a),(x_,*b),(x_,0.,H-.45),(x_,0.,H-.45)] for x_ in(-l,x1) for a,b in zip(rp[:-1],rp[1:])],M['roof']); add(box(-l+1,-h+.25,.35,x1-.6,h-.25,.95),M['dark'])
    if nose and kind not in('hs','tram_hk'):                   # rounded front: corners and upper edge bent, dark front with windscreen and destination display
        zb=.95; zt=H-.45; N_=nose+(.25 if rich else 0); nx_=16 if rich else 8; ys=np.linspace(-1,1,nx_+1); ys=np.sign(ys)*np.abs(ys)**.8; zs=[zb,zb+.14,1.25,1.52,1.80,1.90,2.45,2.80,2.92,zt]; zs=[z for z in zs if z<zt-.02 or z==zt]
        fx=lambda y,z: x1+N_*(1-np.abs(y)**3.4)**.62*(1-.62*max(0.,(z-1.3)/(zt-1.3))**1.7)
        P_=[[(fx(y,z),y*(h-.05*max(0,(z-zb)/(zt-zb))),z) for y in ys] for z in zs]
        for t in np.linspace(0,np.pi/2,6)[1:]: w_=h-.05-.62*(1-np.cos(t)); P_.append([(x1+(fx(y,zt)-x1)*np.cos(t)**.8,y*w_,H-.45+.36*np.sin(t)+(.09*(1-y*y) if t>1.5 else .09*(1-y*y)*np.sin(t))) for y in ys])
        for a in range(len(P_)-1):
            z=(P_[a][0][2]+P_[a+1][0][2])/2
            for b in range(nx_):
                y=abs(ys[b]+ys[b+1])/2; m_='line' if a==0 else 'roof' if a>=len(zs)-1 else 'body' if z<1.80 or y>.90 else 'dest' if z>2.80 and y<.45 else 'scr' if 1.90<z<2.80 and y<.80 else 'mask'
                add([(P_[a][b],P_[a][b+1],P_[a+1][b+1],P_[a+1][b])],M[m_])
        for s in(-1,1):
            y0,y1=s*.58,s*.80; q=[(fx(y,z)+.02,y*h,z) for y,z in((y0,1.27),(y1,1.27),(y1,1.47),(y0,1.47))]; add([q if s>0 else q[::-1]],M['tail'] if end==2 else M['head'])
        add([[(l*0+fx(0,zb)-.3,-.35,.42),(fx(0,zb)+.12,-.12,.55),(fx(0,zb)+.12,.12,.55),(fx(0,zb)-.3,.35,.42)]],M['dark'])
    elif nose:                                                 # sloping front with windscreen
        zt,zb=H-.2,1.0; k=.55 if kind!='hs' else .35; add([[(x1,-h+.05,H-.45),(x1,h-.05,H-.45),(x1,h-.6,H),(x1,-h+.6,H)],[(x1,-h,zb),(l,-h*k,zb),(l,-h*k,zb+.9),(x1,-h+.05,H-.45)],[(l,h*k,zb),(x1,h,zb),(x1,h-.05,H-.45),(l,h*k,zb+.9)],[(l,-h*k,zb),(l,h*k,zb),(l,h*k,zb+.9),(l,-h*k,zb+.9)]],M['body']); a=np.array([(l,-h*k,zb+.9),(l,h*k,zb+.9),(x1,h-.05,H-.45),(x1,-h+.05,H-.45)]); add([a],M['mask']); f=lambda y0,y1,u0,u1,o=.012: [[(l+(x1-l)*u+o,y*(h*k+(h-.05-h*k)*u)/h,zb+.9+(H-.45-zb-.9)*u+o*.4) for y,u in((y0,u0),(y1,u0),(y1,u1),(y0,u1))]]; add(f(-.45*h,.45*h,.80,.95),M['dest']); add(f(-.80*h,.80*h,.12,.74),M['scr'])   # dark front with windscreen and destination display
        add([[(l+.012,-h*k,zb+.0),(l+.012,h*k,zb+.0),(l+.012,h*k,zb+.13),(l+.012,-h*k,zb+.13)],[(x1+.012,-h-.006,zb),(l+.012,-h*k-.006,zb),(l+.012,-h*k-.006,zb+.13),(x1+.012,-h-.006,zb+.13)],[(l+.012,h*k+.006,zb),(x1+.012,h+.006,zb),(x1+.012,h+.006,zb+.13),(l+.012,h*k+.006,zb+.13)]],M['line']); add([[(x1,-h+.05,H-.45),(x1,h-.05,H-.45),(x1,h-.6,H),(x1,-h+.6,H)]],M['roof'])
        for s in(-1,1): add([[(l+.02,s*h*k*.75-.14,1.25),(l+.02,s*h*k*.75+.14,1.25),(l+.02,s*h*k*.75+.14,1.5),(l+.02,s*h*k*.75-.14,1.5)]],M['tail'] if end==2 else M['head'])
    for x in(-l+2.4,l-2.4-nose*.4): add(box(x-1.35,-1.0,.05,x+1.35,1.0,.78),M['dark'])
    for x in((-l*.45,l*.40) if kind!='hs' else (0.,)): add(box(x-1.7,-.85,H,x+1.7,.85,H+.28,.15,.12),M['roof2'])
    for s in(-1,1):
        y=s*(h+.012); side=lambda a,b,z0,z1,o=0.: [[(a,y+s*o,z0),(b,y+s*o,z0),(b,y+s*(o-.03),z1),(a,y+s*(o-.03),z1)]]
        add(side(-l,x1,.97,1.15),M['line']); add(side(-l,x1,3.0,3.25),M['line'])
        if kind=='tram_hk': add([q for z in(1.45,3.25) for a in np.arange(-l+.5,x1-1.2,1.15) for q in side(a,a+.95,z,z+.85)],M['win']); continue
        if kind in('hs','rail'):
            dx=[-l+1.4,x1-1.6]; add([q for a in np.arange(-l+3.1,x1-3.4,1.9) for q in side(a,a+1.35,1.95,2.8)] if rich else side(-l+3,x1-3,1.95,2.8),M['win'])
            for a in dx: add(side(a-.5,a+.5,1.05,2.98,.006),M['door']); add(side(a-.25,a+.25,2.0,2.75,.012),M['win'])
        else:
            dx=[-l+(x1+l)*(i+.5)/nd for i in range(nd)]; g=(x1+l)/nd
            for a in dx: 
                add(side(a-.72,a+.72,1.0,2.98,.006),M['door']); add([*side(a-.60,a-.08,1.75,2.85,.012),*side(a+.08,a+.60,1.75,2.85,.012)] if rich else side(a-.6,a+.6,1.75,2.85,.012),M['win'])
            for a in [x+g/2 for x in dx[:-1]]: add(side(a-g/2+.95,a+g/2-.95,1.8,2.75),M['win'])
    return np.array(Q,float),np.array(P)
def tram(M):
    """double-deck tram for close views: rounded ends, windows all round on both decks, front and rear differ; x forward -> quads, materials"""
    from vehicles import ring; Q=[];P=[]; L,w,H=8.95,.99,4.62; h=L/2
    def add(q,m): Q.extend([[tuple(p) for p in r] for r in q]); P.extend([m]*len(q))
    def bx(x0,x1,y0,y1,z0,z1,m): c=lambda *a: [(x0 if i in'a' else x1,y0 if j in'a' else y1,z0 if k in'a' else z1) for i,j,k in a]; add([c('bab','bbb','bba','baa')[::-1],c('aab','aaa','aba','abb')[::-1],c('aaa','aab','bab','baa')[::-1],c('aba','bba','bbb','abb')[::-1],c('aab','abb','bbb','bab')[::-1],c('aaa','baa','bba','aba')[::-1]],m)
    nx=7; R=lambda i,e=0.: ring(-h+i+e,h-i-e,w-i,.22,3,nx,3); r0=R(0); n=len(r0); mid=(r0+np.roll(r0,-1,0))/2; body,win=M['body'],M['win']; corner=(np.abs(mid[:,0])<h-.02)&(np.abs(mid[:,1])<w-.005)
    def stack(rows):                                                           # rows: (z, inset, end inset, material of the band below)
        for (za,ia,ea,_),(zb,ib,eb,m) in zip(rows,rows[1:]):
            a,b=R(ia,ea),R(ib,eb); m=np.broadcast_to(m,n)
            for i in range(n): j=(i+1)%n; add([[(*a[i],za),(*a[j],za),(*b[j],zb),(*b[i],zb)]],int(m[i]))
    pane=np.where(corner,body,win); plow=np.where(corner,body,M['winl']); stack([(.38,.03,0,0),(.62,.0,0,M['dark']),(1.28,0,0,body),(1.31,.015,.0,M['dark']),(1.62,.015,.0,plow),(2.18,.015,.0,pane),(2.22,0,0,M['dark']),(2.30,-.012,0,M['line']),(2.38,-.012,0,M['line']),(2.86,0,0,body),(2.89,.015,.04,M['dark']),(3.20,.018,.055,plow),(3.78,.025,.09,pane),(3.82,.01,.09,M['dark']),(3.92,-.02,.05,M['line']),(4.02,-.02,.05,M['roof']),(4.24,.18,.28,M['roof'])]); r=R(.18,.28); add([[(*r[i],4.24),(*r[(i+1)%n],4.24),(*(r[(i+1)%n]*.5),4.34),(*(r[i]*.5),4.34)] for i in range(n)],M['roof']); add([[(*(r[i]*.5),4.34),(*(r[(i+1)%n]*.5),4.34),(0,0,4.36),(0,0,4.36)] for i in range(n)],M['roof'])
    xs=np.linspace(-h+.22,h-.22,nx+1)
    for x in xs:                                                               # posts
        for s in(-1,1):
            for z0,z1 in((1.28,2.2),(2.86,3.8)): bx(x-.04,x+.04,*sorted((s*(w-.03),s*(w+.004))),z0,z1,body)
    for s in(-1,1):
        for y in(-.257,.257): bx(*sorted((s*(h-.02),s*(h+.006))),y-.025,y+.025,1.3,2.2,body); bx(*sorted((s*(h-.12),s*(h-.04))),y-.025,y+.025,2.88,3.8,body)
        for x0,x1 in zip(xs,xs[1:]): bx(x0+.04,x1-.04,*sorted((s*(w-.02),s*(w+.0))),1.80,1.83,M['dark']); bx(x0+.04,x1-.04,*sorted((s*(w-.03),s*(w-.008))),3.40,3.43,M['dark'])
    bx(h-.02,h+.05,-.34,.34,2.40,2.74,M['dark']); bx(h+.05,h+.054,-.29,.29,2.45,2.69,M['plate'])          # destination box over the windscreen
    bx(-h-.05,-h+.02,-.24,.24,2.42,2.70,M['dark']); bx(-h-.054,-h-.05,-.20,.20,2.46,2.66,M['plate'])
    for y in(-.62,.62): bx(h-.01,h+.05,y-.10,y+.10,.78,.98,M['dark']); bx(h+.05,h+.056,y-.075,y+.075,.80,.96,M['head']); bx(-h-.03,-h+.01,y-.07,y+.07,.80,1.0,M['tail'])
    bx(h-.02,h+.12,-.85,.85,.40,.56,M['dark']); bx(-h-.12,-h+.02,-.85,.85,.40,.56,M['dark'])               # bumpers
    bx(h-1.25,h-.45,w-.01,w+.014,.52,2.16,M['door']); bx(h-1.17,h-.89,w+.01,w+.02,.9,2.05,win); bx(h-.81,h-.53,w+.01,w+.02,.9,2.05,win)   # exit at the front, entrance at the back, kerb side = left
    bx(-h+.30,-h+1.30,w-.01,w+.012,.50,2.18,M['dark']); bx(-h+.78,-h+.82,w+.0,w+.03,.55,2.15,M['line'])
    for x in(-1.35,1.35): bx(x-.42,x+.42,-.80,.80,.03,.80,M['dark'])
    bx(-2.6,2.6,-.72,.72,.30,.42,M['dark']); bx(-.75,.75,-.45,.45,4.33,4.42,M['roof2'])                       # frame, trolley base
    for y in(-.42,.42): bx(-.55,.55,y-.03,y+.03,4.42,4.75,M['dark'])
    for x in(-.05,.05): bx(x-.02,x+.02,-.62,.62,5.28,5.33,M['dark']); bx(x-.02+(-.30 if x<0 else .30),x+.02+(-.30 if x<0 else .30),-.42,.42,4.75,4.80,M['dark'])
    for s in(-1,1):                                                            # pantograph arms
        for y in(-.38,.38): add([[(s*.32,y-.018,4.78),(s*.32,y+.018,4.78),(s*.05,y*1.4+.018,5.29),(s*.05,y*1.4-.018,5.29)],[(s*.32-.018,y,4.78),(s*.32+.018,y,4.78),(s*.05+.018,y*1.4,5.29),(s*.05-.018,y*1.4,5.29)]],M['dark'])
    return np.array(Q,float),np.array(P)
def outline(st,s): return np.stack([np.interp(s,st[:,3],st[:,k]) for k in(0,1,2)],1)
def rail_scene(X):
    from sys import path; path.insert(0,A+'/src/views'); import extras; n=extras.extras(X) if X['view'].get('extras') else 0; b=extras.containers(X); k=extras.banks(X); f=extras.fields(X) if X['view'].get('fields') else 0; extras.bamboo(X)
    return ('%d foreground objects, '%n if n else '')+('%d containers, '%b if b else '')+('%d ponds, '%k if k else '')+('%d fields, '%f if f else '')+rails(X)
def covers(C,O,infr):
    """official platform roofs near the view (station_cover.py)"""
    import glob,shapely; o=[]
    for f in sorted(glob.glob(A+'/data/derived/views_models/cover_*.npz')):
        z=np.load(f); r=z['ring']-O; c=r.mean(0)
        if np.hypot(*(c-C[:2]))>5000 or not infr(c[:1],c[1:2],150.,0.)[0]: continue
        t=z['t'].astype('f8').copy(); t[...,:2]-=O; o.append(dict(t=t,P=shapely.Polygon(r).buffer(0),under=float(z['under']),bld=int(z['bld']),roof=z['roof'] if 'roof' in z else None))
    return o
def islands(O):
    """surveyed platform outlines of Hong Kong stations: english name -> polygons"""
    import shapely,shapely.affinity; from sys import path; path.insert(0,A+'/src/common'); from proj import ll2xy; r={}
    for s in json.load(open(D+'hk_station_levels.json'))['stations']:
        for l in s['levels']:
            for p in l.get('platform_polygons') or []:
                g=shapely.Polygon([ll2xy(*c) for c in p[0]],[[ll2xy(*c) for c in h] for h in p[1:]]).buffer(0); g=shapely.affinity.translate(g,-O[0],-O[1]) if g.geom_type=='Polygon' else None
                if g is not None and g.area>200: r.setdefault(s['en'],[]).append(g)
    return r
def rails(X):
    C,O,R,infr,zat,pm,add,obox=X['C'],X['O'],X['R'],X['infr'],X['zat'],X['pm'],X['add'],X['obox']; V=X['view']; rn=np.random.default_rng(11)
    J=json.load(open(D+'rail.json')); RV,RA=np.load(D+'rail_phys.npy',mmap_mode='r'),np.load(D+'rail_phys_attr.npy',mmap_mode='r'); col={l['id']:l['colour'] for l in J['lines']}; hk=X['region'] in(1,2)
    m=dict(slab=pm(lin(0xaaa69c)),conc=pm(lin(0xb3b0a8)),side=pm(lin(0xb9b6ae)),pier=pm(lin(0xa8a59c)),bal=pm(lin(0x8b8073)),bal2=pm(lin(0x7a7066)),rail=pm(lin(0x8f8378),m=2),sleep=pm(lin(0x9f9b92)),mast=pm(lin(0x8f9698),m=2),wire=pm(lin(0x3b3b3a)),ins=pm(lin(0x6a4c3c)),plat=pm(lin(0xb7b3aa)),edge=pm(lin(0xe2c23e)),roof=pm(lin(0xc3c7c7)),plight=pm((.9,.9,.88),(1.5,1.4,1.2)))
    TR=V.get('rail_detail',700.); T=[];K=[]; npier=nmast=ntrain=0
    # ---- chains: resample every <= 12 m, clip to the view
    S=[]
    for i,p in enumerate(J['phys']):
        if p['status']!='O' or p['nv']<2 or p['rail']=='funicular' and 0: continue
        v=np.asarray(RV[p['v0']:p['v0']+p['nv']]).astype('f8'); v[:,:2]-=O; at=np.asarray(RA[p['v0']:p['v0']+p['nv'],0])
        if not infr(v[:,0],v[:,1],150.,0.).any(): continue
        l=np.hypot(*np.diff(v[:,:2],axis=0).T); s=np.r_[0,np.cumsum(l)]; 
        if s[-1]<1: continue
        n=np.unique(np.round(np.r_[s,np.arange(0,s[-1],12.)],2)); n=n[np.r_[True,np.diff(n)>.5]]; w=np.stack([np.interp(n,s,v[:,k]) for k in range(6)],1); a=at[np.clip(np.searchsorted(s,n,side='right')-1,0,len(at)-2)]
        t=np.gradient(w[:,:2],axis=0) if len(w)>2 else np.repeat(w[1:,:2]-w[:1,:2],2,0); t/=np.maximum(np.hypot(*t.T),1e-6)[:,None]; S.append(dict(p=p,i=i,s=n,w=w,a=a,t=t,n=np.stack([-t[:,1],t[:,0]],1)))
    if not S: return 'none in view'
    if all((q['a']==1).all() for q in S): return 'only tunnels'
    # long-span bridges are own models: no girder and no piers from here inside them
    from sys import path; path.insert(0,A+'/src/common'); from proj import ll2xy; BB=[]; bj=json.load(open(D+'bridges.json')); bj=bj if isinstance(bj,list) else bj.get('bridges',list(bj.values()))
    for b in bj:
        if b.get('rail') and len(b.get('pylons',[]))>1: q=np.array([ll2xy(k['lon'],k['lat']) for k in b['pylons']],float)-O; o,e=q[0],q[-1]; d=e-o; l=np.hypot(*d); BB.append((o,d/l,l))
    def inbridge(x,y): 
        r=np.zeros(len(x),bool)
        for o,d,l in BB: u=(x-o[0])*d[0]+(y-o[1])*d[1]; v=np.abs(-(x-o[0])*d[1]+(y-o[1])*d[0]); r|=(u>-.45*l)&(u<1.45*l)&(v<30)
        return r
    TB=[]                                                         # official city tiles that contain the viaduct: only track, masts and trains from here
    for e in json.load(open(A+'/data/models/index_hk.json')):
        if e.get('rail_viaduct'): x,y=map(float,ll2xy(e['lon'],e['lat'])); f=e['bbox']; TB.append((x-O[0]+f[0],y-O[1]+f[1],x-O[0]+f[3],y-O[1]+f[4],e,x-O[0],y-O[1]))
    def decks():
        """height of the viaduct deck of the official tiles under the tracks: q['dk'] per point (nan = none). The own girder is left out there, elsewhere it stays"""
        import shapely
        for q in S: q['dk']=np.full(len(q['w']),np.nan)
        for x0,y0,x1,y1,e,ox,oy in TB:
            I=[(i,np.nonzero((q['w'][:,0]>x0)&(q['w'][:,0]<x1)&(q['w'][:,1]>y0)&(q['w'][:,1]<y1)&np.isin(q['a'],(2,4))&(np.hypot(q['w'][:,0]-C[0],q['w'][:,1]-C[1])<min(R,5000)))[0]) for i,q in enumerate(S)]; I=[(i,k) for i,k in I if len(k)]
            if not I: continue
            try: z=np.load(A+'/data/models/'+e['slug']+'.npz')
            except Exception: continue
            v=z['v'].astype('f8'); ro=np.radians(e.get('rot',0) or 0); zb=0. if str(e.get('zref','')).startswith(('abs','msl')) else e.get('z0'); zb=float(max(zat(np.float64(ox),np.float64(oy))[0],0)) if zb is None else zb; t=np.c_[v[:,0]*np.cos(ro)-v[:,1]*np.sin(ro)+ox,v[:,0]*np.sin(ro)+v[:,1]*np.cos(ro)+oy,v[:,2]+zb][z['f']]; nn=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); t=t[np.abs(nn[:,2])>.9*np.linalg.norm(nn,axis=1)+1e-9]
            if not len(t): continue
            pt=np.concatenate([S[i]['w'][k,:3] for i,k in I]); tr=shapely.STRtree(shapely.box(t[...,0].min(1),t[...,1].min(1),t[...,0].max(1),t[...,1].max(1))); pi,ti=tr.query(shapely.points(pt[:,0],pt[:,1])); a_,b_,c_=t[ti,0],t[ti,1],t[ti,2]; px,py=pt[pi,0],pt[pi,1]; dd=(b_[:,0]-a_[:,0])*(c_[:,1]-a_[:,1])-(c_[:,0]-a_[:,0])*(b_[:,1]-a_[:,1]); u=((px-a_[:,0])*(c_[:,1]-a_[:,1])-(c_[:,0]-a_[:,0])*(py-a_[:,1]))/dd; w=((b_[:,0]-a_[:,0])*(py-a_[:,1])-(px-a_[:,0])*(b_[:,1]-a_[:,1]))/dd; h=a_[:,2]+u*(b_[:,2]-a_[:,2])+w*(c_[:,2]-a_[:,2]); ok=(u>=-.01)&(w>=-.01)&(u+w<=1.01)&(h>pt[pi,2]-1.6)&(h<pt[pi,2]+3.4); hh=np.full(len(pt),-1e9); np.maximum.at(hh,pi[ok],h[ok]); hh[hh<-1e8]=np.nan; j=0
            for i,k in I: S[i]['dk'][k]=np.fmax(S[i]['dk'][k],hh[j:j+len(k)]); j+=len(k)
        for q in S:
            f=np.isfinite(q['dk'])
            if f.sum()<3: q['dk'][:]=np.nan; continue
            i=np.nonzero(f)[0]; h_=q['s'][i]; j=np.searchsorted(h_,q['s'],side='right'); pr=q['s']-np.where(j>0,h_[np.maximum(j-1,0)],-1e9); nx=np.where(j<len(h_),h_[np.minimum(j,len(h_)-1)],1e9)-q['s']; q['on']=(((pr<20)&(nx<20))|(np.minimum(pr,nx)<1.))*1.   # holes in the official deck are bridged, but past its end the own girder starts at once   # the track levels of rail_phys follow the trackbed of the official models, no shift here
    decks()
    for q in S:                                                   # rail at least .20 m above the measured deck: lift of a few cm where the smoothed track lies too low
        if not np.isfinite(q['dk']).any(): continue
        d=q['w'][:,2]-q['dk']; f=np.where((d>-.1)&(d<.2),.2-d,0.)
        if f.any(): f=np.maximum(f,np.maximum(np.r_[f[1:],0],np.r_[0,f[:-1]])); f=np.convolve(np.pad(f,1,'edge'),np.ones(3)/3,'valid'); q['w'][:,2]+=np.maximum(f,np.where((d>-.1)&(d<.2),.2-d,0.))
    CV=covers(C,O,infr)                                           # official platform roofs: no masts under them, contact wire just below
    def under_cover(x,y,b=0.):
        import shapely; r=np.full(len(x),np.nan)
        for c in CV: r[shapely.contains_xy(c['P'].buffer(b),x,y)]=c['under']
        return r
    def beside(xy,z,i):
        """edge points that lie on the deck of another track at the same height: no parapet there"""
        r=np.zeros(len(xy),bool)
        for j,o in enumerate(S):
            if j==i or 'tr3' not in o: continue
            d,k=o['tr3'].query(np.c_[xy,z*2.]); r|=d<2.4
        return r
    from scipy.spatial import cKDTree
    for o in S:
        if o['p']['rail']!='monorail' and len(o['s'])>1: u=np.arange(0,o['s'][-1]+.5,1.); o['tr3']=cKDTree(np.stack([np.interp(u,o['s'],o['w'][:,k])*(2. if k==2 else 1.) for k in(0,1,2)],1))
    PC=[];MC=[]                                                   # candidates for piers and masts
    zt=lambda x,y: np.asarray(zat(x,y))
    def ribbon(a,b,k,mat): 
        """strip between two vertex rows for the segments k"""
        if k.any(): T.append(quads(a[:-1][k],b[:-1][k],b[1:][k],a[1:][k])); K.append(np.full(2*int(k.sum()),mat))
    for qi,q in enumerate(S):
        w,a,n,p=q['w'],q['a'],q['n'],q['p']; z=w[:,2].copy(); g=zt(w[:,0],w[:,1]); low=(a==0)|(a==3); z=np.where(low,np.maximum(z,g+.55),z); 
        if low.any() and len(z)>4: z=np.convolve(np.pad(z,2,'edge'),np.ones(5)/5,'valid')*low+z*~low
        z=np.where(low,np.maximum(z,g+.5),z); street=hk and p['rail']=='tram'; z=g+.05 if street else z; q['z']=z; dc=np.hypot(w[:,0]-C[0],w[:,1]-C[1]); vis=infr(w[:,0],w[:,1],60.,0.)&(dc<R); k=(a[:-1]!=1)&(vis[:-1]|vis[1:])&~inbridge(w[:-1,0],w[:-1,1]); q['dc']=dc
        if not k.any(): continue
        dl,dr=np.clip(w[:,4],1.6,4.5),np.clip(w[:,5],1.6,4.5); el,er=w[:,:2]+n*dl[:,None],w[:,:2]-n*dr[:,None]; sl,sr=dl<2.5,dr<2.5; q['sl'],q['sr']=sl,sr; Z=lambda xy,dz: np.c_[xy,z+dz]; yard=p['kind'] in('yard',) ; metro=p['rail'] in('subway','light_rail','monorail') or p['hs']
        el=np.where(sl[:,None],el,el+n*.55); er=np.where(sr[:,None],er,er-n*.55)
        v=k&((a[:-1]==2)|(a[:-1]==4)); b=k&~v; on_=q.get('on',np.zeros(len(w)))>.5; v&=~(on_[:-1]&on_[1:])
        if v.any():                                               # viaduct: slab, parapet, haunched girder
            j_=(k&~b&~v)&(np.r_[v[1:],False]|np.r_[False,v[:-1]]); ribbon(Z(el,-.32),Z(er,-.32),j_,m['slab'])     # own slab runs on a little under the end of the official deck
            ribbon(Z(el,-.22),Z(er,-.22),v,m['slab']); inl,inr=np.where(sl[:,None],el,el-n*1.7),np.where(sr[:,None],er,er+n*1.7); ribbon(Z(inr,-2.12),Z(inl,-2.12),v,m['conc'])
            for e,i_,sh,s in((el,inl,sl,1),(er,inr,sr,-1)):
                bs_=beside(e,z,qi); o=v&~sh[:-1]&~(bs_[:-1]|bs_[1:])
                if not o.any(): continue
                f=e-n*.22*s; ribbon(Z(e,.78),Z(e,-.75),o,m['side']); ribbon(Z(f,.78),Z(e,.78),o,m['conc']); ribbon(Z(f,-.22),Z(f,.78),o,m['side']); ribbon(Z(e,-.75),Z(i_,-1.15),o,m['conc']); ribbon(Z(i_,-1.15),Z(i_,-2.12),o,m['conc'])
        if street:                                                # rails in the road surface
            ribbon(Z(w[:,:2]+n*1.25,-.025),Z(w[:,:2]-n*1.25,-.025),b,m['slab']); b=b&False
        if b.any():                                               # ballast bed with slopes to the ground
            ribbon(Z(el,-.22),Z(er,-.22),b,m['bal'])
            for e,sh,s in((el,sl,1),(er,sr,-1)):
                o=b&~sh[:-1]; 
                if o.any(): gz=np.minimum(zt(e[:,0],e[:,1]),z-.3)-.4; hh=np.minimum(z-.22-gz,14.); f=e+n*(s*1.5*hh)[:,None]; ribbon(np.c_[e,z-.22],np.c_[f,z-.22-hh],o,m['bal2'])
        near=k&(np.minimum(dc[:-1],dc[1:])<TR)
        if near.any() and p['rail']!='monorail':
            for s in(-1,1):
                c=w[:,:2]+n*(s*.7525); r0,r1=c+n*.036,c-n*.036
                vv_=k&((a[:-1]==2)|(a[:-1]==4)) if metro else v                # strips under the rails, on the official deck as well
                if vv_.any() and metro: v_=v; v=vv_; ribbon(Z(c+n*.24,-.14),Z(c-n*.24,-.14),near&v,m['conc']); ribbon(Z(c+n*.24,-.22),Z(c+n*.24,-.14),near&v,m['conc']); ribbon(Z(c-n*.24,-.14),Z(c-n*.24,-.22),near&v,m['conc']); v=v_
                ribbon(Z(r0,0),Z(r1,0),near,m['rail']); ribbon(Z(r0,-.16),Z(r0,0),near,m['rail']); ribbon(Z(r1,0),Z(r1,-.16),near,m['rail'])
        x3=np.c_[w[:,:2],z,q['s']]
        if dc.min()<260 and p['rail']!='monorail' and not street:                # sleepers
            u=np.arange(0,q['s'][-1],.62); c=outline(x3,u); j=np.clip(np.searchsorted(q['s'],u)-1,0,len(a)-2); o=(a[j]!=1)&(np.hypot(c[:,0]-C[0],c[:,1]-C[1])<240)&~(((a[j]==2)|(a[j]==4))&bool(metro)); 
            if o.any(): obox(c[o]-[0,0,.22],np.tile([.12,1.27,.06],(int(o.sum()),1)),q['t'][j[o],0],q['t'][j[o],1],m['sleep'])
        u=np.arange(8,q['s'][-1]-2,4.); j=np.clip(np.searchsorted(q['s'],u)-1,0,len(a)-2); 
        if len(u):
            c=outline(x3,u); dl_,dr_=dl[j],dr[j]; pv=((a[j]==2)|(a[j]==4))&k[j]&~(q.get('on',np.zeros(len(w)))[j]>.5); o1,o2=sl[j]&~sr[j],sr[j]&~sl[j]; off=np.where(o1,dl_,np.where(o2,-dr_,np.where(sl[j]&sr[j],dl_,0.))); h=c[:,:2]+q['n'][j]*off[:,None]; PC.append(np.c_[h,c[:,2],q['t'][j],np.where(o1|o2|(sl[j]&sr[j]),2.6,1.5),np.full(len(u),q['i'])][pv])
            if (p['el'] in('contact_line','yes') or p['el'] is None and p['rail'] in('subway','rail') and not yard) and dc.min()<2200: kk=k[j]&(dc[j]<2200)&~(sl[j]&sr[j]); s_=np.where(~sl[j],1,-1); of=np.where(s_>0,dl_,dr_)-.35; MC.append(np.c_[c[:,:2]+q['n'][j]*(of*s_)[:,None],c[:,2],-q['n'][j]*s_[:,None],of,np.full(len(u),q['i'])][kk])
        if (p['el'] in('contact_line','yes') or street) and dc.min()<900:     # contact wire and catenary with sag
            u=np.arange(0,q['s'][-1],7.5); c=outline(x3,u); j=np.clip(np.searchsorted(q['s'],u)-1,0,len(a)-2); nn=q['n'][j]*.014; kk=(a[j]!=1)[:-1]&(np.hypot(c[:,0]-C[0],c[:,1]-C[1])<900)[:-1]; sag=.75*np.abs(np.cos(np.pi*u/50.)); 
            for dz in((np.full(len(u),5.6),) if p['rail'] in('tram','light_rail') else (np.full(len(u),5.0),5.55+sag)):
                ucv=under_cover(c[:,0],c[:,1],1.); fr_=np.isfinite(ucv); dz=np.where(fr_,np.minimum(dz,ucv-c[:,2]-.25),dz); kc=kk if dz[0]==5.0 or not fr_.any() or np.allclose(dz,5.6) else kk&~(fr_[:-1]&fr_[1:])
                ribbon(np.c_[c[:,:2]+nn,c[:,2]+dz],np.c_[c[:,:2]-nn,c[:,2]+dz],kc,m['wire']); ribbon(np.c_[c[:,:2],c[:,2]+dz+.014],np.c_[c[:,:2],c[:,2]+dz-.014],kc,m['wire'])
    def thin(Q,d,dz=2.):
        """keep points at least d apart (same track order first)"""
        keep=[]; grid={}
        for i,(x,y,z) in enumerate(Q[:,:3]):
            g=(int(x//d),int(y//d)); ok=True
            for a in(-1,0,1):
                for b in(-1,0,1):
                    for j in grid.get((g[0]+a,g[1]+b),()):
                        if (Q[j,0]-x)**2+(Q[j,1]-y)**2<d*d and abs(Q[j,2]-z)<dz: ok=False
            if ok: keep.append(i); grid.setdefault(g,[]).append(i)
        return Q[keep]
    if PC:
        Q=np.concatenate(PC)
        if len(Q):
            Q=thin(Q,31.); Q=Q[X['wet'](Q[:,0],Q[:,1])==0] if 'wet' in X else Q; g=np.asarray(zat(Q[:,0],Q[:,1]))-3; top=Q[:,2]-2.12; h=(top-g)/2; o=h>1.6; Q,g,top,h=Q[o],g[o],top[o],h[o]; f=len(Q)
            if f: obox(np.c_[Q[:,:2],g+h],np.c_[np.full(f,1.1),np.full(f,1.1),h],Q[:,3],Q[:,4],m['pier']); obox(np.c_[Q[:,:2],top-.55],np.c_[np.full(f,1.05),Q[:,5],np.full(f,.6)],Q[:,3],Q[:,4],m['pier']); npier=f
    if MC:
        Q=np.concatenate(MC)
        if len(Q):
            U=[]
            for i in np.unique(Q[:,6]): U.append(thin(Q[Q[:,6]==i],49.))
            Q=np.concatenate(U); Q=Q[~np.isfinite(under_cover(Q[:,0],Q[:,1],1.5))] if CV else Q; f=len(Q); nmast=f; tx,ty=Q[:,4],-Q[:,3]
            obox(np.c_[Q[:,:2],Q[:,2]+3.4],np.tile([.11,.11,3.6],(f,1)),tx,ty,m['mast'])
            for dz,ex in((6.32,.06),(5.35,.04)): obox(np.c_[Q[:,:2]+Q[:,3:5]*(Q[:,5]/2)[:,None],Q[:,2]+dz],np.c_[np.full(f,ex),Q[:,5]/2,np.full(f,ex)],tx,ty,m['mast'])
            obox(np.c_[Q[:,:2]+Q[:,3:5]*.45,Q[:,2]+6.32],np.tile([.09,.16,.09],(f,1)),tx,ty,m['ins'])
    # ---- trains on the running lines
    cars=[];mats={}
    def M(lid,kind):
        if (lid,kind) not in mats:
            c=lin(int((col.get(lid) or '#7a8890')[1:],16)); body=lin(0xe3e6e7); f=2 if kind=='subway_hk' else 0; dr=tuple(.65*a+.35*b for a,b in zip(body,c)) if kind!='hs' else body; body=c if kind=='tram_hk' else body; mats[lid,kind]=dict(body=pm(body,m=f),roof=pm(lin(0xb4b8b9)),roof2=pm(lin(0x9da1a1)),dark=pm(lin(0x2e3032)),line=pm(lin(0xdfe3cf) if kind=='tram_hk' else c),plate=pm((.9,.9,.85),(3.2,2.9,2.3)),tail=pm((.4,.02,.02),(9,.35,.15)),door=pm(dr,m=f),win=pm(lin(0x2b3338),tuple(k_*V.get('trainglow',1.) for k_ in(1.25,1.18,1.04)),m=1,seed=6) if kind!='tram_hk' else pm(lin(0x2b3338),(.24,.20,.145),m=1),winl=pm(lin(0x23282b),(.06,.05,.036),m=1),wind=pm(lin(0x1d2428),(.10,.09,.08),m=1),mask=pm(lin(0x15181a)),scr=pm(lin(0x20282d),(.012,.011,.010)),dest=pm((.05,.04,.02),(1.6,.95,.25)),head=pm((.9,.9,.85),(14,13,11)))
        return mats[lid,kind]
    LGT=[]; own_=lambda q: bool(q['p']['lines']) and q['p']['kind']=='main'; ok_=lambda q: (own_(q) or q['p']['rail']=='rail' and q['p']['kind'] in('main','siding')) and not q['p'].get('twin') and q['p']['len']>=200 and 'z' in q   # tracks without a line id only get trains asked for in train_at
    TA={(lo,la): min([np.hypot(*(q['w'][:,:2]+0-(np.array(ll2xy(lo,la),float)-O)).T).min() for q in S if ok_(q)] or [1e9]) for lo,la in V.get('train_at',[])}
    for q in S:
        p=q['p']
        if not ok_(q): continue
        rk=p['rail']; kind='hs' if p['hs'] else rk+'_hk' if hk and rk in('subway','tram') else rk if rk in KIND else 'rail'; L=KIND[kind][0]; lid=p['lines'][0] if p['lines'] else None; n=ncars(lid,rk,p['hs']); SPC=GAP.get(rk,900.)*(5200/2300 if p['hs'] and rk!='rail' else 1)*V.get('train_gap',1.); x3=np.c_[q['w'][:,:2],q['z'],q['s']]; n=max(1,min(n,int((q['s'][-1]-6)//L))); mt=M(lid,kind)
        S0=np.arange(rn.uniform(60,SPC*.9),q['s'][-1]-n*L-20,SPC*rn.uniform(.85,1.2))
        if not own_(q): S0=S0[:0]
        for lo,la in V.get('train_at',[]):                                     # a train stands where the view asks for one, others keep clear of it
            pt=np.array(ll2xy(lo,la),float)-O; dq=np.hypot(*(x3[:,:2]-pt).T); jq=int(dq.argmin())
            if dq[jq]<9 and TA[(lo,la)]==dq[jq]: S0=np.r_[S0[np.abs(S0+n*L/2-x3[jq,3])>n*L+14],np.clip(x3[jq,3]-n*L/2,3.,max(q['s'][-1]-n*L-3,3.))]
        for s0 in S0:
            c0=outline(x3,np.array([s0+n*L/2]))[0]; d=np.hypot(c0[0]-C[0],c0[1]-C[1]); 
            if d>min(R,6000) or not infr(c0[:1],c0[1:2],60.,n*L/2)[0]: continue
            ok=0; fl=0                                                     # head of the train: from the side on which the other track lies (left-hand running in Hong Kong, Macau and on the national railway, right-hand on mainland metros)
            if n>1:
                a,b=outline(x3,np.array([s0+n*L/2-4,s0+n*L/2+4])); tq=(b-a)[:2]/max(np.hypot(*(b-a)[:2]),1e-6); m0=((a+b)/2)[:2]; c_=[]
                for q2 in S:
                    if q2 is q or q2['p']['kind']!='main' or q2['p']['rail']!=q['p']['rail']: continue
                    v2=q2['w'][:,:2]-m0; g2=np.abs(v2@tq)<12
                    if g2.any(): w2=tq[0]*v2[g2,1]-tq[1]*v2[g2,0]; w2=w2[(np.abs(w2)>2.5)&(np.abs(w2)<8)]; c_+=[w2[np.abs(w2).argmin()]] if len(w2) else []
                if c_: k2=min(c_,key=abs); fl=int((k2>0)==bool(hk or q['p']['rail']=='rail'))
            hd=0 if fl else n-1
            for i in range(n):
                a,b=outline(x3,np.array([s0+i*L+L*.15,s0+i*L+L*.85])); j=np.clip(np.searchsorted(q['s'],s0+(i+.5)*L)-1,0,len(q['a'])-2)
                if q['a'][j]==1: continue
                t=b-a; t/=np.linalg.norm(t); mid=(a+b)/2; e=1 if i==hd else 2 if i in(0,n-1) else 0; B,PP=tram(mt) if kind=='tram_hk' and d<500 else car(kind,e,mt,d<1400); 
                if i==0 and n>1: B=B*[-1,1,1]
                nx=np.array([-t[1],t[0],0.]); nx/=np.linalg.norm(nx); zz=np.cross(t,nx); W=mid+B[...,:1]*t+B[...,1:2]*nx+B[...,2:]*zz; T.append(np.concatenate([W[:,[0,1,2]],W[:,[0,2,3]]])); K.append(np.r_[PP,PP]); ok=1
                if i==hd and d<2500: LGT.append((*(b+t*L*.17+[0,0,1.4]),*t) if not fl else (*(a-t*L*.17+[0,0,1.4]),*-t))
            ntrain+=ok
    # yard lighting by rule (q 2): 20 m masts about 100 m apart where five or more open railway tracks run side by side, between the tracks or beside them
    P_=[np.c_[q['w'][:,:2],q['z'],np.full(len(q['w']),i)][np.isin(q['a'],(0,3))&(np.hypot(q['w'][:,0]-C[0],q['w'][:,1]-C[1])<min(R,4000))] for i,q in enumerate(S) if q['p']['rail']=='rail' and 'z' in q]; P_=np.concatenate(P_) if P_ else np.zeros((0,4)); ny=0
    if len(P_)>50:
        from scipy.spatial import cKDTree
        kt=cKDTree(P_[:,:2]); cell=np.unique(np.floor(P_[:,:2]/100),axis=0); ps=[]
        for cx_,cy_ in cell:
            c_=np.array([cx_+.5,cy_+.5])*100; k_=kt.query_ball_point(c_,40.)
            if len(set(P_[k_,3]))<5: continue
            g_=c_+np.stack(np.meshgrid(np.arange(-46,47,4.),np.arange(-46,47,4.)),-1).reshape(-1,2); d_,i_=kt.query(g_); o_=(d_>2.6)&(d_<14)
            if o_.any(): j_=np.nonzero(o_)[0][np.hypot(*(g_[o_]-c_).T).argmin()]; ps.append((*g_[j_],P_[i_[j_],2]))
        if ps:
            ps=np.array(ps); ny=len(ps); obox(np.c_[ps[:,:2],ps[:,2]+9.6],np.tile([.22,.22,10.4],(ny,1)),np.ones(ny),np.zeros(ny),m['mast']); obox(np.c_[ps[:,:2],ps[:,2]+20.],np.tile([.8,.8,.12],(ny,1)),np.ones(ny),np.zeros(ny),m['mast'])
            q_=np.zeros(ny,X['ldtype']); q_['p']=ps+[0,0,19.6]; q_['e']=np.array([1.066,.99,.895])*(260000/60./np.pi); q_['n'][:,2]=-1; q_['r']=.45; X['lights'].append(q_)
    if LGT: g=np.array(LGT); q=np.zeros(len(g),X['ldtype']); q['p']=g[:,:3]; q['n']=g[:,3:]; q['e']=np.array([1.05,1,.9])*160.; q['k']=1; q['r']=.12; X['lights'].append(q)
    # ---- platforms in the open air (mapped or surveyed outlines); a building in the data hides them by itself
    np_=0; import shapely, mapbox_earcut as earcut
    PLT=[]
    ISL=islands(O) if hk else {}
    for s in J['stations']:
        x,y=s['xy'][0]-O[0],s['xy'][1]-O[1]
        if s['status']!='O' or not infr(np.array([x]),np.array([y]),60.,150.)[0] or np.hypot(x-C[0],y-C[1])>5000: continue
        for l in s['lines']:
            if (l.get('depth') or 9)>1 or l['status']!='O': continue
            done_=set()
            for f in l.get('platforms') or []:
                if f.get('type')=='edge': e=np.array(f['edge']); c=np.array(f['track_centre']); off=e.mean(0)-c.mean(0); off/=max(np.hypot(*off),.1); r=np.r_[e,(e+off*3.6)[::-1]]
                elif f.get('poly'): r=np.array(f['poly'])
                else: continue
                g=shapely.Polygon(r-O).buffer(0); g=max(g.geoms,key=lambda k:k.area) if hasattr(g,'geoms') else g
                if g.area<40: continue
                if f.get('type')=='edge' and s.get('en') in ISL:          # the whole surveyed platform instead of a strip along its edge
                    md_=shapely.LineString(e-O).interpolate(.5,normalized=True); ip_=next((i for i,k in enumerate(ISL[s['en']]) if k.distance(md_)<3. and k.area>=.8*g.area),None); full_=ISL[s['en']][ip_] if ip_ is not None else None
                else: full_=None
                if l.get('z_rail',0)>s.get('ground',0)+3: # row of lamps along the inner side of the platform
                    c_=np.asarray(g.exterior.coords); ls=shapely.LineString(e-O+off*1.6) if f.get('type')=='edge' else None
                    if ls is not None and ls.length>20: q_=[ls.interpolate(k) for k in np.arange(4,ls.length-2,8.)]; PLT.append(np.array([[k.x,k.y,float(f['z'])+3.2] for k in q_]))
                if full_ is not None:
                    if ip_ in done_: continue
                    done_.add(ip_); g=full_; rg_=shapely.geometry.polygon.orient(g); vs_=[np.array(k.coords)[:-1] for k in(rg_.exterior,*rg_.interiors)]; w_=np.concatenate(vs_); z=float(f['z']); t=np.asarray(earcut.triangulate_float64(w_,np.cumsum([len(k) for k in vs_]).astype('u4'))).reshape(-1,3); T+=[np.c_[w_,np.full(len(w_),z)][t]]; K+=[np.full(len(t),m['plat'])]; np_+=1
                    for k in vs_: nx_=np.roll(k,-1,0); Lh=lambda q,h: np.c_[q,np.full(len(q),h)]; T.append(quads(Lh(k,z-1.3),Lh(nx_,z-1.3),Lh(nx_,z),Lh(k,z))); K.append(np.full(2*len(k),m['conc']))
                    ou_=shapely.Polygon(g.exterior)
                    for q_ in J['stations'][J['stations'].index(s)]['lines']:                      # yellow strip along the train edges only
                        for f_ in q_.get('platforms') or []:
                            if f_.get('type')!='edge': continue
                            c_=np.array(f_['edge'])-O; 
                            if ou_.distance(shapely.LineString(c_))>3.: continue
                            of_=c_.mean(0)-(np.array(f_['track_centre'])-O).mean(0); of_/=max(np.hypot(*of_),.1); a_,b_=c_+of_*.55,c_+of_*.95; T.append(quads(np.c_[a_[:-1],np.full(len(a_)-1,z+.012)],np.c_[b_[:-1],np.full(len(a_)-1,z+.012)],np.c_[b_[1:],np.full(len(a_)-1,z+.012)],np.c_[a_[1:],np.full(len(a_)-1,z+.012)])); K.append(np.full(2*(len(a_)-1),m['edge']))
                    continue
                v=np.array(shapely.geometry.polygon.orient(g).exterior.coords)[:-1]; z=float(f['z']); t=np.asarray(earcut.triangulate_float64(v,np.array([len(v)],'u4'))).reshape(-1,3); up_=lambda h: np.c_[v,np.full(len(v),h)]; nxt=np.roll(np.arange(len(v)),-1); lo=up_(z-1.3); hi=up_(z)
                T+= [hi[t],lo[t],quads(lo,lo[nxt],hi[nxt],hi)]; K+= [np.full(len(t),m['plat']),np.full(len(t),m['conc']),np.full(2*len(v),m['conc'])]; np_+=1
                # tactile strip along the outline
                i_=g.buffer(-.55); o_=g.buffer(-.95)
                if i_.geom_type=='Polygon' and o_.geom_type=='Polygon' and not o_.is_empty: rr=i_.difference(o_); vv=[np.array(k.coords)[:-1] for k in(rr.exterior,*rr.interiors)] if rr.geom_type=='Polygon' else None
                else: vv=None
                if vv: w=np.concatenate(vv); t=np.asarray(earcut.triangulate_float64(w,np.cumsum([len(k) for k in vv]).astype('u4'))).reshape(-1,3); T.append(np.c_[w,np.full(len(w),z+.012)][t]); K.append(np.full(len(t),m['edge']))
    for c in CV:                                                  # official roof, plain grey; posts by rule (q 3): one row, 12 m apart, along the middle of the platform
        T.append(c['t']); K.append(np.full(len(c['t']),m['roof']) if c['roof'] is None else np.where(c['roof'],m['roof'],m['conc']))
        if c['roof'] is not None: continue                        # whole official station with its own posts
        for pl in [k for v in ISL.values() for k in v if shapely.Polygon(k.exterior).intersection(c['P']).area>.8*k.area]:
            e_=np.array(pl.exterior.minimum_rotated_rectangle.exterior.coords); l_=np.hypot(*np.diff(e_,axis=0).T); j=int(np.argmax(l_[:2])); d_=(e_[j+1]-e_[j])/l_[j]; o_=e_[:4].mean(0); n_=np.array([-d_[1],d_[0]]); q_=[]
            for u in np.arange(-l_[j]/2+6,l_[j]/2-5,12.):
                i_=shapely.LineString([o_+d_*u-n_*30,o_+d_*u+n_*30]).intersection(shapely.Polygon(pl.exterior))
                if i_.is_empty: continue
                h_=i_.centroid
                if pl.buffer(-.4).contains(h_): q_.append((h_.x,h_.y))
            z=next((float(f['z']) for s in J['stations'] if s.get('en') in ISL and any(k is pl for k in ISL[s['en']]) for l in s['lines'] for f in l.get('platforms') or [] if f.get('type')=='edge'),None)
            if q_ and z is not None: q_=np.array(q_); f=len(q_); hh=(c['under']-z)/2; obox(np.c_[q_,np.full(f,z+hh)],np.tile([.2,.2,hh],(f,1)),np.full(f,d_[0]),np.full(f,d_[1]),m['conc'])
    if PLT: # light under the roofs of stations above ground, by rule (q 2): two rows of lamps, 8 m apart, 3.2 m above the platform
        g=np.concatenate(PLT); q=np.zeros(len(g),X['ldtype']); q['p']=g; q['n'][:,2]=-1; q['e']=np.array([1.0,.97,.90])*(4200/60./np.pi); q['r']=.25; X['lights'].append(q)
    if T: add(np.concatenate(T),0,np.concatenate(K))
    return f'{len(S)} tracks, {sum(map(len,T))} triangles, {npier} piers, {nmast} masts, {ntrain} trains, {np_} platforms, {ny} yard lights'
