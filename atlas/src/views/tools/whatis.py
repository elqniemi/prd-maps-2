"""whatis.py VIEW WIDTH x,y ... : the building footprint (row of bld_items, name, height, hidden or replaced) and the model that stand behind a picture point"""
import sys,os,json,glob,numpy as np; A=os.path.abspath(os.path.dirname(__file__)+'/../../..')+'/'; sys.path[:0]=[A+'src/common',A+'src/views']; from proj import ll2xy; import mood,shapely
N,W_=sys.argv[1:3]; S=f'{A}data/tmp_views/{N}_{W_}'; J=json.load(open(S+'/scene.json')); c=J['cam']; o,r,u,f=(np.array(c[k],float) for k in 'pruf'); W,H,t=c['w'],c['h'],c['t']; T=np.memmap(S+'/tri.bin','f4','r').reshape(-1,3,3); I=np.fromfile(S+'/tinfo.bin','u4'); V=mood.cam(N); O=np.array(ll2xy(V['lon'],V['lat']),float).ravel()-o[:2]
B=np.load(A+'data/derived/bld_items.npy',mmap_mode='r'); R=np.load(A+'data/derived/bld_rings.npy',mmap_mode='r'); BV=np.load(A+'data/derived/bld_verts.npy',mmap_mode='r'); hid=set(np.load(A+'data/derived/bld_hide.npy').tolist()); ix=[e for p in glob.glob(A+'data/models/index_??.json')+[A+'data/derived/views_models/index_views.json'] for e in json.load(open(p))]; vt={i:e['slug'] for e in ix for i in e.get('rows',())}
for a in sys.argv[3:]:
    x,y=map(float,a.split(',')); d=f+r*((x-W*c['cx'])*2*t/W)-u*((y-H*c['cy'])*2*t/W); d/=np.linalg.norm(d); b=(1e9,0)
    for k in range(0,len(T),2000000):
        q=np.asarray(T[k:k+2000000],'f8'); e1=q[:,1]-q[:,0]; e2=q[:,2]-q[:,0]; h=np.cross(d,e2); D=(e1*h).sum(1); D=np.where(abs(D)<1e-12,1e-12,D); s=o-q[:,0]; A_=(s*h).sum(1)/D; g=np.cross(s,e1); g_=g@d/D; l=(e2*g).sum(1)/D; m=(A_>=0)&(g_>=0)&(A_+g_<=1)&(l>.1)
        if m.any(): i=np.where(m,l,1e9).argmin(); b=min(b,(l[i],k+i))
    P=o+d*b[0]; X=P[:2]+O+d[:2]*.6; print(a,'dist %.0f m, height %.1f, kind %d, place %.1f %.1f'%(b[0],P[2],I[b[1]]>>28,*X))
    for i in np.nonzero((B['x0']<X[0]+3)&(B['x1']>X[0]-3)&(B['y0']<X[1]+3)&(B['y1']>X[1]-3))[0]:
        n,m=R[B['ring0'][i]]; g=shapely.make_valid(shapely.Polygon(np.asarray(BV[n:n+m],float))); print('   footprint',i,'h',round(float(B['h'][i]),1),'h0',round(float(B['h0'][i]),1),'distance',round(g.distance(shapely.Point(X)),1),'area',round(g.area),'hidden' if i in hid else '','replaced by '+vt[i] if i in vt else '')
    for e in ix:
        q=np.array(ll2xy(e['lon'],e['lat']),float).ravel(); bb=e.get('bbox'); bb and q[0]+bb[0]<X[0]<q[0]+bb[3] and q[1]+bb[1]<X[1]<q[1]+bb[4] and print('   model',e['slug'],e.get('kind',''))
