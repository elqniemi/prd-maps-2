"""mosaic.py OUT.png DIR PREFIX C0 C1 R0 R1 [px]   tiles side by side as on the page"""
import sys,os; from PIL import Image,ImageDraw
o,D,p=sys.argv[1:4]; c0,c1,r0,r1=map(int,sys.argv[4:8]); z=int(sys.argv[8]) if len(sys.argv)>8 else 200; W=Image.new('RGB',((c1-c0+1)*z,(r1-r0+1)*z),(255,0,255)); d=ImageDraw.Draw(W); n=0
for c in range(c0,c1+1):
    for r in range(r0,r1+1):
        f=f'{D}/{p}_{c}_{r}.jpg'
        if os.path.exists(f):
            im=Image.open(f); im.draft('RGB',(z*2,z*2)); W.paste(im.convert('RGB').resize((z,z),1),((c-c0)*z,(r-r0)*z)); n+=1
        d.text(((c-c0)*z+2,(r-r0)*z+2),f'{c}_{r}',fill=(200,0,0))
W.save(o); print(n)
