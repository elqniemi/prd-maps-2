"""per landmark options for lsd_build: H[slug] = dict(kw=convert options, skip=ids, post=function)
glass: curtain walls that mirror their surroundings in the photographs get their own glass tint back (large-scale colour only, joints stay)"""
G = dict(hk_icc='#9db7c4', hk_boc_tower='#8296a6', hk_the_center='#5f8a98', hk_the_henderson='#6f7f8f', hk_1ifc='#a9b7c0', hk_2ifc='#b6bfc6', hk_cheung_kong_center='#8c98a2', hk_cheung_kong_center_ii='#7f8a94',
         hk_lippo_centre='#6d8fa0', hk_four_seasons='#9fb0ba', hk_citic_tower='#8aa0ad', hk_one_island_east='#9fb4c0', hk_two_taikoo_place='#93a9b8', hk_one_peking='#8fb0bd', hk_masterpiece='#a3b2bd', hk_nina_tower='#8fa9b8', hk_k11_atelier='#8d9ba6', hk_lee_garden_one='#8fa8a8', hk_hysan_place='#a9b2b2', hk_langham_place='#93a9b4', hk_sun_hung_kai_centre='#8b9196', hk_admiralty_centre='#8a93a3', hk_aia_central='#6f94a8', hk_great_eagle_harbour='#7f8794', hk_tamar_cgo='#8fa2a8', hk_union_square=None)
H = {k: dict(kw=dict(glass=v, fsig=6., gs=.92)) for k, v in G.items() if v}
import cables, numpy as np
for k_, f_ in (('hk_tsing_ma_bridge', cables.tsing_ma), ('hk_kap_shui_mun_bridge', cables.kap_shui_mun), ('hk_ting_kau_bridge', cables.ting_kau), ('hk_stonecutters_bridge', cables.stonecutters)): H.setdefault(k_, {})['post'] = f_
def buddha(d, o, z):
    q = d['c'].astype(float); k = d['ti'] < 0; q[k] = np.clip(q[k]*[1.42, 1.38, 1.30], 0, 255); return dict(d, c=q.astype(d['c'].dtype))   # bronze: the photographs show it in shade
H['hk_big_buddha'] = dict(post=buddha)
