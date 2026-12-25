"""download queue for the landmark models (2 polite workers). grab.py [slug-regex]"""
import json, sys, re, threading, queue, os, time, traceback
import fetch3d
R = fetch3d.R; ICON = {'B344541627001063A0', 'B345521825901063A0', 'B344751569101063A0', 'B082451282201063A0', 'B358761603301063A0', 'B368021805701063A0', 'B346021841701063A0', 'B346291850501063A0', 'B347441822901063A0', 'B350821573201063A0'}
def main():
    rx = re.compile(sys.argv[1] if len(sys.argv) > 1 else '.'); sel = json.load(open(R+'select.json')); seen = {}; jobs = {}
    for s, L in sel.items():
        for sh, i, n in L:
            if i in seen or i == 'B343251611802063A0': continue
            seen[i] = s
            if rx.search(s) and ('--force' in sys.argv or not os.path.exists(f'/home/user/prd-atlas/data/models/{s}.npz')): jobs.setdefault((s, sh), []).append((i, n))
    first = 'exchange_square city_hall mandarin chater aia_central boa_tower far_east admiralty great_eagle china_resources sun_hung_kai champion government_towers three_pacific entertainment star_house tsing_ma ting_kau stonecutters kap_shui west_kowloon m_plus palace_museum xiqu union_square harbour_city coliseum kai_tak langham big_buddha chi_lin wong_tai_sin nina hku_main peak_galleria stadium happy_valley'.split()
    rk = lambda s: next((k for k, w in enumerate(first) if w in s), 99); jobs = dict(sorted(jobs.items(), key=lambda t: rk(t[0][0])))
    q = queue.Queue()
    for k, v in jobs.items(): q.put((k, v))
    def work():
        while True:
            try: (s, sh), v = q.get_nowait()
            except queue.Empty: return
            for i, n in v:
                try:
                    if n > 40e6 and i not in ICON:         # giant podium atlases: geometry + texture pages up to 20 MB
                        M = fetch3d.models('ind', sh); keep = []; c = 0
                        for m in sorted(M[i], key=lambda m: m[2]):
                            if not m[0].lower().endswith(('jpg', 'png')) or m[2] < 5e5 or c+m[2] < 20e6: keep.append(m); c += m[2]
                        fm = fetch3d.models; fetch3d.models = lambda a, b, fm=fm, i=i, keep=keep: {**fm(a, b), i: keep}
                        try: fetch3d.get('ind', sh, [i])
                        finally: fetch3d.models = fm
                    else: fetch3d.get('ind', sh, [i])
                except Exception as e: print('FAIL', s, i, type(e).__name__, str(e)[:80], flush=True)
            print('done', s, sh, flush=True)
    T = [threading.Thread(target=work) for _ in range(int(os.environ.get('GRABN', 1)))]; [t.start() for t in T]; [t.join() for t in T]
main()
