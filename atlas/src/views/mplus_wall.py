"""mplus_wall.py: picture on the light wall of the M+ tower, one file for views and maps.
data/tex/hk_m_plus_wall.png  lit content only (sRGB, 5 cm a pixel, left edge = west end, first row = top, seen from the harbour)
data/tex/hk_m_plus_wall.json place on the model hk_m_plus (model coordinates), brightness of white, spacing of the tubes
Word mark: drawn as polygons after the lettering in the official model texture (heavy M, lower arm of the plus cut by a slanted gap). Louvre spacing: measured in the same texture.
Content "letters on three colour areas" as the museum describes it; colours and the run of the areas are the parameters below."""
import json,os,numpy as np
from PIL import Image,ImageDraw
A=os.path.abspath(os.path.dirname(__file__)+'/../..')+'/'; OUT=A+'data/tex/hk_m_plus_wall'
W,H=110.69,65.80                      # metres
P0,P1,TOP=[-52.46,-40.90,29.39],[57.93,-32.87,29.39],95.19
COLS=[(226,92,74),(238,190,92),(58,128,186)]   # three areas from left to right, sRGB (provisional)
AT=[.34,.66]; SOFT=.10; SLANT=.12     # borders in shares of the width, softness, lean of the borders over the height
BACK=.55                              # brightness of the areas against white letters (linear)
MARK=36.; NITS=32.                    # height of the M in metres; brightness of white at night, cd/m2 (assumption)
PITCH=.561                            # rows of tubes, metres
M=[(0,0),(.284,0),(.284,.51),(.462,0),(.692,0),(.870,.51),(.870,0),(1.154,0),(1.154,1),(.752,1),(.577,.485),(.402,1),(0,1)]
PLUS=[(1.318,.397),(2.194,.397),(2.194,.647),(1.890,.647),(1.890,.950),(1.614,.950),(1.614,.647),(1.318,.647)]
FOOT=[(1.614,.104),(1.890,.104),(1.890,.364),(1.862,.364),(1.614,.226)]
s2l=lambda c: np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4); l2s=lambda c: np.where(c<=.0031308,c*12.92,1.055*np.maximum(c,0)**(1/2.4)-.055)
def picture(px=.05,ss=4):
    w,h=round(W/px),round(H/px); im=Image.new('L',(w*ss,h*ss),0); d=ImageDraw.Draw(im); k=MARK/px*ss; x0=(w*ss-2.194*k)/2; y0=(h*ss+k)/2
    for p in(M,PLUS,FOOT): d.polygon([(x0+x*k,y0-y*k) for x,y in p],fill=255)
    m=np.asarray(im.resize((w,h),Image.BOX)).astype(float)[...,None]/255; y,x=np.mgrid[0:h,0:w]; x=(x+.5)/w+((y+.5)/h-.5)*SLANT; c=s2l(np.array(COLS)/255.); t=lambda a: (lambda q: q*q*(3-2*q))(np.clip((x-a)/SOFT/2+.5,0,1))[...,None]
    b=c[0]+(c[1]-c[0])*t(AT[0]); b=b+(c[2]-b)*t(AT[1]); return np.clip(l2s(b*BACK*(1-m)+m)*255+.5,0,255).astype('u1')
if __name__=='__main__':
    os.makedirs(A+'data/tex',exist_ok=True); Image.fromarray(picture()).save(OUT+'.png',optimize=True)
    json.dump(dict(p0=P0,p1=P1,top=TOP,nits=NITS,pitch=PITCH,q=1,cols=COLS),open(OUT+'.json','w')); print(Image.open(OUT+'.png').size)
