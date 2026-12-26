import json,numpy as np
D=__import__('os').environ['V2_WORK']+'/data/'
l=json.load(open(D+'lay.json'));n=l['net'];P=np.array(l['P'])
def ix(line,st=None): return next(k for k,p in enumerate(n['paths']) if p['line']==line and st in(None,p['status']))
def put(line,nodes,full): k=ix(line); n['paths'][k]['nodes']=nodes; n['full'][k]=full
y=P[1402][1]
P[1502]=[1150,y]; P[1510]=[1163,y]; a=P[1152]; t=7.; P[1749]=a+[t,t]; P[1750]=[1150-(a[1]+t-y),a[1]+t]
put('XSH',[591,811,1402,1502,1510],[591,1745,1746,811,2151,1903,1904,1402,1905,1906,1502,1510])
put('SSH',[1384,778,811,1152,1502],[1384,1900,1899,778,1901,1902,811,2087,1747,1748,1152,1749,1750,1502])
P[1153]=[1120,P[1161][1]]; P[1512]=[1137,P[1161][1]]
k=ix('GST'); q=n['full'][k]; n['full'][k]=q[:q.index(1161)+1]+[1153,1512]; n['paths'][k]['nodes']=[1153 if i==1161 else i for i in n['paths'][k]['nodes']]
P[1598]=P[859]; e=P[856][1]; x=P[856][0]+8.7; P[1597]=[x,e]; P[852]=[x-11,e+11]; P[851]=[x-22,e+11]
l['P']=P.tolist(); json.dump(l,open(D+'lay.json','w'),ensure_ascii=False)
