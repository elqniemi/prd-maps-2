"""Top-down height-coloured previews from the final npy files (or tmp blocks). usage: preview.py name lon lat halfwidth_m px"""
import sys,numpy as np; from PIL import Image,ImageDraw
A='/home/user/prd-atlas'; sys.path.insert(0,A+'/src/common'); from proj import ll2xy
D=A+'/data/derived/'; V=dict(central=(114.158,22.283,1300),kowloon=(114.171,22.306,1500),futian=(114.058,22.537,1500),zhujiang=(113.322,23.121,1400),dongguan=(113.79,22.82,1500),macau=(113.545,22.192,1400),village=(113.62,23.35,900),baishizhou=(113.967,22.541,900),foshan=(113.113,23.03,1300),tko=(114.263,22.31,1200),shajing=(113.82,22.73,1300),guangzhou_old=(113.255,23.12,1200))
I=np.load(D+'bld_items.npy',mmap_mode='r');R=np.load(D+'bld_rings.npy',mmap_mode='r');P=np.load(D+'bld_verts.npy',mmap_mode='r');T=np.load(D+'bld_tiles.npy')
ST=[(0,(70,60,90)),(6,(80,110,170)),(15,(70,170,180)),(30,(120,200,120)),(60,(235,220,90)),(100,(240,150,60)),(150,(225,70,60)),(250,(200,40,160)),(600,(255,255,255))]
def ramp(h): return tuple(int(np.interp(h,[s[0] for s in ST],[s[1][k] for s in ST])) for k in range(3))
CC=[(150,150,150),(230,130,60),(230,190,110),(200,90,80),(90,130,220),(180,90,200),(130,130,100),(90,190,190),(60,60,60),(40,40,40),(60,200,90),(240,40,40)]
def draw(n,lo,la,hw,px=1500,by='h'):
    x,y=map(float,ll2xy(lo,la)); s=px/(2*hw); im=Image.new('RGB',(px,px),(24,26,32)); d=ImageDraw.Draw(im); a,b=int((x-hw+150000)//2000),int((x+hw+150000)//2000); c,e=int((y-hw+120000)//2000),int((y+hw+120000)//2000); L=[]
    for j in range(c-1,e+2):
        for i in range(a-1,b+2): st,nn=T[j,i]; L.append(np.arange(st,st+nn))
    ix=np.concatenate(L); it=I[ix]; k=(it['x1']>x-hw)&(it['x0']<x+hw)&(it['y1']>y-hw)&(it['y0']<y+hw); ix=ix[k]; it=it[k]
    for z in np.argsort(it['h'],kind='stable'):
        q=it[z]; 
        for r in range(q['nring']):
            v0,cn=R[q['ring0']+r]; p=np.asarray(P[v0:v0+cn]); p=[((u-x+hw)*s,(y+hw-w)*s) for u,w in p]; d.polygon(p,fill=(ramp(q['h']) if by=='h' else CC[q['cls']]) if r==0 else (24,26,32),outline=(15,15,20))
    im.save(f'{A}/out/preview/bld_{n}{"" if by=="h" else "_cls"}.png'); print(n,len(ix),'h pct 5/25/50/75/95/max',np.percentile(it['h'],[5,25,50,75,95,100]).round(1),'cls',np.bincount(it['cls'],minlength=12),'q',np.bincount(it['q'],minlength=4))
if __name__=='__main__':
    a=sys.argv[1:]
    for n in(a[1:] if a and a[0]=='cls' else a) or V: draw(n,*V[n],by='cls' if a and a[0]=='cls' else 'h')
