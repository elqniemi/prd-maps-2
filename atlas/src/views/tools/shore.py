"""shore.py NAME WIDTH LIGHT SPP [exp] [x0,y0,x1,y1 ...] : new quay walls in a finished picture. Only a narrow band along the drawn walls and their mirror image takes new pixels.
Boxes limit the work to the listed places. Writes final/NAME_LIGHT_p.png from the finished picture (or goes on from an existing _p with GOON=1)."""
import os; A=os.path.abspath(os.path.dirname(__file__)+'/../../..')+'/'; KD=A+'data/tmp_views/check/'; os.makedirs(KD,exist_ok=True)
import sys,json,os,subprocess,numpy as np; from PIL import Image,ImageDraw; from scipy.ndimage import maximum_filter,gaussian_filter,label,find_objects; Image.MAX_IMAGE_PIXELS=None
R=A; KS=KD; os.chdir(R); n,w,li,spp=sys.argv[1:5]; ex=float(sys.argv[5]) if len(sys.argv)>5 and sys.argv[5]!='-' else 0; BX=[tuple(map(int,a.split(','))) for a in sys.argv[6:]]
D=f'data/tmp_views/{n}_{w}'; X=D+'_s'+li; B='data/tmp_lumen/target/release/lumen'; F=f'out/views/final/{n}_{li}'; J=json.load(open(D+'/scene.json')); c=J['cam']; o,r,u,f=(np.array(c[k],float) for k in 'pruf'); W,H,t=c['w'],c['h'],c['t']
subprocess.run(['python3','src/views/mood.py','scene',D+'/scene.json',n],check=True)
T=np.memmap(D+'/tri.bin','f4','r').reshape(-1,3,3); I=np.fromfile(D+'/tinfo.bin','u4'); pm=np.fromfile(D+'/pm.bin',dtype=[('c','f4',3),('e','f4',3),('m','u4'),('s','u4')]); hx=lambda h:np.array([(lambda v:v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4)((h>>s&255)/255) for s in(16,8,0)])
ok=np.zeros(len(pm),bool)
for h,m in((0xa39d90,11),(0x857d6e,None)): ok|=(np.abs(pm['c']-hx(h)).max(1)<.004)&(True if m is None else pm['m']==m)
i=np.nonzero(I>>28==0)[0]; i=i[ok[I[i]&0xfffffff]]; q=np.asarray(T[i],float)-o; z=q@f; k=(z>5).all(1); q,z=q[k],z[k]; px=np.stack([W*c['cx']+q@r/z*W/(2*t),H*c['cy']-q@u/z*W/(2*t)],-1); i=i[k]
old=Image.open((F+'_p.png') if os.environ.get('GOON') and os.path.exists(F+'_p.png') else F+'.png'); info={a:b for a,b in old.info.items() if a in('icc_profile','dpi')}; old=old.convert('RGB'); fw,fh=old.size; oy=int(round(H*(J.get('crop',0) or 0))); 
cam=json.load(open(f'src/views/cams/{n}.json')); cr=cam.get('crop_'+li); oy=round(H*cr[0]) if cr else 0; px[...,1]-=oy
M=Image.new('L',(fw,fh)); d=ImageDraw.Draw(M); hmax=0
for a in px[(px[...,0].max(1)>0)&(px[...,0].min(1)<fw)&(px[...,1].max(1)>0)&(px[...,1].min(1)<fh)]: d.polygon([tuple(v) for v in a],fill=255); (d.line([tuple(v) for v in a]+[tuple(a[0])],fill=255,width=2) if not os.environ.get('MASK') else 0)
M=np.array(M)>0
if BX:
    k=np.zeros_like(M)
    for a in BX: k[max(a[1],0):a[3],max(a[0],0):a[2]]=1
    M&=k
