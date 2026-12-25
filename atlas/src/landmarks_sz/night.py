"""Night emission (SPEC v3): `e` = linear rgb per face, 1 = lit office window. Weekday 20:30 state, not the show. Windows stay procedural in the renderers.
Which buildings carry facade lighting is documented for the Futian axis (43 linked buildings); lines, levels and extents are q 2."""
import numpy as np
from kit import rgb, METAL
W3, W4, W5, W6 = (1, .62, .30), (1, .80, .58), (1, .93, .84), (.93, .96, 1); GOLD, RED = (1, .70, .28), (1, .06, .03)
def k(c, s): return tuple(np.array(c, float)*s)
# slug -> [(colour or None, z0, z1, material or None, min normal z, emission)]
R = {
 'sz_civic_center': [('d3dadd', 0, 99, None, -2, k(W3, .26)), ('dfe3e3', 0, 99, None, -2, k(W3, .30)), ('cfd6d9', 20, 99, None, -2, k(W4, .25)), ('d2301e', 30, 99, None, -2, (.34, .02, .012)), ('eac02a', 30, 99, None, -2, (.36, .23, .02))],
 'sz_pingan': [('cfd4d6', 0, 600, 2, -2, k(W6, .42)), ('dfe3e5', 590, 600, None, -2, k(W6, 2.5)), ('d9dcdd', 557, 600, None, -2, k(W6, 1.6)), ('e3e0d8', 60, 560, None, -2, k(W5, .16))],
 'sz_stock_exchange': [('8f989b', 35, 37, None, -2, k(W4, .8))], 'sz_convention_center': [('e4eae4', 45, 60, 2, -2, k(W4, .45))], 'sz_library_concert': [('d8a230', -1, 40, None, -2, k(GOLD, 1.2)), ('c6d2d2', 0, 45, 2, -2, k(W4, .8))],
 'sz_mocape': [('e4eaea', 5, 40, 2, -2, k(W4, .5))], 'sz_kk100': [('c5cdd1', 20, 400, None, -2, k(W5, .45)), ('c5cdd1', 400, 442, None, -2, k(W5, 1.5))], 'sz_diwang': [('f1f3f2', 325, 385, None, -2, k(W5, 1.5)), ('eef1ee', 20, 325, None, -2, k(W5, .4))],
 'sz_seg_plaza': [('cfd9dd', 277.9, 285, 2, -2, k(W6, 1.4)), ('e4e9ea', 278, 292, None, -2, k(W5, 1.))], 'sz_guomao': [(None, 142, 150, 0, -.5, k(W3, .8))], 'sz_cr_tower': [('dfe2e2', 24, 340, 2, -2, k(W4, .20)), ('dfe2e2', 340, 362, 2, -2, k(W4, 1.2)), ('e6e9e9', 355, 393, 2, -2, k(W4, 2.4))],
 'sz_one_shenzhen_bay': [(None, 330, 342, 2, -2, k(W3, 1.6))], 'sz_tencent_binhai': [('f2f4f3', 20, 200, 2, -2, k(W6, 1.1)), ('e4e4e4', 20, 250, 2, -2, k(W6, .18))], 'sz_spring_cocoon': [('f4f6f5', 10, 60, 2, -2, k(W4, .9))], 'sz_shenzhenbay_culture': [(None, 5, 40, 0, -2, k(W3, .28))],
 'sz_seaworld_cac': [(None, 20, 45, 0, -.5, k(W4, .3))], 'sz_bay_glory': [('eaf0ea', 8, 130, 2, -2, k(W6, 1.5)), ('dee4e4', 15, 121, 2, -2, (.5, .8, 1.4))], 'sz_bay_eye': [('f0eae4', 4, 20, None, -2, k(W3, .4))], 'sz_airport_t3': [(None, 10, 60, 1, .45, k(W4, .8))], 'sz_airport_sat': [(None, 8, 60, 1, .45, k(W4, .7))],
 'sz_airport_atc': [(None, 84, 92, 1, -2, k(W4, 1.6))], 'sz_hanking': [('d8d8d2', 60, 350, 2, -2, k(W5, .35))], 'sz_upperhills': [('eaf0f0', 278, 390, 2, -2, k(W5, .9))], 'sz_universiade': [(None, 0, 60, 1, -2, k(W6, .12))], 'sz_universiade_arena': [(None, 0, 60, 1, -2, k(W6, .6))], 'sz_universiade_pool': [(None, 0, 60, 1, -2, k(W6, .15))],
 'sz_baoan_stadium': [('eaf0ea', 45, 60, None, -2, k(W5, .2)), ('8aae78', 0, 40, None, -2, (.10, .2, .07))], 'sz_wow_eiffel': [('786654', 0, 110, None, -2, k(GOLD, .8))], 'sz_wutong_tower': [('dedede', 40, 140, None, -2, k(W5, .2))], 'sz_north_station': [(None, 20, 60, 1, .45, k(W5, .35))], 'sz_station': [(None, 8, 60, 1, .45, k(W5, .26))],
 'sz_luohu_port': [(None, 6, 60, 0, -.5, k(W4, .2))], 'sz_futian_port': [(None, 6, 60, 0, -.5, k(W4, .2))], 'sz_world': [(None, 6, 60, 1, .45, k(W5, .4))], 'dg_itc': [('f1f3f1', 380, 424, 2, -2, k(W5, 1.2)), ('e6ebeb', 40, 380, 2, -2, k(W5, .25))], 'dg_yulan': [('f2f1ec', 0, 55, 2, -2, k(W4, .45)), ('e9e7df', 40, 60, 0, -2, k(W4, .3))],
 'dg_basketball': [('d9762f', 5, 40, None, -2, (.62, .19, .03)), ('f2f3f0', 25, 40, 2, -2, k(W5, .6))], 'sz_cmb_hq': [('deded8', 290, 390, 2, -2, k(W4, .9))], 'sz_dabaihui': [('9cb4ba', 333, 376, None, -2, k(W5, .9))], 'sz_link_east_island': [('dfe2df', 0, 55, 2, -2, k(W5, .2)), ('eceeea', 0, 55, 2, -2, k(W5, .3))], 'hz_pagoda': [(None, 1, 38, 0, -2, k(W3, .35))],
 **{s: [(None, 45, 400, None, -2, k(W5, .3))] for s in ('sz_bay_bridge_hk', 'sz_bay_bridge_sz')}, **{s: [(None, 30, 60, 1, .45, k(W5, .3))] for s in ('dg_station', 'dg_humen_station', 'dg_south_station', 'hz_north_station', 'hz_south_station')}}
