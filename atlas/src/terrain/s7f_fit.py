"""Trains debias.pkl (GLO-30 minus Hong Kong ground) and prints the 3 km block cross-validation. Run with OMP_NUM_THREADS=2."""
from s7e_debias import *
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
K=np.load(RAW+'/hk30truth.npz'); g=K['g']; r0,c0=map(int,K['rc']); h,w=g.shape; P=60; a,b=max(0,c0-P),min(W,c0+w+P); F,c,fw,X=features(r0-P,r0+h+P,a,b); I=np.s_[P:P+h,c0-a:c0-a+w]; F,c,fw=F[I],c[I],fw[I]; X={k:v[I] for k,v in X.items()}; k=np.isfinite(g)&~fw; y=c-g; print(k.sum(),'cells; bias pct',np.percentile(y[k],[5,50,95]))
k&=np.abs(y)<80
yy,xx=np.mgrid[:h,:w]; blk=((yy//100)*7+(xx//100)*3)%5                                    # 3 km blocks
E=np.full(g.shape,np.nan,'f4'); kw=dict(loss='absolute_error',max_iter=160,learning_rate=.1,max_leaf_nodes=31,min_samples_leaf=200,l2_regularization=5.)
rs=np.random.default_rng(0)
for f in range(5):
    tr=np.nonzero((k&(blk!=f)).ravel())[0]; city=(F[...,3].ravel()[tr]>.05); tr=np.r_[tr[city],rs.choice(tr[~city],min((~city).sum(),120000),False)]; m=HGB(**kw).fit(F.reshape(-1,F.shape[-1])[tr],y.ravel()[tr]); te=np.nonzero((k&(blk==f)).ravel())[0]; E.ravel()[te]=m.predict(F.reshape(-1,F.shape[-1])[te])
res=E-y  # + : ground too low
z=c-E; e=z-g
q=lambda m,e:'n%7d p5 %5.1f p25 %5.1f med %5.1f p75 %5.1f p95 %5.1f'%(m.sum(),*np.percentile(e[m],[5,25,50,75,95]))
sl=F[...,20]; fb=F[...,3]
np.savez(RAW+'/cv.npz',z=z,g=g,c=c,fb=fb)
for lo,hi in((.02,.1),(.1,.2),(.2,.3),(.3,.4),(.4,.6),(.6,1)):
    m=k&(fb>=lo)&(fb<hi)&(g<30)&(X['rel']<20)
    if m.sum()>50: print('flat city roof %.2f-%.2f'%(lo,hi)); print('   raw ',q(m,c-g)); print('   rule',q(m,X['e2']-g)); print('   ML  ',q(m,e))
for lo,hi in((0,1),(1,4),(4,8),(8,12),(12,25)):
    m=k&(fb<.02)&(F[...,0]>=lo)&(F[...,0]<hi); print('open/forest canopy',lo,hi); print('   raw ',q(m,c-g)); print('   ML  ',q(m,e))
tr=np.nonzero(k.ravel())[0]; city=(F[...,3].ravel()[tr]>.05); tr=np.r_[tr[city],rs.choice(tr[~city],min((~city).sum(),120000),False)]; m=HGB(**kw).fit(F.reshape(-1,F.shape[-1])[tr],y.ravel()[tr]); pickle.dump(m,open(RAW+'/debias.pkl','wb'))
