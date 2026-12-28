"""cutview.py OUT.png DIR=t,t,.. ... : openings of a merge dir (day|night), crop at the place that differs from the base (merge base first, then city)"""
import sys,os,re,numpy as np; from PIL import Image,ImageDraw
A='/home/user/prd-atlas/out/tiles/'; Q=[]
for k in sys.argv[2:]:
    k,_,l=k.partition('='); N=A+f'merge/{k}/cut/'
    for t in (l.split(',') if l else sorted(re.match(r'cut_(.*)\.jpg',f)[1] for f in os.listdir(N) if re.match(r'cut_\d+_\d+\.jpg$',f))): Q.append((k,t))
K=int(os.environ.get('K','4')); Z=1640//K; W=Image.new('RGB',(1640,((len(Q)+K//2-1)//(K//2))*Z)); ONLY=os.environ.get('ONLY')
for i,(k,t) in enumerate(Q):
    N=A+f'merge/{k}/cut/'; o=None; c=[Image.open(N+f'{p}_{t}.jpg').convert('RGB') for p in('cut','cutn')]; f=next((b+f'base_{t}.jpg' for b in (A+f'merge/{k}/base/',A+'city/base/') if os.path.exists(b+f'base_{t}.jpg')),None); h,cx,cy=1024,1024,1024
    if f:
        g=(np.abs(np.asarray(c[0]).astype(int)-np.asarray(Image.open(f).convert('RGB')).astype(int)).max(2)>14)[:2048,:2048].reshape(64,32,64,32).sum((1,3)); ys,xs=np.where(g>40)
        if len(xs): o=[int(v) for v in(xs.min()*32,ys.min()*32,xs.max()*32+32,ys.max()*32+32)]; h=min(max(o[2]-o[0],o[3]-o[1],300)//2,1024); cx=min(max((o[0]+o[2])//2,h),2048-h); cy=min(max((o[1]+o[3])//2,h),2048-h)
    print(k,t,o)
    for j,im in enumerate(c): X,Y=((i%(K//2))*2+j)*Z,i//(K//2)*Z; W.paste(im.crop((cx-h,cy-h,cx+h,cy+h)).resize((Z-3,Z-3),1),(X,Y)); ImageDraw.Draw(W).text((X+3,Y+3),t,fill=(255,0,255))
W.save(sys.argv[1])
