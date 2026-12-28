"""grand_lisboa.py: finer copy of the Grand Lisboa for the perspective views (data/derived/views_models/mo_grand_lisboa.npz). The map keeps its own model (data/models), same shape and same light.
Tower and podium are clad mostly in glass with a gold coating (published descriptions: skyscrapercenter.com, archello.com, read as search summary). So petals and dome become gold-toned mirrored glass
instead of bare metal, divided into panes. Size of the panes, the exact tone and the small differences between panes are our own choice (q 3)."""
import os,numpy as np
A=os.path.abspath(os.path.dirname(__file__)+'/../..')+'/'; S='mo_grand_lisboa.npz'
GOLD=np.array([232,178,84.]); JOINT=(74,54,24); MIR=14
def main():
    z=np.load(A+'data/models/'+S); f,c,m,e=z['f'],z['c'].astype(float),z['m'],z['e'].astype('f4'); t=z['v'][f].astype(float); zc=t.mean(1)[:,2]; rng=np.random.default_rng(5); T,C,M,E=[],[],[],[]
    def put(t_,c_,m_,e_): T.append(t_); C.append(np.broadcast_to(np.asarray(c_,float),(len(t_),3))); M.append(np.full(len(t_),m_)); E.append(np.broadcast_to(e_,(len(t_),3)))
    edge=(np.abs(c-np.array([255,225,154])).max(1)<2)|(np.abs(c-np.array([255,231,173])).max(1)<2); leaf=(m==2)&(zc>100)&~edge; dome=(m==1)&(zc<54)&((np.abs(c[:,:1]-np.array([79,96.5,141,169,201,215,233,243])).min(1)<1.1))&(np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)>2)
    g=dome&False; x0=t[dome].reshape(-1,3)[:,:2]; dome&=~((np.abs(c-np.array([138,106,52])).max(1)<2)|(np.abs(c-np.array([224,176,74])).max(1)<2)); back=leaf&(np.abs(c[:,None]-np.array([(151,116,40),(126,88,23),(125,85,23)])).max(2)<1.1).any(1); keep=~(leaf|dome); leaf&=~back; put(t[keep],0,0,e[keep]); C[-1]=c[keep]; M[-1]=np.where((np.abs(c[keep]-np.array([224,176,74])).max(1)<2)&(m[keep]==1),MIR,m[keep])     # bands between the storeys: the same coated glass
    # petals: pairs of triangles that share an edge form a field of 2.5 x 9 m; panes of about 1.3 x 1.9 m
    i=np.nonzero(leaf)[0]; key={}; done=set(); q=[]
    rd=lambda p:tuple(np.round(p,3))
    for a in i:
        P=[rd(p) for p in t[a]]
        for u in range(3): key.setdefault((frozenset((P[u],P[(u+1)%3])),tuple(np.round(c[a]))),[]).append((a,(u+2)%3))
    for a in i:
        if a in done: continue
        P=t[a]
        if a+1<len(leaf) and leaf[a+1] and a+1 not in done and rd(t[a+1][0])==rd(P[0]) and rd(t[a+1][1])==rd(P[2]) and (c[a]==c[a+1]).all(): done|={a,a+1}; q.append((np.array([P[0],P[1],P[2],t[a+1][2]]),a)); continue     # the map model writes each field as two triangles in a row
        l=[np.linalg.norm(P[(u+1)%3]-P[u]) for u in range(3)]; u=int(np.argmax(l)); n0=np.cross(P[1]-P[0],P[2]-P[0]); b=None
        for b_,o_ in key[(frozenset((rd(P[u]),rd(P[(u+1)%3]))),tuple(np.round(c[a])))]:
            if b_!=a and b_ not in done and np.cross(t[b_][1]-t[b_][0],t[b_][2]-t[b_][0])@n0>0: b=(b_,o_); break
        done.add(a)
        if b is None: put(t[a:a+1],GOLD*.9,MIR,e[a]); continue
        done.add(b[0]); q.append((np.array([P[u],t[b[0]][b[1]],P[(u+1)%3],P[(u+2)%3]]),a))
    np_=0;     # the back of a petal in the map model is the same field moved down by 0.5 m, which cuts through the steep front: left out here, panes stand on both sides of the front field
    both=np.ones(len(leaf),bool); both[np.abs(c-np.array([181,127,34])).max(1)<2]=False
    for Q,a in q:
        l1=np.linalg.norm(Q[1]-Q[0])+np.linalg.norm(Q[2]-Q[3]); l2=np.linalg.norm(Q[3]-Q[0])+np.linalg.norm(Q[2]-Q[1]); n=np.cross(Q[2]-Q[0],Q[3]-Q[1]); n/=max(np.linalg.norm(n),1e-9)
        if min(l1,l2)<.8: put(np.array([Q[[0,1,2]],Q[[0,2,3]]]),JOINT,0,e[a]*.3); continue      # the narrow rim
        v3=abs((Q[1]-Q[0])[2])>abs((Q[3]-Q[0])[2]); n1,n2=[max(1,round(l/2/(1.9 if up else 1.3))) for l,up in((l1,v3),(l2,not v3))]; g1,g2=.05*2/max(l1,.1),.05*2/max(l2,.1)
        for x in range(n1):
            for y in range(n2):
                B=lambda s_,r_:(Q[0]*(1-s_)+Q[1]*s_)*(1-r_)+(Q[3]*(1-s_)+Q[2]*s_)*r_
                p=np.array([B(x/n1,y/n2),B((x+1)/n1,y/n2),B((x+1)/n1,(y+1)/n2),B(x/n1,(y+1)/n2)]); put(np.array([p[[0,1,2]],p[[0,2,3]]]),JOINT,0,e[a]*.3)      # frame behind the pane; the petal is one thin sheet, so both faces share this surface
                u0,u1,w0,w1=x/n1+g1,(x+1)/n1-g1,y/n2+g2,(y+1)/n2-g2
                if u1<=u0 or w1<=w0: continue
                B=lambda s_,r_:(Q[0]*(1-s_)+Q[1]*s_)*(1-r_)+(Q[3]*(1-s_)+Q[2]*s_)*r_
                for sg in((1,-1) if both[a] else (1,)):
                    p=np.array([B(u0,w0),B(u1,w0),B(u1,w1),B(u0,w1)])+n*.06*sg; p+=n*rng.normal(0,.006,4)[:,None]; o_=[[0,1,2],[0,2,3]] if sg>0 else [[2,1,0],[3,2,0]]; put(np.array([p[k_] for k_ in o_]),np.clip(GOLD*rng.uniform(.93,1.05),0,255),MIR,e[a]); np_+=1
    # dome: triangular panes in one gold tone instead of seven random ones
    for a in np.nonzero(dome)[0]:
        P=t[a]; n=np.cross(P[1]-P[0],P[2]-P[0]); n/=np.linalg.norm(n); o=P.mean(0); r=2*np.linalg.norm(np.cross(P[1]-P[0],P[2]-P[0]))/2/sum(np.linalg.norm(P[u]-P[u-1]) for u in range(3)); put(P[None],JOINT,0,0*e[a]); put((o+(P-o)*(1-.07/max(r,.2))+n*.05)[None],np.clip(GOLD*rng.uniform(.88,1.04),0,255),MIR,e[a])
    T=np.concatenate(T).astype('f4'); v,iv=np.unique(T.reshape(-1,3),axis=0,return_inverse=True); o=A+'data/derived/views_models/'+S; np.savez_compressed(o+'.tmp.npz',v=v,f=iv.ravel().reshape(-1,3).astype(z['f'].dtype if len(v)<2**31 else 'i8'),c=np.concatenate(C).round().astype('u1'),m=np.concatenate(M).astype('u1'),e=np.concatenate(E).astype(z['e'].dtype)); os.replace(o+'.tmp.npz',o)
    print('petal fields',len(q),'panes',np_,'dome panes',int(dome.sum()),'triangles',len(T))
if __name__=='__main__': main()
