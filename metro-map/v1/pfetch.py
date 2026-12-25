import sys,subprocess,threading,queue,time,collections
url,size,N=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])
C=32<<20
chunks=[(i,min(i+C,size)-1) for i in range(0,size,C)]
from concurrent.futures import ThreadPoolExecutor
import urllib.request,ssl
def get(r):
    for k in range(12):
        try:
            p=subprocess.run(['curl','-sSf','-m','300','-r','%d-%d'%r,url],capture_output=True)
            if p.returncode==0 and len(p.stdout)==r[1]-r[0]+1: return p.stdout
            sys.stderr.write('retry %s %s\n'%(r,p.stderr[:200])); 
        except Exception as e: sys.stderr.write(repr(e)+'\n')
        time.sleep(2*k+1)
    raise SystemExit('fail')
ex=ThreadPoolExecutor(N); dq=collections.deque(); it=iter(chunks); t=time.time(); done=0
for _ in range(N*2):
    r=next(it,None)
    if r: dq.append(ex.submit(get,r))
while dq:
    b=dq.popleft().result(); sys.stdout.buffer.write(b); done+=len(b)
    r=next(it,None)
    if r: dq.append(ex.submit(get,r))
    if (done//C)%30==0: sys.stderr.write('%.1fGB %.0fMB/s\n'%(done/1e9,done/1e6/(time.time()-t))); sys.stderr.flush()
