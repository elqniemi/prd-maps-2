"""windfix.py [write]: size of wind turbines (pt_items class 9) and small ones into class 42. Works on the finished files of data/derived and data/staging_edge, in place of the rows (same order, same length), safe to repeat.
class 42 small wind turbine: pt_attr.sub 0 vertical axis on a roof, 1 horizontal axis on the ground; h = height above its foot, pt_attr.len = rotor diameter, q 2.
class 9: h = hub height, pt_attr.len = rotor diameter, q 2: estimates by site (sea or land) and tagged output; no height is mapped for any of them."""
import sys,json,os,numpy as np,pyarrow.parquet as pq,rasterio
A='/home/user/prd-atlas/'; sys.path.insert(0,A+'src/ground')
SMALL={6347592727:(10.,4.,1),6534842178:(10.,4.,1),   # parks in Diamond Hill and Lam Tin, built-up ground: no room for a full-size turbine
       }                                             # Town Island (Sai Kung) is found by position below: two 6 kW turbines of the island supply
TOWN=(114.355,22.325,114.372,22.337)
def main(write):
    from proj import xy2ll
    tags={}
    for r in ('data/raw/ground/','data/raw/ground/edge_W/','data/raw/ground/edge_S/'):
        p=A+r+'points.parquet'
        if not os.path.exists(p): continue
        T=pq.read_table(p,columns=['id','tags'])
        for i,t in zip(T['id'].to_pylist(),T['tags'].to_pylist()):
            if '"generator:source": "wind"' in t: tags[(i*2654435761)&0xffffffff]=(i,json.loads(t))
    L=rasterio.open(A+'data/derived/land_mask_10.tif')
    for d in ('data/derived/','data/staging_edge/'):
        I=np.load(A+d+'pt_items.npy'); Q=np.load(A+d+'pt_attr.npy'); w=np.nonzero(np.isin(I['cls'],(9,42,20)))[0]; w=w[[int(s) in tags for s in I['seed'][w]]]; lon,lat=xy2ll(I['x'][w],I['y'][w]); lm=np.array([a[0] for a in L.sample(np.c_[I['x'][w],I['y'][w]].astype(float))]); n={}
        for k,i in enumerate(w):
            o,t=tags.get(int(I['seed'][i]),(0,{})); mw=t.get('generator:output:electricity','')
            if o==8000330093: c,h,r,s=20,0.,0.,0   # tagged on a roof, but mapped on open ground 400 m from the row of houses it belongs to: not drawn
            elif t.get('generator:type')=='vertical_axis' or t.get('location') in ('roof','rooftop'): c,h,r,s=42,5.,2.4,0
            elif o in SMALL: c,(h,r,s)=42,SMALL[o]
            elif TOWN[0]<lon[k]<TOWN[2] and TOWN[1]<lat[k]<TOWN[3]: c,h,r,s=42,12.,5.6,1
            elif mw=='7 MW': c,h,r,s=9,110.,158.,0
            elif lm[k]!=1: c,h,r,s=9,100.,155.,0
            else: c,h,r,s=9,80.,100.,0
            I['cls'][i],I['h'][i]=c,h; Q['len'][i],Q['sub'][i],Q['q'][i]=r,s,2; n[(c,h,r,s)]=n.get((c,h,r,s),0)+1
        print(d,n)
        if write:
            for f,a in(('pt_items.npy',I),('pt_attr.npy',Q)): np.save(A+d+f+'.tmp.npy',a); os.replace(A+d+f+'.tmp.npy',A+d+f)
if __name__=='__main__': sys.path.insert(0,A+'src/common'); main('write' in sys.argv)
