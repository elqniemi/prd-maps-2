"""cutspot.py wall OUT_PREFIX C0 C1 | t,t,..   every station opening of wall tiles at 100 %, day and night side by side; sheets of 24"""
import sys,os,re,numpy as np; from PIL import Image,ImageDraw; from scipy import ndimage as nd
A='/home/user/prd-atlas/out/tiles/wall/'; o=sys.argv[2]; B=240
if ',' in sys.argv[3] or '_' in sys.argv[3]: L=sys.argv[3].split(',')
else: a,b=int(sys.argv[3]),int(sys.argv[4]); L=sorted((m[1] for m in (re.match(r'cut_(\d+_\d+)\.jpg$',f) for f in os.listdir(A+'cut')) if m and a<=int(m[1].split('_')[0])<=b),key=lambda t:[int(q) for q in t.split('_')])
P=[]
for t in L:
    im=[Image.open(A+f'{d}/{p}_{t}.jpg').convert('RGB') for d,p in(('cut','cut'),('cut','cutn'),('base','base'))]
    g=(np.abs(np.asarray(im[0]).astype(int)-np.asarray(im[2]).astype(int)).max(2)>25)[:2048,:2048].reshape(128,16,128,16).sum((1,3))>30
    l,n=nd.label(nd.binary_dilation(g,iterations=2)); 
    for s in nd.find_objects(l):
        y,x=[(q.start+q.stop)*8 for q in s]; x=min(max(x,B//2),2048-B//2); y=min(max(y,B//2),2048-B//2); P.append((t,x,y,im[0].crop((x-B//2,y-B//2,x+B//2,y+B//2)),im[1].crop((x-B//2,y-B//2,x+B//2,y+B//2))))
    print(t,n,end='; ')
N=24; print(len(P),'openings')
for k in range(0,len(P),N):
    Q=P[k:k+N]; W=Image.new('RGB',(8*204,6*204) if len(Q)>16 else (8*204,((len(Q)+3)//4)*204))
    W=Image.new('RGB',(8*(B+3),((len(Q)+3)//4)*(B+3)))
    for i,(t,x,y,a,b) in enumerate(Q):
        for j,c in enumerate((a,b)): X,Y=((i%4)*2+j)*(B+3),i//4*(B+3); W.paste(c,(X,Y)); ImageDraw.Draw(W).text((X+2,Y+2),f'{t} {x} {y}',fill=(255,0,255))
    W.save(f'{o}{k//N}.png')
