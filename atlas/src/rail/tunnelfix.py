"""planned and unfinished lines in Hong Kong: a viaduct that lies inside the hillside becomes a tunnel, from where the ground closes above the rail to where it opens.
Only where the ground stands more than 3 m above the rail on both tracks of the line. Heights and positions stay. Usage: tunnelfix.py <in dir> <out dir>; report -> data/raw/rail/tunnelfix.json"""
import sys,json
import numpy as np
from scipy.spatial import cKDTree
R='/home/user/prd-atlas/data/raw/rail/'; HK=(12750,-84390,76680,-36150); DEEP,OPEN,NEAR=3.,.5,40.
def main(I,O):
    J=json.load(open(I+'/rail.json')); N=('rail_verts.npy','rail_vattr.npy','rail_phys.npy','rail_phys_attr.npy'); V,A,PV,PA=[np.load(I+'/'+f) for f in N]; rep=[]
    for name,L,B,T in(('phys',J['phys'],PV,PA),('tracks',J['tracks'],V,A)):
        C=[(i,o,o['lines'] if name=='phys' else [o['line']]) for i,o in enumerate(L) if o['status']!='O' and (name=='tracks' or o['lines']) and o['nv']>2]; run=[]
        for i,o,ln in C:
            X=B[o['v0']:o['v0']+o['nv']].astype(float); t=T[o['v0']:o['v0']+o['nv'],0]; d=X[:,3]-X[:,2]; m=(d[1:]+d[:-1])/2; el=np.isin(t[:-1],(2,4)); inn=(X[:-1,0]>HK[0])&(X[:-1,0]<HK[2])&(X[:-1,1]>HK[1])&(X[:-1,1]<HK[3])
            for a,b in np.flatnonzero(np.diff(np.r_[0,(el&inn&(m>OPEN)).astype(int),0])).reshape(-1,2):
                if m[a:b].max()>DEEP: run.append(dict(i=i,o=o,ln=ln,a=int(a),b=int(b),X=X,m=m,t=t))
        for r in run:
            deep=lambda q:q['X'][q['a']:q['b']][q['m'][q['a']:q['b']]>DEEP][:,:2]; two=any(q is not r and q['i']!=r['i'] and set(q['ln'])&set(r['ln']) and cKDTree(deep(q)).query(deep(r))[0].min()<NEAR for q in run)
            X,a,b=r['X'],r['a'],r['b']; s=np.r_[0,np.cumsum(np.hypot(*np.diff(X[:,:2],axis=0).T))]; g=np.diff(X[max(a-3,0):b+4,2])/np.maximum(np.diff(s[max(a-3,0):b+4]),1)
            if two: T[r['o']['v0']+a:r['o']['v0']+b,0]=1
            rep.append(dict(set=name,id=r['i'],line=r['ln'],done=bool(two),frm=X[a,:2].round().tolist(),to=X[b,:2].round().tolist(),length=round(float(s[b]-s[a])),deepest=round(float(r['m'][a:b].max()),1),max_grad=round(float(np.abs(g).max()),3),joins=[bool(a>0 and r['t'][a-1]==1),bool(b<len(r['t'])-1 and r['t'][b]==1)],change=[r['o']['v0']+a,r['o']['v0']+b]))
    for f,B in zip(N,(V,A,PV,PA)): np.save(O+'/'+f,B)
    if O!=I: json.dump(J,open(O+'/rail.json','w'),ensure_ascii=False,separators=(',',':'))
    json.dump(rep,open(R+'tunnelfix.json','w'),indent=1)
    for r in rep: print(r)
if __name__=='__main__': main(*sys.argv[1:3])
