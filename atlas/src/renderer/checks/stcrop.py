"""stcrop.py OUT.png PRODUCT DIR slug,slug,..  [zoom]   opening of each station cropped from the cut (else base) tiles of DIR, day and night, enlarged"""
import sys,json,os,math; from PIL import Image,ImageDraw
sys.path.insert(0,'/home/user/prd-atlas/src/renderer'); import cut_tiles as ct
A='/home/user/prd-atlas/'; o,p,D,S=sys.argv[1:5]; g=json.load(open(A+'src/carto/products/tiles.json'))['grids'][p]; m=g['m_per_px']; H,P=math.radians(12),math.radians(55); B=int(os.environ.get('B','400')); K=int(os.environ.get('K','4')); R=[]
for s in S.split(','):
    c=json.load(open(A+f'data/tmp_renderer/snap/mesh/{s}_cut.json')); q=ct.pts(c['lip'],[]); z=c.get('zmax',10)-8; z=c.get('ground_z',z); U=[x*math.cos(H)-y*math.sin(H) for x,y,*_ in q]; V=[(x*math.sin(H)+y*math.cos(H))*math.sin(P)+z*math.cos(P) for x,y,*_ in q]
    x0,x1=(min(U)+157286.4)/m,(max(U)+157286.4)/m; y0,y1=(104857.6-max(V))/m,(104857.6-min(V))/m; h=max(x1-x0,y1-y0)/2+12; cx,cy=(x0+x1)/2,(y0+y1)/2; W=[]
    for n in ('cut','cutn'):
        a=Image.new('RGB',(int(2*h),int(2*h)))
        for tc in range(int((cx-h)//2048),int((cx+h)//2048)+1):
            for tr in range(int((cy-h)//2048),int((cy+h)//2048)+1):
                f=[f for f in (f'{D}/{n}_{tc}_{tr}.jpg', f'{D}/../base/base{n[3:]}_{tc}_{tr}.jpg') if os.path.exists(f)]
                if f: a.paste(Image.open(f[0]).convert('RGB').crop((0,0,2048,2048)),(round(tc*2048-cx+h),round(tr*2048-cy+h)))
        W.append(a.resize((B,B),3 if B>2*h else 1))
    R.append((s,W))
I=Image.new('RGB',(K*(B+3),-(-2*len(R)//K)*(B+3))); d=ImageDraw.Draw(I)
for i,(s,W) in enumerate(R):
    for j,a in enumerate(W): k=2*i+j; I.paste(a,(k%K*(B+3),k//K*(B+3))); d.text((k%K*(B+3)+3,k//K*(B+3)+3),s,fill=(255,0,255))
I.save(o)
