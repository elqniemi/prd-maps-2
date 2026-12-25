"""contact sheet: sheet.py out.jpg cols width img…  (file names below the pictures, for review only)"""
import sys,os
from PIL import Image,ImageDraw,ImageFont
o,c,w=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); F=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',max(12,w//38)); th=w//22
I=[(os.path.basename(p).rsplit('.',1)[0],Image.open(p).convert('RGB')) for p in sys.argv[4:]]; I=[(n,i.resize((w,round(i.height*w/i.width)),Image.LANCZOS)) for n,i in I]; R=[I[k:k+c] for k in range(0,len(I),c)]; hh=[max(i.height for _,i in r)+th for r in R]; S=Image.new('RGB',(c*w+(c+1)*8,sum(hh)+8),(246,246,244)); d=ImageDraw.Draw(S); y=8
for r,h in zip(R,hh):
    for k,(n,i) in enumerate(r): S.paste(i,(8+k*(w+8),y)); d.text((10+k*(w+8),y+i.height+1),n,fill=(40,40,40),font=F)
    y+=h
S.save(o,quality=90)
