"""two palettes for one drawing: render.py writes '@name' tokens and day colours, paint() turns them into the day or the night edition"""
import re
from net import L
DAY={'ink':'#1F2A33','case':'#fff','hol':'#fff','dot':'#fff','halo':'#fff','cell':'#fff','wave':'#fff','page':'#fff','card':'#FCFBF7','ohsr':'#3C4650'}
NIGHT={'ink':'#F1F4F6','case':'#10161C','hol':'#10161C','dot':'#fff','halo':'#10161C','cell':'#3B454F','wave':'#2F5168','page':'#0A0E12','card':'#151C23','ohsr':'#C3CCD3'}
# surfaces and lettering, day -> night
MAP={'#C9E1EA':'#0C1A27','#F6F3EC':'#1B2127','#D9E4CE':'#17281F','#F1D6CB':'#2E2524','#F3E2BF':'#2D2A1F','#E4D8E8':'#2A2530','#EFD2D8':'#2F242A','#DDDCEC':'#252735','#F1D9CB':'#2D2622','#E6DCEB':'#2B2630','#EFE0CC':'#2C2821','#EAD9CF':'#2A2422','#EFDCC2':'#2C271E','#F4DDC0':'#30291E',
 '#B4D3DF':'#22405A','#B9A79A':'#7A6D62','#8C979F':'#76828C','#7C878F':'#8E9AA4','#6A747C':'#A6B1BA','#4A555E':'#C6CFD6','#7C858C':'#8F9BA5','#3C4650':'#A9B5BF','#5E93A8':'#6B9DB9','#6FA1B4':'#5C8CA8','#8FAE86':'#557A5B','#5F7F58':'#86AC88','#6F8E68':'#73967A','#4C6A86':'#86ABCC','#8E7866':'#D0BDAB','#8A7A6C':'#A3978B','#5C6770':'#A3AFB9'}
def lin(c): return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
def gam(c): return 12.92*c if c<=.0031308 else 1.055*c**(1/2.4)-.055
def oklab(h):
    r,g,b=[lin(int(h[j:j+2],16)/255) for j in(1,3,5)]
    l,m,s=[max(q,0)**(1/3) for q in(.4122214708*r+.5363325363*g+.0514459929*b,.2119034982*r+.6806995451*g+.1073969566*b,.0883024619*r+.2817188376*g+.6299787005*b)]
    return .2104542553*l+.7936177850*m-.0040720468*s,1.9779984951*l-2.4285922050*m+.4505937099*s,.0259040371*l+.7827717662*m-.8086757660*s
def rgb(L_,a,b):
    l,m,s=[q**3 for q in(L_+.3963377774*a+.2158037573*b,L_-.1055613458*a-.0638541728*b,L_-.0894841775*a-1.2914855480*b)]
    return 4.0767416621*l-3.3077115913*m+.2309699292*s,-1.2684380046*l+2.6097574011*m-.3413193965*s,-.0041960863*l-.7034186147*m+1.7076147010*s
def lift(h,lo=.56):
    """same hue, light enough for a dark ground; the darkest colours keep their order"""
    L_,a,b=oklab(h)
    if L_>=lo+.02: return h
    n=lo-.075+(L_-.25)*(.095/(lo+.02-.25)); k=1.12
    while k>.1:
        c=rgb(n,a*k,b*k)
        if min(c)>=-.002 and max(c)<=1.002: break
        k-=.04
    return '#'+''.join(f'{round(gam(min(max(q,0),1))*255):02X}' for q in c)
LINE={v['col']:lift(v['col']) for v in L.values() if v['cls']!='hsr'}
def dark(h): r,g,b=[int(h[j:j+2],16) for j in(1,3,5)]; return .299*r+.587*g+.114*b>165
def tone(h):
    """badge lettering token for a badge of colour h: dark or white, for either edition"""
    return f"@b{int(dark(h))}{int(dark(LINE.get(h,MAP.get(h,h))))}"
def paint(s,night=False):
    T=NIGHT if night else DAY
    if night: s=re.sub(r'#[0-9A-F]{6}(?![0-9A-Fa-f])',lambda m:LINE.get(m[0]) or MAP.get(m[0],m[0]),s)
    s=re.sub(r'@b([01])([01])',lambda m:'#1F2A33' if m[2 if night else 1]=='1' else '#fff',s)
    return re.sub(r'@(ink|case|hol|dot|halo|cell|wave|page|card|ohsr)\b',lambda m:T[m[1]],s)
