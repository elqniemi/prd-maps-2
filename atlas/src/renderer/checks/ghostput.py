"""ghostput.py KEY  arrow layers of merge/gh_KEY into out/tiles/city (base, bare), checks them, removes the copies; list in the scratchpad file arrow_KEY.json"""
import os,sys,shutil,json,filecmp
A='/home/user/prd-atlas/out/tiles/'; k=sys.argv[1]; F=[]; z=0
for d in('base','bare'):
    p=A+f'merge/gh_{k}/{d}/'
    for f in sorted(os.listdir(p)) if os.path.isdir(p) else []:
        if f.endswith('.png') and f.startswith(('ghost','bare')): q=A+f'city/{d}/{f}'; shutil.copyfile(p+f,q+'.tmp'); os.replace(q+'.tmp',q); assert filecmp.cmp(p+f,q,False); F.append(d+'/'+f); z+=os.path.getsize(q)
json.dump(F,open(f'/home/user/prd-atlas/data/tmp_renderer/arrow_{k}.json','w')); print(k,len(F),'files',z//10**6,'MB'); shutil.rmtree(A+f'merge/gh_{k}')