print('wall pixels',M.sum()); up,dn=6,10; N=maximum_filter(M,size=(up+dn+1,9),origin=(-(dn-up)//2 if 0 else 0,0)); N|=np.roll(maximum_filter(M,size=(9,5)),8,0)
np.save(KS+f'sh_{n}_{li}_wall.npy',np.packbits(M))   # for wall_only.py

tl=sorted({((y+oy)//256,x//256) for y,x in zip(*np.nonzero(maximum_filter(N,15)[::4,::4]))} if 0 else {(int(y*4+oy)//256,int(x*4)//256) for y,x in zip(*np.nonzero(maximum_filter(N,25)[::4,::4]))}); print('tiles',len(tl)); open(KS+f'sh_{n}_{li}.txt','w').write(','.join(f'{a}_{b}' for a,b in tl))
if spp=='0': sys.exit()
if os.environ.get('MASK'): sys.exit()
subprocess.run([B,'render',D,X,'--light',li,'--spp',spp,'--extra','8','--threads',os.environ.get('LT','1'),'--tiles',','.join(f'{a}_{b}' for a,b in tl)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
G=np.zeros((H//256+2,W//256+2),bool)
for a,b in tl: G[a,b]=1
lb,_=label(G); C=[]
for s in find_objects(lb): C+=[(b*256,s[0].start*256,min(W,min(b+8,s[1].stop)*256),min(H,s[0].stop*256)) for b in range(s[1].start,s[1].stop,8)]
args=subprocess.run(['python3','src/views/mood.py','args',n,li],capture_output=True,text=True).stdout.split(); O=np.asarray(old)
def res(e,a):
    p=KS+f'sh_{n}_t.png'; subprocess.run([B,'resolve',D,X,p,'--light',li,*args,'--exp',str(e),'--crops',f'{a[0]},{a[1]},{a[2]-a[0]},{a[3]-a[1]}'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); return np.asarray(Image.open(p).convert('RGB')).astype('f4')
def cut(a): return slice(max(a[1]-oy,0),min(a[3]-oy,fh)),slice(a[0],a[2])
if not ex: # exposure of the finished picture: median brightness of unchanged pixels
    a=max(C,key=lambda a:(a[2]-a[0])*(a[3]-a[1])); s=cut(a); gt=np.zeros((a[3]-a[1],a[2]-a[0]),bool)
    for y,x in tl:
        if a[0]<=x*256<a[2] and a[1]<=y*256<a[3]: gt[y*256-a[1]:y*256-a[1]+256,x*256-a[0]:x*256-a[0]+256]=1
    top=max(oy-a[1],0); g=gt[top:top+s[0].stop-s[0].start]&~N[s]; tgt=np.median(O[s][g].mean(1)); lo,hi=.3,8.
    for _ in range(9):
        ex=(lo*hi)**.5; v=np.median(res(ex,a)[top:top+s[0].stop-s[0].start][g].mean(1)); lo,hi=(ex,hi) if v<tgt else (lo,ex)
    print('exposure found',round(ex,3),v,tgt)
out=O.astype('f4').copy(); st=[]
for a in C:
    s=cut(a); q=res(ex,a); top=max(oy-a[1],0); h=s[0].stop-s[0].start; q=q[top:top+h]; p=O[s].astype('f4'); m=N[s]; gt=np.zeros(m.shape,bool)
    for y,x in tl:
        y0,x0=y*256-oy-s[0].start,x*256-a[0]
        if a[0]<=x*256<a[2] and y0<h and y0+256>0: gt[max(y0,0):max(y0+256,0),x0:x0+256]=1
    dk=maximum_filter(M[s],size=(61,9))&gt&~m&((q-p).mean(2)>22); m=m|maximum_filter(dk,3)   # rest of the old dark slivers behind the wall
    g=(gt&~m&(np.abs(q-p).max(2)<12)).astype('f4'); w0=gaussian_filter(g,24)+1e-4; off=np.stack([gaussian_filter(((p-q)*g[...,None])[...,j],24)/w0 for j in range(3)],-1); mm=np.clip(gaussian_filter((m&gt).astype('f4'),1.6)*1.25-.12,0,1)[...,None]; e=p+(q+off-p)*mm; out[s]=np.where(mm>0,e,out[s]); st.append(float(np.abs(off[m]).mean()) if m.any() else 0)
print('mean offset',np.round(st,1)); im=np.clip(out+(np.random.default_rng(1).random(out.shape)*.99 if 0 else .5),0,255).astype('u1'); Image.fromarray(im).save(F+'_p.png',**info); print('written',F+'_p.png',ex)
