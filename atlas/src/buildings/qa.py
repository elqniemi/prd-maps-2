"""Checks of the merged data: overlaps, floating items, slenderness, large single extrusions. usage: qa.py [list]"""
import sys,numpy as np,shapely,pyarrow.parquet as pq; A='/home/user/prd-atlas'; sys.path[:0]=[A+'/src/common']; from proj import ll2xy,xy2ll
D=A+'/data/derived/'; I=np.load(D+'bld_items.npy',mmap_mode='r');R=np.load(D+'bld_rings.npy',mmap_mode='r');V=np.load(D+'bld_verts.npy',mmap_mode='r');T=np.load(D+'bld_tiles.npy'); ID=pq.read_table(D+'bld_ids.parquet',columns=['name','h_source','oid']); 
CITY={'Hong Kong':(114.12,22.27,114.27,22.40),'Shenzhen':(113.86,22.50,114.15,22.60),'Guangzhou':(113.22,23.05,113.42,23.18),'Foshan':(113.05,22.97,113.18,23.08),'Dongguan':(113.70,22.97,113.82,23.06),'Macau-Zhuhai':(113.50,22.10,113.60,22.30)}
hs=ID['h_source'].to_pandas().astype(str).values
for c,(a,b,e,d) in CITY.items():
    x0,y0=map(float,ll2xy(a,b));x1,y1=map(float,ll2xy(e,d)); S=[]
    for j in range(int((y0+120000)//2000),int((y1+120000)//2000)+1): s=T[j,int((x0+150000)//2000),0]; f=T[j,int((x1+150000)//2000)].sum(); S.append(np.arange(s,f))
    k=np.concatenate(S); q=np.asarray(I[k]); rr=q['ring0'].astype('i8'); 
    G=np.array([shapely.Polygon(V[R[r][0]:R[r][0]+R[r][1]],[V[R[r+z][0]:R[r+z][0]+R[r+z][1]] for z in range(1,n)]) for r,n in zip(rr,q['nring'])],object); bad=~shapely.is_valid(G); G[bad]=shapely.make_valid(G[bad]); ar=shapely.area(G); tr=shapely.STRtree(G); i,j=tr.query(G,predicate='intersects'); m=i<j; i,j=i[m],j[m]; ia=shapely.area(shapely.intersection(G[i],G[j])); m=ia>2; i,j,ia=i[m],j[m],ia[m]
    fr=ia/np.minimum(ar[i],ar[j]); vo=np.minimum(q['h'][i],q['h'][j])-np.maximum(q['h0'][i],q['h0'][j]); w=(fr>0.6)&(vo>1); same=w&(ia/(ar[i]+ar[j]-ia)>0.7); nolm=(q['lm'][i]==0)&(q['lm'][j]==0); src=lambda z:hs[k[z]]
    print(f"\n{c}: items {len(k)} invalid {bad.sum()} | overlapping pairs {len(i)}, >60 % of the smaller and vertical overlap {int((w&nolm).sum())}, near-identical {int((same&nolm).sum())}"); u,n=np.unique([' + '.join(sorted((a_,b_))) for a_,b_ in zip(src(i[w&nolm]),src(j[w&nolm]))],return_counts=True); print('   ',dict(zip(u.tolist(),n.tolist())))
    fl=np.nonzero((q['h0']>1)&(q['lm']==0))[0]; sup=np.zeros(len(q)); a_=np.r_[i,j]; b_=np.r_[j,i]; ok=(q['h'][b_]>=q['h0'][a_]-2.5)&(q['h0'][b_]<q['h0'][a_]-0.5); np.add.at(sup,a_[ok],np.r_[ia,ia][ok]); F=fl[(sup[fl]<0.15*ar[fl])]; dh=q['h'][F]-q['h0'][F]; print('    raised items',len(fl),'without support below',len(F),'of these thin canopies (<3 m thick)',int((dh<3).sum()),'thick:',int((dh>=3).sum()), 'low h',int((q['h']<2.2).sum()),'h<=h0',int((q['h']<=q['h0']).sum()))
    sl=(q['h']-q['h0'])/np.sqrt(ar); z=np.nonzero((q['lm']==0)&(q['h']>12)&(q['h0']<1))[0]; z=z[np.argsort(-sl[z])[:200]]; u,n=np.unique(hs[k[z]],return_counts=True); print('    200 most slender: ratio',sl[z].min().round(1),'-',sl[z].max().round(1),dict(zip(u.tolist(),n.tolist())))
    big=(ar>2500)&(q['h']>50)&(q['lm']==0); has=np.zeros(len(q),bool); has[j[ia>50]]=True; has[i[ia>50]]=True; u,n=np.unique(hs[k[big&~has]],return_counts=True); print('    single extrusions >2500 m2 and >50 m',int((big&~has).sum()),dict(zip(u.tolist(),n.tolist())))
    if 'list' in sys.argv:
        for t,L in(('slender',z[:14]),('floating',F[dh>=3][:8]),('big',np.nonzero(big&~has)[0][np.argsort(-(ar*q['h'])[big&~has])][:14])):
            for p in L: lo,la=xy2ll((q['x0'][p]+q['x1'][p])/2,(q['y0'][p]+q['y1'][p])/2); print('     ',t,round(float(q['h'][p])),round(float(q['h0'][p])),round(ar[p]),hs[k[p]],ID['name'][int(k[p])].as_py(),round(float(lo),5),round(float(la),5))
