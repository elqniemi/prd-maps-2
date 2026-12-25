import sys,json; sys.path.insert(0,sys.argv[1])
from net import L; from geo import *
from PIL import Image,ImageDraw
n=json.load(open(sys.argv[2]+'/net.json')); z=np.load(sys.argv[2]+'/ras.npz')
im=np.full((H,W,3),247,'uint8'); im[z['urban']>0]=(228,222,214); im[(z['water']>0)|(z['land']==0)]=(200,225,235)
im=Image.fromarray(im); d=ImageDraw.Draw(im)
p=lambda i:((n['nodes'][i]['x']-X0)/RES,(Y1-n['nodes'][i]['y'])/RES)
for q in n['paths']:
    c=L[q['line']]['col']; pts=[p(i) for i in q['nodes']]
    d.line(pts,fill=c,width={'O':6,'U':4,'P':2}[q['status']])
for i in range(len(n['nodes'])): x,y=p(i); d.ellipse((x-3,y-3,x+3,y+3),fill='white',outline='black')
im.crop((350,150,2650,2150)).save(sys.argv[2]+'/geo.png')
