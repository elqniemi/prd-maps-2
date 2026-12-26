import json,numpy as np
S=__import__('os').environ['V2_WORK']+'/'
l=json.load(open(S+'we/lay.json'));P=np.array(l['P']);n=l['net'];N=n['nodes'];R=n['real']
us=np.unique(np.r_[l['U'],l['V']]); q=P[us]
s=min((1163-20)/(q[:,0].max()-q[:,0].min()),1.05); P=(P-[q[:,0].min(),q[:,1].max()])*s+[20,841-18]
ix={}
for p in n['paths']:
    for i in p['nodes']: ix[p['line'],N[i]['zh']]=i
T=lambda a,b:ix[a,b]
def bends(line,a,b):
    for p,f in zip(n['paths'],n['full']):
        if p['line']==line and a in f and b in f:
            i,j=sorted((f.index(a),f.index(b))); return f[i+1:j]
K,F,NCg,W,KF,KH=T('TCL','荔景'),T('TWL','美孚'),T('TCL','南昌'),T('TML','荃灣西'),T('TWL','葵芳'),T('TWL','葵興'); KS=T('TML','錦上路'); TW=T('TWL','大窩口')
for a in(K,F,NCg,W,KS,KF,KH,TW): print(N[a]['zh'],P[a].round(1))
b1=bends('TCL',K,NCg);b2=bends('TWL',K,KF);print('bends',b1,b2,bends('TWL',F,K))
ky=P[K,1]; dy=6.
for b in b1: P[b]=[P[K,0]+ky-P[NCg,1],P[NCg,1]]
for b in b2: P[b]=[P[K,0],ky+dy]
P[W,1]=(ky+dy+P[KS,1])/2
y=ky+dy; x=P[F,0]+8.5; P[KF]=[x,y]; P[KH]=[P[KH,0],y+(P[KH,0]-x)]; print('kwai',P[KF],P[KH],P[TW])
if P[TW,1]<P[KH,1]+6: P[TW,1]=P[KH,1]+6
X_,Au=T('XRL','香港西九龍'),T('TML','柯士甸'); j=T('TML','尖東'); d=7.5
print('wk',P[X_],P[Au],P[NCg],P[j]); P[X_,1]+=d; P[Au]+=[-d,d]
l['P']=P.tolist(); json.dump(l,open(S+'data/lay.json','w'),ensure_ascii=False); print(P[us].min(0),P[us].max(0))
