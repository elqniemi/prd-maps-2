"""quick crop of a layout json: pv.py file x y w h(mm, y down) scale out"""
import json,sys,numpy as np
from PIL import Image,ImageDraw,ImageFont
from net import L
f,x0,y0,w,h,s,o=sys.argv[1],*map(float,sys.argv[2:7]),sys.argv[7]
l=json.load(open(f));P=np.array(l['P']);n=l['net'];R=n['real'];N=n['nodes']; q=lambda i:((P[i][0]-x0)*s,(841-P[i][1]-y0)*s)
im=Image.new('RGB',(int(w*s),int(h*s)),'white');d=ImageDraw.Draw(im);ft=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc',11,index=2)
for u,v,ls,off in zip(l['U'],l['V'],l['lines'],l['off']):
    a,b=np.array(q(u)),np.array(q(v)); t=b-a; m=np.hypot(*t); k=np.array([-t[1],t[0]])/max(m,1e-6)
    for j,x in enumerate(ls):
        e=k*(j-(len(ls)-1)/2)*3; d.line([tuple(a+e),tuple(b+e)],fill=L[x]['col'] if x in L else '#999',width=3)
    if off>.35: c=(a+b)/2; d.ellipse((c[0]-6,c[1]-6,c[0]+6,c[1]+6),outline='red',width=2)
us={i for p in n['paths'] for i in p['nodes']}
for i in us:
    x,y=q(i)
    if -20<x<w*s+20 and -20<y<h*s+20: d.ellipse((x-3,y-3,x+3,y+3),fill='white',outline='black'); d.text((x+4,y-13),N[i]['zh'],fill='black',font=ft)
im.save(o)
