import sys,json; sys.path.insert(0,sys.argv[1]); D=sys.argv[2]+'/'
from net import L; import numpy as np
from PIL import Image,ImageDraw
l=json.load(open(D+'lay_e.json')); P=np.array(l[sys.argv[3]]); s=1.75; H=841
im=Image.new('RGB',(int(1189*s),int(841*s)),'white'); d=ImageDraw.Draw(im); q=lambda i:(P[i][0]*s,(H-P[i][1])*s)
for u,v,ls,o in zip(l['U'],l['V'],l['lines'],l['off']):
    for k,x in enumerate(ls): d.line([q(u),q(v)],fill=L[x]['col'] if x in L else 'gray',width=4 if k==0 else 2)
    if o>.3: a,b=q(u),q(v); m=((a[0]+b[0])/2,(a[1]+b[1])/2); d.ellipse((m[0]-5,m[1]-5,m[0]+5,m[1]+5),outline='red',width=2)
for i in range(len(P)): x,y=q(i); d.ellipse((x-3,y-3,x+3,y+3),fill='white',outline='black')
im.save(D+'prev.png')
