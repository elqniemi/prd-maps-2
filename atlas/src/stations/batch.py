"""unattended, resumable batch of the Hong Kong plates: every station in its own process, a few (GROUP) one after the other inside a machine slot. A plate counts as done when its PNG has the full width and is newer than the start stamp.
usage: batch.py [--set hk|cn] [--stage plate|day|night]  (plate = day and night from one scene build) [--n N] [--list]"""
import sys, os, json, glob, subprocess, time, struct
A = '/home/user/prd-atlas/'; OUT = A+'out/stations/'; D = A+'data/stations/'; STAMP = D+'plates_since'
LATE = D+'plates_last'                                               # slugs drawn last
FIRST = 'central admiralty tsim-sha-tsui mong-kok prince-edward yau-ma-tei causeway-bay kowloon hong-kong north-point quarry-bay hung-hom tai-wai diamond-hill ho-man-tin'.split()      # interchanges first
def order():
    R = []; LN = json.load(open(D+'lines_hk.json'))
    for p in glob.glob(D+'mesh/*_cut.json'):
        j = json.load(open(p)); s = j['slug']
        if j['ground_ref'] != 'dem_hk5': continue
        n = len(LN.get(s, [1])); R.append((0 if n > 1 else 1, -n if n > 1 else 0, j['floor_z'] if j['floor_z'] is not None else 50, s))
    R.sort(); L = [r[-1] for r in R]; big = {r[-1] for r in R if r[0] == 0}; late = open(LATE).read().split() if os.path.exists(LATE) else []; L = [s for s in FIRST if s in L]+[s for s in L if s not in FIRST]
    return [s for s in L if s not in late]+[s for s in L if s in late], big
# mainland stations with mapped platforms: a mixed first dozen for the contact sheet, then the rest
CN = '''tiyu-xilu guangzhou gongyuanqian kecun canton-tower guangzhounan jiahewanggang futian-checkpoint kuiqi-road zumiao civic-center-dongguan haizhu-square
zhujiang-new-town guangzhoudong xilang higher-education-mega-center-south panyu-square tianhe-coach-terminal changgang tanwei chen-clan-academy yantang xicun ouzhuang yuancun yuzhu dashadong luogang nanzhou cultural-park suyuan lijiao
chebeinan dongshankou hanxi-changlong wanshengwei fangcun shuixi-subway caihong-bridge huangcun huangsha sun-yat-sen-memorial-hall shibi wuyangcun jiangtai-road datang south-china-normal-university gaozeng airport-north haibang chebei
zhongshanba xichang keyun-lu longdong yufengwei shenjing wufeng xinshixu martyrs-park jiangnanxi nanyou dongping wanhua guicheng beijiao-park'''.split()                                          # foshan-west and shunde-college: map only, too little mapped around them for a plate
GROUP = 6
RULE = set('kuiqi-road zumiao civic-center-dongguan dongping wanhua guicheng beijiao-park foshan-west shunde-college'.split())      # built by rule_station.py
def width(p):
    try: return struct.unpack('>I', open(p, 'rb').read(24)[16:20])[0]
    except Exception: return 0
def hits(s):
    try: h = json.load(open(D+f'check/{s}.json')); return {k: h[k] for k in ('overlap', 'page', 'exits', 'platforms', 'mapped_only', 'holes', 'floors', 'walls') if h.get(k)} or 'clean'
    except Exception as e: return repr(e)
if __name__ == '__main__':
    a = sys.argv[1:]; st = a[a.index('--stage')+1] if '--stage' in a else 'plate'; x = '_night' if st == 'night' else ''; cn = 'cn' in a[a.index('--set')+1:][:1] if '--set' in a else False; L, big = (CN, set()) if cn else order(); n = int(a[a.index('--n')+1]) if '--n' in a else len(L)
    if not os.path.exists(STAMP): open(STAMP, 'w').write(time.ctime())
    t0 = os.path.getmtime(STAMP); kept = lambda p: not os.path.exists(p+'.png') and os.path.exists(p+'.pdf') and os.path.getmtime(p+'.pdf') > t0      # Hong Kong: checked pages are kept as PDF only; to redraw one, touch -d @1 its PDF
    ok = lambda s, x: kept(OUT+s+x) or width(OUT+s+x+'.png') >= (7900 if s in big else 5950) and os.path.getmtime(OUT+s+x+'.png') > t0; both = lambda s: st == 'plate'; done = lambda s: ok(s, x) and (not both(s) or ok(s, '_night'))
    if '--list' in a: print(len(L), 'done', [s for s in L if done(s)], 'open', [s+('*' if s in big else '') for s in L if not done(s)]); sys.exit()
    opn = lambda: [s for s in L[:n] if not done(s) and tries.get(s, 0) < 2]; tries = {}
    def hold():                                                        # data/stations/plates_hold present: start no further plate
        while os.path.exists(D+'plates_hold'): time.sleep(10)
    if '--inner' in a:                                                 # one group inside a machine slot
        for s in a[a.index('--inner')+1].split(','):
            if os.path.exists(D+'plates_hold'): break                  # frees the machine slot
            t = time.time(); r = subprocess.run(['python3', A+'src/stations/make.py', '--set', 'rule' if s in RULE else 'osm' if cn or s == 'hong-kong-west-kowloon' else 'hk', '--only', s, '--stage', {'plate': 'json,plate,night', 'day': 'json,plate', 'night': 'night'}[st], '--width', str(7150 if s in big else 5450)], cwd=A, capture_output=True, text=True)
            print(s, 'ok '+r.stdout.strip()[-260:] if done(s) else 'OPEN '+(r.stdout+r.stderr)[-600:], f'{time.time()-t:.0f}s', width(OUT+s+x+'.png'), hits(s+x), hits(s+'_night') if both(s) else '', flush=True)
        sys.exit()
    while opn():
        hold()
        if not cn: L = order()[0]                                      # the late list may have grown
        g = opn()[:GROUP]                                           # a few stations per machine slot, then others can come in between
        for s in g: tries[s] = tries.get(s, 0)+1
        subprocess.run(['bash', A+'src/common/slot.sh', 'python3', A+'src/stations/batch.py', '--set', 'cn' if cn else 'hk', '--stage', st, '--inner', ','.join(g)], cwd=A, env={**os.environ, 'SLOT_MEM': '3000'})
        if os.path.exists(D+'plates_hold'): tries.clear()
    print('BATCH_DONE', flush=True)