for s in ('dg_station', 'dg_humen_station', 'dg_south_station', 'dg_east_station', 'hz_north_station', 'hz_south_station'): R[s] = [(None, 12, 60, 1, .45, k(W5, .3))]
AXIS = 'great_china noble newworld anlian rongchao_a citic ccb kerry2 changfu_jinmao dinghe pingan_south jiangsu taiping guangdian exc_178 xiandai huanggang_center gemdale zhongzhou shangri_la cmb_tower cmb_sz_branch guosen press_tower avic honkwok pa_pcic energy_hq'.split()
CROWN = 'baoneng_center bay_smart_plaza bocom capital_plaza casc_a citymark cm_tower crland_hq donghai_a donghai_b excellence_houhai galaxy_twin gd_landmark huiyun hytera icbc kingkey_timemark lenovo_houhai metro_tower oct_tower one_excellence cr_qianhai shimao_qianhai uniway prince_bay szvc tianyin yuntou xincheng_cbd xinxi tencent_building baidu super_312 land_314 hongling_333'.split()
def geom(m, slug, h, sd):
    """LED strips and crown wash on models built with tw.tower"""
    b = slug[3:]; ax = b in AXIS; auto = slug.startswith('sz_t_'); on = ax or b in CROWN or (auto and sd % 100 < 22) or slug in ('dg_itc_t1', 'dg_itc_t3', 'dg_metro', 'dg_9a', 'dg_changan', 'hz_kaisa', 'hz_rongcan')
    if not on or h < 95: return
    r = np.random.default_rng(sd); w = [W4, W5, W5, W6][int(r.integers(4))]; kind = int(r.integers(3)) if ax else 2 if r.random() < .75 else 1
    for rf, H, zt, ex, crown in m.tw:
        if H < 95: continue
        if kind < 2: m.em = k(w, [2.4, 3.2][kind]); m.fins(rf, 18, zt, [8.4, 16.8][kind], .32, .16, '#e4e8e8', METAL, ex, minedge=7, cap=False)
        m.em = k(w, 1.6 if ax else 1.1); T = rf(H); m.ledge(T, H-.9, H-.35, .22, '#eceeec')
        if crown > 3: m.ledge(rf(zt), zt-.2, zt+.3, .2, '#eceeec')
    m.em = None
def faces(slug, v, f, c, m, e):
    """colour rules on finished arrays"""
    t = v[f]; n = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]); nz = n[:, 2]/np.maximum(np.linalg.norm(n, axis=1), 1e-9); z = t[:, :, 2].mean(1)
    for col, a, b, mt, up, em in R.get(slug, ()):
        q = (z >= a) & (z <= b) & (nz >= up)
        if col: q &= (np.abs(c.astype(int)-np.array([int(col[i:i+2], 16) for i in (0, 2, 4)])) <= 7).all(1)
        if mt is not None: q &= m == mt
        e[q] = em
        if mt == 0 and col is None and q.any():          # floodlit opaque walls keep a trace of their own colour; light does not reach the roofs
            cl = (c[q]/255.)**2.2; lum = cl@np.array([.2126, .7152, .0722]); e[q] = np.array(em)*np.clip((.4*cl+.6*lum[:, None])*1.7, 0, 1.3)*np.where(nz[q] > .5, .12, 1.)[:, None]
    return e
