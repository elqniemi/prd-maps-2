"""python3 madecmp.py SECTION : are the wall tiles in out/tiles the ones the stored files were drawn from? Compares size and check sum with the records in data/tmp_carto/made, for the cells of data/tmp_carto/need/wall.json.
"absent 0, differ 0" at the end: complete and right, joint.sh can run."""
import json,glob,os,zlib,re,collections,time,sys
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')); sec=sys.argv[1] if len(sys.argv) > 1 else sys.exit(__doc__); memo={}
def crc(f):
    if f not in memo:
        n=os.path.getsize(f)
        with open(f,'rb') as h: h.seek(max(0,n-65536)); memo[f]=(n,zlib.crc32(h.read()))
    return memo[f]
N=json.load(open('data/tmp_carto/need/wall.json'))['section'+sec]; C={'wall':set(N['wall'].split()),'wall_far':set(N['wall_far'].split())}; bad=collections.Counter(); ab=collections.Counter(); V=collections.defaultdict(set)
for j in sorted(glob.glob(f'data/tmp_carto/made/wall_*section{sec}*')):
    d=json.load(open(j)); st=collections.Counter()
    for f,n,m,c in d['files']:
        q=re.search(r'/(wall|wall_far)/.*_(\d+_\d+)(_w)?\.\w+$',f)
        if not q or q[2] not in C[q[1]]: continue
        if not os.path.exists(f): st['absent']+=1; ab[f]+=1; continue
        s=crc(f)==(n,c); st['same' if s else 'differs']+=1; V[f].add((n,c,time.strftime('%d-%H:%M',time.gmtime(m/1e9))))
        if not s: bad[f]+=1
    print(os.path.basename(j)[5:-24],os.path.basename(j)[-13:-9],dict(st))
print('absent',len(ab),list(ab)[:5]); print('differ',len(bad)); [print(f,k,sorted(V[f]),memo[f],time.strftime('%d-%H:%M',time.gmtime(os.path.getmtime(f)))) for f,k in list(bad.items())[:25]]
