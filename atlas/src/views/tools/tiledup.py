"""tiledup.py VIEW : footprints that stand in a building of an official sheet of this view (key viewtiles) although the sheet does not replace them; candidates for the camera key dup (-w writes those covered over 80 % into the camera file). Prints row, height, base, area, share of the footprint covered by the model above 4 m, median height of the model there."""
import sys,os,json,glob,numpy as np; A=os.path.abspath(os.path.dirname(__file__)+'/../../..')+'/'; sys.path[:0]=[A+'src/common',A+'src/views']; from proj import ll2xy; import mood; from PIL import Image,ImageDraw
V=mood.cam(sys.argv[1]); C=np.array(ll2xy(V['lon'],V['lat']),float).ravel(); D=A+'data/derived/'; B=np.load(D+'bld_items.npy'); R=np.load(D+'bld_rings.npy',mmap_mode='r'); BV=np.load(D+'bld_verts.npy',mmap_mode='r'); hid=set(np.load(D+'bld_hide.npy').tolist())|set(V.get('dup',())); zf=lambda *a:0
IX=[e for e in json.load(open(D+'views_models/index_views.json')) if e['slug'][8:].replace('_','-').upper() in V['viewtiles']]; own={i for e in IX for i in e['rows']}; G=[]
for p in glob.glob(A+'data/models/index_??.json'): hid|={i for e in json.load(open(p)) for i in e.get('rows',())}
for e in IX:
    z=np.load(D+'views_models/'+e['slug']+'.npz'); q=np.round(np.array(ll2xy(e['lon'],e['lat']),float).ravel(),1); T=z['v'][z['f']].astype(float); T[...,:2]+=q; T[...,2]+=0; c=z['c']; inf=((c==[128,129,129]).all(1)|(c==[176,178,174]).all(1))&(z['ti']<0); n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0])[:,2]; G.append(T[~inf&(n>1e-3)])
T=np.concatenate(G); lo,hi=T.reshape(-1,3)[:,:2].min(0),T.reshape(-1,3)[:,:2].max(0); tb0,tb1=T[...,:2].min(1),T[...,:2].max(1); o=[]
for i in np.nonzero((B['x0']<hi[0])&(B['x1']>lo[0])&(B['y0']<hi[1])&(B['y1']>lo[1]))[0]:
    if int(i) in own or int(i) in hid: continue
    b=B[i]; ox,oy=b['x0'],b['y0']; s=2.; w,h=int((b['x1']-ox)*s)+2,int((b['y1']-oy)*s)+2
    if w*h>4e6: continue
    k=(tb1[:,0]>ox)&(tb0[:,0]<b['x1'])&(tb1[:,1]>oy)&(tb0[:,1]<b['y1'])
    if not k.any(): continue
    J=Image.new('1',(w,h)); d=ImageDraw.Draw(J)
    for j,(p,m) in enumerate(np.asarray(R[b['ring0']:b['ring0']+b['nring']])): d.polygon([tuple(v) for v in (np.asarray(BV[p:p+m],float)-[ox,oy])*s],fill=0 if j else 1)
    t=T[k]; t=t[np.argsort(t[:,:,2].mean(1))]; I=Image.new('F',(w,h)); d=ImageDraw.Draw(I); [d.polygon([tuple(v) for v in (a[:,:2]-[ox,oy])*s],fill=float(a[:,2].mean())) for a in t]; J=np.array(J); Z=np.array(I)[J]
    if not len(Z): continue
    f=float((Z>4).mean())
    if f>.25: o.append((round(float(np.hypot((b['x0']+b['x1'])/2-C[0],(b['y0']+b['y1'])/2-C[1]))),int(i),round(float(b['h']),1),round(float(b['h0']),1),round(J.sum()/s/s),round(f,2),round(float(np.median(Z[Z>4])),1)))
for a in sorted(o): print(*a)
L=sorted(a[1] for a in o if a[5]>=.8); print(len(L),'rows covered over 80 %')
if '-w' in sys.argv: # into the camera file, beside the rows that stand there already
    p=f'{A}src/views/cams/{sys.argv[1]}.json'; J=json.load(open(p)); J['dup']=sorted(set(J.get('dup',[]))|set(L)); json.dump(J,open(p,'w'),ensure_ascii=False,indent=1)
