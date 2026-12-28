"""place.py VIEW [suffix] [day,night]: moves finished pictures data/tmp_views/fin/VIEW_LIGHT<suffix>.png to out/views/final, writes the JPG (quality 95, 4:4:4) and prints the md5 of both."""
import os; A=os.path.abspath(os.path.dirname(__file__)+'/../../..')+'/'; KD=A+'data/tmp_views/check/'; os.makedirs(KD,exist_ok=True)
import sys,os,hashlib; from PIL import Image; Image.MAX_IMAGE_PIXELS=None
n=sys.argv[1]; x=sys.argv[2] if len(sys.argv)>2 else ''; ls=sys.argv[3].split(',') if len(sys.argv)>3 else ('day','night')
for l in ls:
    s=f'{A}data/tmp_views/fin/{n}_{l}{x}.png'; o=f'{A}out/views/final/{n}_{l}'; im=Image.open(s).convert('RGB'); assert im.width>=7680,im.size
    im.save(o+'.tmp.jpg',quality=95,subsampling=0); os.replace(s,o+'.png'); os.replace(o+'.tmp.jpg',o+'.jpg')
    for e in('png','jpg'): print(f'{n}_{l}.{e}',hashlib.md5(open(f'{o}.{e}','rb').read()).hexdigest(),os.path.getsize(f'{o}.{e}'))
