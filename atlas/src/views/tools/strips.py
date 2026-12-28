"""strips.py PICTURE y0 y1 [gain]: rows y0..y1 of a finished picture at 100 %, cut into four fields below each other -> data/tmp_views/check/strips.png (7680 px picture: 1920 px wide). Look at the whole height in steps of 500."""
import os; A=os.path.abspath(os.path.dirname(__file__)+'/../../..')+'/'; KD=A+'data/tmp_views/check/'; os.makedirs(KD,exist_ok=True)
import sys; from PIL import Image; Image.MAX_IMAGE_PIXELS=None
F,a,b,g=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),float(sys.argv[4]) if len(sys.argv)>4 else 1
f=Image.open(F).convert('RGB').crop((0,a,Image.open(F).width,b)); w=f.width//4; o=Image.new('RGB',(w,(b-a)*4+12))
for i in range(4): o.paste(f.crop((i*w,0,i*w+w,b-a)),(0,i*(b-a+4)))
o=o.point(lambda v:min(255,int(v*g))) if g!=1 else o; o.save(KD+'strips.png')
