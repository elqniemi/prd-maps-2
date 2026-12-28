"""writes docs/landmarks_gz.md (text below + model table from the index)"""
import json
A='/home/user/prd-atlas/'; J=json.load(open(A+'data/models/index_gz.json'))
T='''# landmarks-gz: Guangzhou, Foshan, Zhuhai, Zhongshan, Jiangmen, Zhaoqing, Qingyuan
Procedural 3D models of real buildings. Code `src/landmarks_gz`, output `data/models/<slug>.npz` + `data/models/index_gz.json`.

## Build
`nice python3 build.py [slug-regex ...] [-s sheet -c cols -w px]` builds models, updates the index and optionally writes `out/preview/gz_<sheet>.png`.
`one.py out.png W cols slug:az:elev ...` detail views (`-n` = night emission view). `mkdoc.py` rewrites this file.
| file | content |
|---|---|
| kit.py | mesh kit: prisms, facades with real projecting piers, roofs with plant rooms, shells, Chinese roofs, night emission (`lit`, `regrad`) |
| m_01 | Canton Tower and the super-talls of Zhujiang New Town |
| m_02 | civic buildings on the axis, Haixinsha, Tianhe and Olympic sports |
| m_03, m_08, m_09 | table-driven towers (Zhujiang New Town, Tianhe North, Pazhou, Huanshi Road, Foshan), Changdi river front, Ersha island |
| m_04 | historic buildings |
| m_05 | stations, airport, Canton Fair, port, Chimelong |
| m_06 | bridges |
| m_07 | Foshan, Zhuhai, Zhongshan, Jiangmen, Zhaoqing, Qingyuan |
| night.py | floodlighting rules |

## Index fields beyond the SPEC
- `zref`: `ground` = z 0 is local terrain; `msl` = z is metres above mean sea level (bridges).
- `kind`: `bridge` = never clears buildings below it. `tris`: triangle count. `auto`: legacy flag, unused; `id` is 0, buildings/set_lm.py assigns ids.
- `night`: palette and origin of the emission array `e`.

## Quality flag q
1 = position, outline and height mapped or published. 2 = outline mapped, height from floor count (4.2 m per office floor) or details estimated. 3 = main dimension estimated without source.

## Known inaccuracies
- University Town stadium: the mapped edge is a saw with teeth of 4 to 8 m; the model follows the smooth line through their middle (two crescents, enclosed area within 1 %). Pitch axis from the mapped pitch.
- Smooth halls (Zhaoqing, Asian Games Town, Jiangmen halls, Qingyuan gymnasium and natatorium): the outline is a curve through the mapped points, up to 2.5 m outside the straight mapped edges; roof shape is estimated, its crease over the middle line is rounded. Triangles stay within 0.15 m of that surface, apart from a few at sharp corners.
- Table-driven towers (m_03, m_08, m_09): outline and height are real, but facade grid, colour family, mechanical bands and crown shape are generic choices, not taken from drawings or photographs.
- Rooftop units, port cranes and stands are placed by rule.
- Unnamed towers carry neutral names (place + floors or height); names are not verified.
- Fins and mullions: spacing follows real order of magnitude; IFC, CTF and Canton Tower lattice counts follow published figures (30-column diagrid, 24 columns / 46 rings).
- Changdi front: floors mapped, storey heights and ornament simplified. Customs House height 31.85 m published.
- Xinghai Concert Hall: shell type published, orientation of its raised corners and height estimated.
- Poly Skyline Plaza: heights published (311 m, 198 m); crown frame simplified. Poly parcel 5 towers: 96 m published for two of the three.
- Bridges: girder, stays, hangers and piers follow height profile and centre line of the ground road layer (`deckz.profile`), top of the girder 0.25 m under the road ribbon. Deck levels: see below. Pylon tops do not move with the deck.
- Honghe Bridge: axis of the straightened ground ways; tallest pylon 168.5 m published, used for all four.
- Jinhai Bridge: road and railway on one deck at 30.2 m (tower 137 m minus 106.8 m above deck).
- Xinguang Bridge: rise 104 m / 56 m, clear spans 416 m / 171 m and truss depth published; springing at about 8 m derived from the published lifting height (85 m), so the crown is at 116 m (q 2). The deck cuts the arch at 0.29 of its height.
- Yajisha Bridge: rise 76.45 m published, springing 9 m estimated, crown 88 m; deck cuts the arch at 0.39 of its height. Mingzhu Bay Bridge: arch 109 m published, springing 11 m and distance between the decks (10.5 m) estimated.
- Haixin Bridge is a footbridge; its deck follows the foot ways of the ground layer (15 m at mid-span, estimated from a clearance of at least 10 m).
- Open roof screens and sloped crowns: floor 4.5 m below the top with cooling towers and ducts, schematic.
- Zhuhai Jinwan airport T1 (df409af8) is not modelled: the 2025 satellite mosaic shows its area apparently cleared, uncertain.
- Kaiping: 14 named diaolou of Zili village; Ruishi Lou could not be identified in the footprints.
- Night emission: Canton Tower lights are documented; all other extents and colours are assumptions.
- Generic floodlight (`night.py`, modes wash, roof, pylon; 107 models): lamp colour x linear surface colour (60 % mixed towards its luminance; amounts and lamp colour set after a check in the path tracer), falling to 45 % from the foot of each building part to its top (at most 15 m; pylons: whole height), roofs 12 % of the walls. Bridge pylons: only parts that rise above the deck, with the legs below them; piers and abutments dark. Mingzhu Bay Bridge: modest light on the red arch; integrated LED lighting is reported (search extract of regional.chinadaily.com.cn, page not opened), colour and strength are assumed. Zhuhai opera house keeps its brighter shells. One value per face, so a wall made of one tall rectangle is evenly lit.
- Night light from sources (`../common/nightdoc.py`, added 2026-12-26): Guangzhou Library, Xinghai Concert Hall, Museum of Art, Circle, Westin at the Canton Fair, Alibaba and Tencent in Pazhou. The table holds source, palette and rule for each building; a source gives the kind of light, the colour temperature, level and exact extent are estimates (q 2, marked est. in `night`). LED screens are shown as even white light, shows, signs and logos are left out. Sources were read as search extracts, not as full pages. Used by `build.py` after `night.py`. No described lighting was found for the Xiaomi, Trendy and GMB Chamber towers (the Pazhou programme does not name them), Global City Square, Star River Centre, Poly International Plaza, Shangri-La, GITIC and the television centre: these stay without facade light. Upper sides and small parts on roofs carry no facade light (exception: the curved disc of Guangzhou Circle). Roofs, fans and plant that glowed in the first version were corrected after a look at the rendered night tiles.
- Not modelled: Pazhou, Foshan (old) stations, planning exhibition centre, Panda hotel, Guangzhou girder bridges, Chongxi pagoda (no footprint), Humen fort.

## Pylon positions measured from Sentinel-2 (10 m, about +-10 m)
lon lat plus offset east/north in metres. They differ from data/derived/bridges.json where noted.
| bridge | pylons |
|---|---|
| Shenzhong | W 113.71809,22.55312; E 113.7334,22.55786 (bridges.json W 113.7179,22.56261 lies off the bridge) |
| Humen | W 113.6121,22.7950; E 113.6194,22.7992 |
| Nansha, Nizhou | W 113.5574,22.8847 (+6.5,+170); E 113.5735,22.8811 (+4,+230) |
| Nansha, Dasha | W 113.5138,22.8809 (-22,-2); E 113.5241,22.8863 (+4,-87) |
| Huangpu | N 113.4825,23.0795 (-26,+139); S 113.4765,23.0740 (-360,-759) and 113.4825,23.0795 (-402,-450) |
| Huangmaohai | 113.0909,22.0092 (-693,-215), (-9,+14), (+679,+239) |
| Gaolangang | 113.1213,22.0210 (-327,-157), (+316,+181) |

## Bridge deck levels
Deck level = highest navigable level (2.4 m at Guangzhou: Xinguang design level 7.4 m in the city datum) + navigation clearance + girder. The numbers come from search extracts of the named pages; the pages themselves could not be opened. "Set" is written to `src/ground/bridge_overrides.json` / `bridges_src.py`; where the approaches are short the road layer stays slightly lower (6 % ramps).
| bridge | model before m | road before m | set m | basis | q |
|---|---|---|---|---|---|
| Fulong Xijiang | 9 | 28.5 | 34 | 22 m clearance (class I West River), water level c. 8.5 m interpolated between estuary and Zhuhai-Zhaoqing railway bridge (11.52 m, Guangdong transport dept.); pylon 194.3 m (fsonline.com.cn) | 2 |
| Huangpu N | 23 | 56.6 | 65.7 | pylon 226.14 m, 160.45 m of it above deck; clearance 55 m x 280 m (Structurae) | 1 |
| Mingzhu Bay | 15 | 32.5 | 37 | 24 m clearance (Baidu Baike) below the lower deck, upper deck c. 10.5 m higher | 2 |
| Panyu | 15 | 39.3 | 39.5 | 34 m (Wikipedia zh) | 1 |
| Panzhong | 9 | 28.5 | 28.5 | 22 m assumed (24 m at the railway bridge downstream) | 2 |
| Xinguang | 9 | 40.5 | 40 | 34 m x 210 m (cces.net.cn, cnbridge.cn) | 1 |
| Yajisha | 11 | 39.2 | 39.5 | 34 m x 137 m (cnbridge.cn) | 1 |
| Hedong | 21 | 26.8 | 39.5 | 34 m (press, encyclopaedia) | 1 |
| Honghe | 25 | 34.5 | 38 | 32 m x 420 m (MSA chart correction 2026-08-0231) | 1 |
| Liede | 9 | 17 | 16 | 10 m (summary of the design drawings, co188.com); 14.35 m in Baidu Baike is a pier height | 2 |
| Haiyin | 9 | 13.8 | 14 | 8.7 m (Wikipedia yue), girder 3.0 m (published) | 1 |
| Jiefang | 9 | 10.8 | 12.6 | 8.7 m (cruise operator page) | 2 |
| Dongping | 15 | 12.9 | 25.5 | > 18 m x 180 m (Wikipedia zh), water level c. 4.7 m (4.19 m at Wudou Bridge) | 1 |
| Haizhu | 9 | 10.1 | road layer | no clearance found | 2 |
| Haixin (foot) | 15 | 9.3 | 15 | >= 10 m (Baidu Baike) | 2 |
| Friendship, Macau | 31 | 13.3 | 34 | 30 m above the highest tide (Macau Official Gazette 2022/50) | 1 |
| Macau Bridge | 33 | 24.3 | 36 | 30 m above 2.344 m, structures below 53 m (dsop.gov.mo monitoring report) | 1 |
| Nobre de Carvalho | 31 | 24.5 | 35 | highest point 35 m (dsop.gov.mo) | 1 |
| Sai Van | 36.8 | 36 | 36 | 28 m above the highest tide (gazette), double-deck girder | 1 |
| Tsing Ma, Kap Shui Mun, Ting Kau, Stonecutters | mesh | 70, 56, 70, 80 | mesh | official LandsD 3D map mesh, mid-span 75.9, 57.5, 71.5, 86.2 m | 0 |

Wikipedia gives 37 m for the highest point of Friendship Bridge, another page 30 m; not used. Navigation openings of the three Macau bridges and the Sai Van pylons were read from Sentinel-2 (pylons 22.17614 and 22.17470 N, the old model stood 450 m too far south).

### Check: model deck against road layer
`bridgecheck.py`; median (2 % ... 98 %) of road height minus model deck in metres, every 8 m. Aim 0 to 0.35. Service lanes inside double-deck girders are left out (profile samples: 6.2 m below). The Shiziyang bridge is under construction and has no deck to compare.

Rail (`rail_phys`, which is what gets drawn) runs 6.0 to 6.4 m below the road deck on the three double-deck bridges, inside the girder.

Not within the aim:
- Axis: Kap Shui Mun road about 3 m beside the middle of the surveyed deck (outer edge up to 1.4 m over the deck edge), Ting Kau about 2.3 m (inside the deck). The mapped road lines and the official mesh disagree; not moved.
- Haixin is curved, so the axis measure does not apply. Stonecutters: at 1276 to 1300 m east of mid-span the mesh has only a lower surface, so the comparison there shows 20 m; the road itself runs through at 67 to 69 m. The road profile faults next to Stonecutters (dip on the Tsing Yi side), Kap Shui Mun (single drop at 627 m) and Ting Kau (step at 575 m) are corrected in the ground layer (`src/ground/gradefix.py`).
- Sai Van, Hong Kong part of Shenzhen Bay and Kap Shui Mun leave the 0.35 m band locally near the ends (up to about 0.7 m), Ting Kau up to 1.8 m. Tsing Ma: axis within 0.3 m in the median, up to 2 m in places.
@CHECK@
## Sources
- Footprints, names, heights, floors: [Overture Maps](https://overturemaps.org) buildings, parts, infrastructure, places (OpenStreetMap contributors, ODbL; places CDLA-Permissive).
- Roof colours, pylon positions: Copernicus Sentinel-2, quarterly mosaics on [Source Cooperative](https://source.coop).
- Heights and design: [CTBUH](https://www.skyscrapercenter.com), [Structurae](https://structurae.net), [SOM, Poly Skyline Plaza](https://www.som.com/projects/poly_skyline_plaza), [Maigoo, Customs House](https://www.maigoo.com/citiao/140157.html), [Skyscraperpage](https://skyscraperpage.com/b201935), [Archiposition](https://www.archiposition.com), [gz.gov.cn](https://www.gz.gov.cn), [thepaper.cn](https://www.thepaper.cn), [ycwb.com](https://news.ycwb.com). Per model see `sources` in the index.
- Canton Tower lighting: compoundsemiconductor.net article 87684, news.ycwb.com 53788477 (passed on by module lumen, not opened here).

## Blocked hosts
| host | wanted | URL |
|---|---|---|
| structurae.net | Huangpu Bridge data sheet | https://structurae.net/en/structures/huangpu-bridge |
| td.gd.gov.cn | Modaomen bridge clearance notice 2024/32 | https://td.gd.gov.cn/attachment/0/559/559281/4490527.pdf |
| ptmc.tongji.edu.cn | Yajisha Bridge design paper | https://ptmc.tongji.edu.cn/yyljs/article/pdf/200006003 |
| regional.chinadaily.com.cn | Mingzhu Bay Bridge lighting | https://regional.chinadaily.com.cn/guangzhou/nansha/2025-12/01/c_1144519.htm |
| en.wikipedia.org | building articles | https://en.wikipedia.org/wiki/List_of_tallest_buildings_in_Guangzhou |
| www.wikiwand.com | Poly Pazhou tower data | https://www.wikiwand.com/en/articles/Poly_Pazhou |

## Models
| slug | name | height m | q | tris | source of dimensions |
|---|---|---|---|---|---|
'''
R=json.load(open(A+'data/raw/landmarks_gz/bridgecheck.json')); f=lambda v:'-' if not v else '%+.2f (%+.2f ... %+.2f)'%tuple(v)
T=T.replace('@CHECK@','| bridge | model deck | road | road - deck, main span | whole model | rail - deck | axis median / 90 % |\n|---|---|---|---|---|---|---|\n'+''.join(f"| {r['name']} | {r.get('model_z','-')} | {r.get('road_z','-')} | {f(r.get('road_main'))} | {f(r.get('road_all'))} | {f(r.get('rail_main') or r.get('rail_all'))} | {'-' if 'axis' not in r else '%+.1f / %.1f'%tuple(r['axis'])} |\n" for r in R))
T+=''.join(f"| {d['slug']} | {d['zh']} / {d['en']} | {d['height_m']} | {d['q']} | {d['tris']} | {d['sources'].replace('|','/')} |\n" for d in J)
open(A+'docs/landmarks_gz.md','w').write(T); print(len(J))
