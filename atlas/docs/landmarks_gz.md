# landmarks-gz: Guangzhou, Foshan, Zhuhai, Zhongshan, Jiangmen, Zhaoqing, Qingyuan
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
- Night emission: Canton Tower lights are documented; all other extents and colours are assumptions. This includes the lit crowns of the towers (IFC, Leatop, International Finance Place, GT Land and others): no source was found for them. They stay warm or neutral white, without colours or moving effects.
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
| bridge | model deck | road | road - deck, main span | whole model | rail - deck | axis median / 90 % |
|---|---|---|---|---|---|---|
| 东平大桥 | 25.2 | 25.5 | +0.25 (+0.25 ... +0.28) | +0.26 (+0.25 ... +0.36) | - | +0.0 / 0.5 |
| 富龙西江特大桥 | 33.7 | 34.0 | +0.25 (+0.25 ... +0.27) | +0.25 (+0.15 ... +0.29) | - | -0.0 / 0.0 |
| 海心桥 | 14.4 | 14.7 | +0.22 (+0.22 ... +0.25) | +0.22 (+0.22 ... +0.28) | - | - |
| 海印大桥 | 13.7 | 14.0 | +0.26 (+0.25 ... +0.27) | +0.26 (+0.23 ... +0.29) | - | -0.1 / 0.1 |
| 海珠桥 | 9.6 | 9.8 | +0.26 (+0.10 ... +0.43) | +0.32 (+0.05 ... +0.45) | - | -0.0 / 0.0 |
| 鹤洞大桥 | 39.2 | 39.5 | +0.25 (+0.25 ... +0.30) | +0.26 (+0.21 ... +0.32) | - | +0.2 / 0.3 |
| 黄埔大桥（北汊斜拉桥） | 65.4 | 65.7 | +0.25 (+0.25 ... +0.27) | +0.25 (+0.20 ... +0.29) | - | +0.0 / 0.0 |
| 黄埔大桥（南汊悬索桥） | 65.8 | 66.0 | +0.25 (+0.25 ... +0.26) | +0.25 (+0.20 ... +0.28) | - | +0.0 / 0.1 |
| 虎门大桥 | 65.8 | 66.0 | +0.25 (+0.25 ... +0.25) | +0.25 (+0.22 ... +0.32) | - | -0.0 / 0.1 |
| 解放大桥 | 12.1 | 12.4 | +0.27 (+0.26 ... +0.28) | +0.27 (+0.22 ... +0.31) | - | -0.1 / 0.1 |
| 猎德大桥 | 15.7 | 16.0 | +0.25 (+0.25 ... +0.26) | +0.25 (+0.17 ... +0.34) | - | +0.3 / 0.3 |
| 明珠湾大桥 | 36.7 | 37.0 | +0.25 (+0.25 ... +0.27) | +0.25 (-0.49 ... +0.27) | - | +0.0 / 0.0 |
| 南沙大桥·坭洲水道桥 | 67.8 | 68.0 | +0.25 (+0.25 ... +0.26) | +0.25 (+0.21 ... +0.29) | - | -0.0 / 0.0 |
| 南沙大桥·大沙水道桥 | 56.8 | 57.0 | +0.25 (+0.25 ... +0.26) | +0.25 (+0.23 ... +0.28) | - | -0.0 / 0.0 |
| 番禺大桥 | 39.2 | 39.5 | +0.25 (+0.25 ... +0.27) | +0.25 (+0.22 ... +0.29) | - | +0.0 / 0.0 |
| 番中大桥 | 28.2 | 28.5 | +0.25 (+0.25 ... +0.27) | +0.25 (+0.23 ... +0.29) | - | +0.0 / 0.0 |
| 新光大桥 | 39.7 | 40.0 | +0.25 (+0.25 ... +0.27) | +0.25 (+0.22 ... +0.29) | - | +0.0 / 0.0 |
| 丫髻沙大桥 | 39.2 | 39.5 | +0.25 (+0.25 ... +0.27) | +0.25 (+0.25 ... +0.29) | - | +0.0 / 0.0 |
| 黄茅海大桥 | 65.8 | 66.0 | +0.25 (+0.25 ... +0.26) | +0.25 (+0.23 ... +0.28) | - | +0.0 / 0.2 |
| 高栏港大桥 | 69.8 | 70.0 | +0.25 (+0.25 ... +0.26) | +0.25 (+0.23 ... +0.28) | - | +0.1 / 0.2 |
| 洪鹤大桥 | 37.8 | 38.0 | +0.25 (+0.25 ... +0.25) | +0.25 (+0.23 ... +0.30) | - | +0.0 / 0.0 |
| 港珠澳大桥·江海直达船航道桥 | 29.7 | 30.0 | +0.25 (+0.25 ... +0.26) | +0.25 (+0.22 ... +0.29) | - | +0.6 / 0.6 |
| 港珠澳大桥·九洲航道桥 | 43.7 | 44.0 | +0.25 (+0.25 ... +0.27) | +0.25 (+0.22 ... +0.30) | - | -0.0 / 0.1 |
| 港珠澳大桥·青州航道桥 | 45.7 | 46.0 | +0.25 (+0.25 ... +0.26) | +0.25 (+0.23 ... +0.28) | - | +0.1 / 0.1 |
| 金海大桥 | 30.0 | 30.2 | +0.25 (+0.24 ... +0.25) | +0.25 (+0.22 ... +0.27) | +0.22 (+0.21 ... +0.26) | -0.0 / 0.2 |
| 深中大桥（伶仃洋大桥） | 88.8 | 89.0 | +0.25 (+0.25 ... +0.26) | +0.25 (+0.22 ... +0.29) | - | +0.1 / 0.1 |
| 中山大桥（深中通道） | 61.7 | 62.0 | +0.25 (+0.25 ... +0.27) | +0.25 (+0.23 ... +0.29) | - | -0.1 / 0.3 |
| 汲水門大橋 | 57.2 | 57.0 | +0.14 (-0.09 ... +0.38) | +0.16 (-0.28 ... +0.51) | -6.22 (-6.40 ... -6.01) | -3.1 / 3.3 |
| 昂船洲大橋 | 84.1 | 84.2 | +0.15 (-0.03 ... +0.29) | +0.15 (-0.35 ... +20.80) | - | +0.4 / 0.8 |
| 汀九橋 | 71.7 | 71.9 | +0.15 (-0.03 ... +0.35) | +0.14 (-1.77 ... +0.44) | - | +2.3 / 2.5 |
| 青馬大橋 | 73.6 | 73.9 | +0.15 (+0.06 ... +0.23) | +0.15 (+0.05 ... +0.24) | -6.05 (-6.30 ... -6.00) | -0.2 / 2.0 |
| 友誼大橋 | 33.7 | 33.9 | +0.25 (+0.25 ... +0.26) | +0.25 (+0.19 ... +0.33) | - | -0.0 / 0.1 |
| 澳門大橋 | 35.7 | 36.0 | +0.25 (+0.25 ... +0.26) | +0.25 (+0.18 ... +0.45) | - | +0.0 / 0.0 |
| 嘉樂庇總督大橋 | 24.5 | 24.7 | +0.21 (+0.18 ... +0.22) | +0.22 (+0.09 ... +0.34) | - | +0.0 / 0.0 |
| 西灣大橋 | 35.7 | 36.0 | +0.25 (+0.23 ... +0.26) | +0.25 (+0.01 ... +0.51) | -6.37 (-6.39 ... -6.32) | -0.0 / 0.0 |
| 狮子洋大桥主塔（在建） | - | - | - | - | - | - |
| 深圳湾公路大桥·香港段主塔 | 41.7 | 42.0 | +0.30 (+0.30 ... +0.30) | +0.30 (-0.39 ... +0.30) | - | +0.1 / 0.1 |
| 深圳湾公路大桥·深圳段主塔 | 41.7 | 42.0 | +0.29 (+0.16 ... +0.30) | +0.29 (-0.31 ... +0.30) | - | +0.0 / 1.1 |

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
| fs_arena | 佛山国际体育文化演艺中心 / Foshan International Sports and Cultural Arena | 41.3 | 2 | 1086 | OSM footprint; 2019 arena, woven shell facade, white roof; height estimated 38 m |
| fs_century_lotus | 世纪莲体育场 / Century Lotus Stadium | 50.0 | 1 | 4346 | position and 310 m roof diameter from Sentinel-2 mosaic and GMP data; pleated membrane roof, height 50 m estimated |
| fs_century_lotus_pool | 世纪莲体育中心游泳跳水馆 / Century Lotus Natatorium | 31.6 | 2 | 2146 | plan 205x78 m read from Sentinel-2 mosaic; membrane roof, height estimated |
| fs_chancheng_196 | 佛山196米大厦 / Foshan 196 m tower | 196.2 | 1 | 7364 | OSM footprint; 196.2 m, 38 F (OSM) |
| fs_cm_land_1 | 招商置地中心1座 / China Merchants Land Center 1 | 192.0 | 1 | 8416 | OSM footprint; 192 m, 42 F (OSM; skyscraperpage) |
| fs_cm_land_3 | 招商置地中心3座 / China Merchants Land Center 3 | 120.0 | 1 | 4562 | OSM footprint; 120 m, 27 F (OSM) |
| fs_dongping_bridge | 东平大桥 / Dongping Bridge | 66.0 | 1 | 2308 | pylon positions from Sentinel-2 10 m mosaic (Copernicus) ; 2006, 95.5+300+95.5 m three-rib steel arch, red; rise estimated |
| fs_fulong_xijiang_bridge | 富龙西江特大桥 / Fulong Xijiang Bridge | 194.3 | 2 | 2560 | pylon positions from Sentinel-2 10 m mosaic (Copernicus) ; 2024, 176+580+176 m cable-stayed span, pylons 194.3 m (fsonline.com.cn); pylon shape simplified |
| fs_grand_theatre | 佛山大剧院 / Foshan Grand Theatre | 50.0 | 2 | 10615 | OSM footprint; stacked translucent boxes ("urban building blocks"), box heights estimated |
| fs_huayi | 华一控股大厦 / Huayi Holdings Tower | 225.0 | 1 | 11664 | OSM footprint; 225 m (OSM) |
| fs_jianfa | 佛山建发大厦 / C&D Tower Foshan | 225.0 | 1 | 10214 | OSM footprint; 225 m (OSM) |
| fs_jinhai | 金海中心 / Jinhai Center | 210.0 | 2 | 8890 | OSM footprint; 50 F; height from floor count x 4.2 m |
| fs_lingnan_pearl | 岭南明珠体育馆 / Lingnan Mingzhu Gymnasium | 40.5 | 1 | 5683 | OSM footprint, roof form from Sentinel-2; 2006, three stepped spiral domes, main dome c. 38 m |
| fs_nanfeng_kiln | 南风古灶 / Nanfeng Ancient Kiln | 17.0 | 3 | 1644 | dragon kiln 34.4 m long rising up the slope; place point only (Overture places), axis and shed estimated |
| fs_poly_dongping_a | 保利东平商务中心 / Poly Dongping Business Center | 248.0 | 1 | 15736 | OSM footprint; 248 m, 55 F (OSM/CTBUH) |
| fs_poly_dongping_b | 保利东平洲际酒店塔 / InterContinental Foshan (Poly Dongping) | 250.0 | 1 | 13016 | OSM footprint; 250 m (OSM/CTBUH) |
| fs_qdh_1 | 千灯湖金融区1栋 / Qiandeng Lake financial district no. 1 | 182.0 | 1 | 8930 | OSM footprint; 182 m, 37 F (OSM) |
| fs_qdh_162 | 千灯湖162米大厦 / Qiandeng Lake 162 m tower | 162.0 | 1 | 13912 | OSM footprint; 162 m (OSM) |
| fs_qdh_169 | 千灯湖169米大厦 / Qiandeng Lake 169 m tower | 169.0 | 1 | 6548 | OSM footprint; 169 m, 35 F (OSM) |
| fs_qdh_170 | 千灯湖170米大厦 / Qiandeng Lake 170 m tower | 170.0 | 1 | 9108 | OSM footprint; 170 m, 35 F (OSM) |
| fs_qdh_180 | 千灯湖180米大厦 / Qiandeng Lake 180 m tower | 180.0 | 1 | 10080 | OSM footprint; 180 m, 38 F (OSM) |
| fs_qdh_230_e | 千灯湖230米双塔东塔 / Qiandeng Lake 230 m twin tower east | 230.0 | 1 | 10936 | OSM footprint; 230 m, 49 F (OSM) |
| fs_qdh_230_w | 千灯湖230米双塔西塔 / Qiandeng Lake 230 m twin tower west | 230.0 | 1 | 12452 | OSM footprint; 230 m, 49 F (OSM) |
| fs_qdh_3 | 千灯湖金融区3栋 / Qiandeng Lake financial district no. 3 | 160.0 | 1 | 6422 | OSM footprint; 160 m, 33 F (OSM) |
| fs_qdh_a | 千灯湖A座 / Qiandeng Lake Tower A | 185.0 | 1 | 7960 | OSM footprint; 185 m, 44 F (OSM) |
| fs_qdh_twin170 | 千灯湖170米双塔 / Qiandeng Lake 170 m twin towers | 170.0 | 1 | 19208 | OSM footprint; 170 m (OSM) |
| fs_shunde_hengji | 恒基国际金融大厦 / Hengji International Finance Tower | 160.0 | 1 | 7012 | OSM footprint; 160 m, 38 F (OSM tag) |
| fs_shunde_poly_1 | 顺德保利国际金融中心1号楼 / Shunde Poly International Finance Center T1 | 218.0 | 1 | 10640 | OSM footprint; 218 m, 50 F (OSM tag) |
| fs_shunde_poly_3 | 顺德保利国际金融中心3号楼 / Shunde Poly International Finance Center T3 | 160.0 | 1 | 5292 | OSM footprint; 160 m, 38 F (OSM tag) |
| fs_shunde_theatre | 顺德演艺中心 / Shunde Performing Arts Centre | 41.9 | 2 | 871 | OSM footprint; 2005, large tilted glazed roof; height estimated 42 m |
| fs_tv_tower | 佛山电视塔 / Foshan TV Tower | 238.0 | 1 | 2855 | OSM footprint and 238 m tag; form simplified |
| fs_west_railway | 佛山西站 / Foshan West Railway Station | 38.0 | 2 | 1894 | OSM footprint, roof bands from Sentinel-2 mosaic; heights estimated |
| fs_xincheng_240 | 佛山新城240米大厦 / Foshan New City 240 m tower | 240.0 | 1 | 12868 | OSM footprint; 240 m, 50 F (OSM) |
| fs_xiqiao_guanyin | 南海观音（西樵山） / Nanhai Guanyin, Xiqiao Mountain | 67.9 | 1 | 2456 | OSM footprint; seated bronze statue 61.9 m; terrace depth from Sentinel-2; stepped base estimated |
| fs_xiutai | 保利秀台天珺7座 / Poly Xiutai Tianjun tower 7 | 270.8 | 1 | 12347 | OSM footprint; 270.75 m, 58 F (OSM) |
| fs_zumiao | 佛山祖庙 / Foshan Ancestral Temple (Zumiao) | 15.3 | 1 | 93627 | OSM footprints of front hall, main hall, Qingzhen pavilion, three-gate building (Sanmen), Wanfu stage and one hall north-west of them; mapped Lingying archway, Jinxiang pond and squares. Published: Sanmen ridge 31.7 m long, 1.78 m high, three arched doors, eight columns; stage platform 2.07 m, 12 m wide; archway of three tiers (web search extracts). Other heights, gable form and wall colours estimated |
| gz_agile_center | 雅居乐中心 / Agile Center | 198.0 | 2 | 9842 | OSM footprint; 39 F |
| gz_aiqun_hotel | 爱群大厦 / Aiqun Hotel | 72.0 | 1 | 9272 | OSM footprints; 1937, 15 F, 64 m (OSM 65); 1960s wing with revolving restaurant 72 m |
| gz_airport_t1 | 白云国际机场T1航站楼 / Baiyun International Airport Terminal 1 | 39.5 | 1 | 12599 | OSM footprints; 2004, Parsons/URS Greiner, arched main hall c. 40 m, membrane skylights |
| gz_airport_t2 | 白云国际机场T2航站楼 / Baiyun International Airport Terminal 2 | 41.6 | 1 | 9434 | OSM footprint; 2018, GDAD, 43.5 m wave roof |
| gz_airport_t3 | 白云国际机场T3航站楼 / Baiyun International Airport Terminal 3 | 34.3 | 1 | 13446 | OSM footprint; opened Oct 2025, T-shaped finger with flowing "flower" roof, c. 44 m |
| gz_airport_tower | 白云国际机场塔台 / Baiyun Airport control tower and ATC building | 109.0 | 2 | 2510 | OSM ATC building footprint; tower 109 m (CAAC), position on the building estimated |
| gz_alibaba | 阿里巴巴华南运营中心 / Alibaba South China HQ | 207.0 | 1 | 1566 | OSM footprint; 207 / 57.5 m (OSM) |
| gz_asia_intl_hotel | 广东亚洲国际大酒店 / Guangdong Asia International Hotel | 196.0 | 2 | 6008 | OSM outline; 43 F x 4 m, revolving restaurant on top; tower position on the podium estimated |
| gz_asian_games_gym | 亚运城综合体育馆 / Asian Games Town Gymnasium | 33.0 | 1 | 24754 | OSM footprint; 2010, ribbon-like stainless roof, 34 m (GDAD) |
| gz_baietan_250 | 白鹅潭瑞玺 / Bai’etan Ruixi tower | 250.0 | 1 | 16364 | OSM footprint; 250 m, 54 F (OSM) |
| gz_baiyun_convention | 广州白云国际会议中心 / Baiyun International Convention Center | 34.0 | 1 | 3436 | OSM footprint (five parallel blocks); 2007, c. 42 m; sloping planted/stone roofs (BUROII+CITIC) |
| gz_baiyun_hotel | 白云宾馆 / Baiyun Hotel | 93.0 | 1 | 1318 | OSM footprint; 93 m, 33 F, 1976 |
| gz_baiyun_intl_hall | 白云国际会议中心国际会堂 / Guangzhou International Conference Hall | 62.4 | 1 | 5840 | OSM plot outline 247x239 m; 2023, He Jingtang: Lingnan double-eave roof, c. 60 m |
| gz_baiyun_station | 广州白云站 / Guangzhou Baiyun Railway Station | 38.2 | 1 | 4601 | OSM footprint; opened 2023, 11 platforms/21 tracks, "kapok flower" roof with central oculus, c. 40 m |
| gz_banghua | 邦华环球中心 / Banghua Global Center | 165.0 | 2 | 9288 | OSM footprint; 37 F; height from floor count x 4.2 m |
| gz_bank_of_guangzhou | 广州银行大厦 / Bank of Guangzhou Tower | 268.6 | 1 | 6366 | OSM footprint; 267.8 m, 57 F |
| gz_canton_fair_a | 广交会展馆A区 / Canton Fair Complex Area A | 39.0 | 1 | 3906 | OSM footprint and 2-storey hall parts; undulating roof on 126.6 m trusses, c. 40 m (AXS Satow 2002) |
| gz_canton_fair_b | 广交会展馆B区 / Canton Fair Complex Area B | 36.9 | 1 | 2555 | OSM footprint; 2008, roof waves as area A, height estimated |
| gz_canton_fair_c | 广交会展馆C区 / Canton Fair Complex Area C | 32.5 | 2 | 1810 | OSM footprint; height estimated |
| gz_canton_fair_d | 广交会展馆D区 / Canton Fair Complex Area D | 34.8 | 2 | 4346 | OSM footprint; phase IV 2022, white roofs in long waves, height estimated |
| gz_canton_fair_westin | 广交会大厦·威斯汀酒店 / Canton Fair Tower / The Westin Pazhou | 170.0 | 3 | 2273 | OSM footprint of the complex; 42 F tag, 170 m estimated; slab position on the podium estimated |
| gz_canton_tower | 广州塔 / Canton Tower | 600.0 | 1 | 45600 | Overture/OSM parts; ellipses 60x80 m / 40.5x54 m turned 45deg, 24 columns, 46 rings, 454 m + mast 600 m (Arup/IBA papers) |
| gz_ccb | 建银大厦 / CCB Tower Guangzhou | 185.0 | 1 | 7522 | OSM footprint; 185 m (OSM) |
| gz_chen_clan | 陈家祠（陈氏书院） / Chen Clan Academy | 15.3 | 1 | 132134 | OSM footprints of the three rows and two side wings; 1894, nine halls and six courtyards, ceramic, brick, stone and wood carving (web search extracts); split of each row into three halls, heights and gable form estimated |
| gz_chengjian | 城建大厦 / City Development Plaza | 114.0 | 1 | 6751 | OSM footprint; 114 m (OSM) |
| gz_childrens_palace | 广州市第二少年宫 / Guangzhou Second Children's Palace | 43.2 | 2 | 1309 | OSM footprint; looping ribbon building, c. 40 m (Steffian Bradley); height estimated |
| gz_chimelong_circus | 长隆国际大马戏 / Chimelong International Circus | 62.0 | 1 | 1638 | OSM footprint, circular hall 128 m; height estimated |
| gz_chimelong_hotel | 长隆酒店 / Chimelong Hotel | 51.0 | 1 | 19401 | OSM footprint; African-style wings, 8-9 F; heights estimated |
| gz_china_hotel | 中国大酒店 / China Hotel | 68.0 | 2 | 16339 | OSM footprint; 18 F, 1984; height from floor count x 4.2 m |
| gz_chuangju | 创举大厦 / Chuangju Building | 122.0 | 2 | 4454 | OSM footprint; 29 F; height from floor count x 4.2 m |
| gz_chuangzhan | 创展中心 / Chuangzhan Center | 84.0 | 2 | 4872 | OSM footprint; 20 F; height from floor count x 4.2 m |
| gz_circle | 广州圆大厦 / Guangzhou Circle | 138.1 | 1 | 5052 | OSM parts; 138 m, 33 F, 50 m wide circular void, gold panels (Joseph di Pasquale) |
| gz_citic_plaza | 中信广场 / CITIC Plaza | 390.2 | 1 | 20159 | OSM footprints; 390.2 m incl. masts, roof c. 322 m, 80 F (CTBUH); 38 F apartment wings |
| gz_ctf | 广州周大福金融中心（东塔） / Guangzhou CTF Finance Centre | 530.0 | 1 | 42574 | OSM parts; 530 m, 111 F, four angled set-backs (KPF); white terracotta mullions |
| gz_customs | 广州海关大楼 / Guangzhou Customs Building | 100.0 | 1 | 10888 | OSM footprint; 100 m (OSM) |
| gz_customs_house | 粤海关旧址（大钟楼） / Canton Customs House | 31.9 | 1 | 2554 | OSM footprint; 31.85 m to the clock tower top, 1916, four storeys, granite and red brick, giant Ionic columns, domed clock tower; lonelyplanet, maigoo |
| gz_devcenter | 发展中心大厦 / Guangzhou Development Center Building | 150.0 | 1 | 8496 | OSM footprint; 150 m; gmp design with rotating vertical louvres |
| gz_dongya | 东亚大酒店 / Dongya Hotel | 39.0 | 2 | 2472 | OSM footprint, 9 F; arcaded shophouse front; height by floors |
| gz_dongzhao | 东照大厦 / Dongzhao Building | 155.0 | 2 | 8822 | OSM footprint; 37 F; height from floor count x 4.2 m |
| gz_east_station | 广州东站 / Guangzhou East Railway Station | 39.0 | 2 | 6490 | OSM footprint; 1996 terminal building with stepped tower-like front, height estimated |
| gz_evergrande_center | 恒大中心 / Evergrande Center | 181.0 | 2 | 10616 | OSM footprint; 43 F; height from floor count x 4.2 m |
| gz_fengxing | 丰兴广场 / Fengxing Plaza | 118.0 | 2 | 8100 | OSM footprint; 28 F; height from floor count x 4.2 m |
| gz_five_rams | 五羊石像 / Five Rams Sculpture | 11.0 | 2 | 1510 | 1960, 11 m granite; position from Overture places |
| gz_foreign_trade | 外经贸大厦 / Foreign Economic and Trade Building | 130.0 | 2 | 10125 | OSM footprint; 31 F; height from floor count x 4.2 m |
| gz_fortune_century | 越秀·财富世纪广场 / Fortune Century Plaza | 147.0 | 2 | 12400 | OSM footprint; 35 F; height from floor count x 4.2 m |
| gz_fosun | 复星国际中心 / Fosun International Center | 207.0 | 1 | 10284 | OSM footprint; 207 m, 48 F (OSM) |
| gz_gac | 广汽中心 / GAC Center | 165.0 | 3 | 4762 | OSM footprint; height estimated |
| gz_gaosheng | 高盛大厦 / Gaosheng Building | 109.0 | 2 | 8040 | OSM footprint; 26 F; height from floor count x 4.2 m |
| gz_gaozhi | 高志大厦 / Gaozhi Building | 147.0 | 2 | 5800 | OSM footprint; 35 F; height from floor count x 4.2 m |
| gz_garden_hotel | 花园酒店 / Garden Hotel | 112.0 | 1 | 5546 | OSM footprints; 1985, 107 m / 30 F Y-shaped tower with revolving restaurant (S. Smith) |
| gz_gdb | 广发银行大厦 / Guangfa Bank Building | 150.0 | 1 | 5818 | OSM footprint; 150 m (OSM) |
| gz_gdtv_centre | 广东电视中心 / Guangdong TV Centre | 120.0 | 2 | 8724 | OSM footprint; 28 F; height from floor count x 4.2 m |
| gz_gdtv_phase2 | 广东广播电视台二期中心大厦 / Guangdong Radio & TV phase II tower | 150.0 | 3 | 11732 | OSM footprint; height estimated |
| gz_gf_securities | 广发证券大厦 / GF Securities Tower | 308.0 | 1 | 15032 | OSM footprint; 308 m, 60 F (JAHN / GDAD) |
| gz_gie_tower | 广州国际电子大厦 / Guangzhou International Electronics Tower | 137.0 | 1 | 4785 | OSM footprint; 137 m (OSM) |
| gz_gitic | 广东国际大厦 / Guangdong International Building | 200.0 | 1 | 3117 | OSM footprint; 200 m, 63 F, 1990: tallest in China when built; white horizontal bands |
| gz_global_city_square | 环球都会广场 / Global City Square | 318.9 | 1 | 18083 | OSM footprint; 318.9 m, 67 F (Wikipedia) |
| gz_gmb_chamber | 广商中心 / Guangdong Business Center | 375.5 | 1 | 7842 | OSM plot outline; 375.5 m, 60 F, SOM: offset core, mega-braced steel exoskeleton on three faces, 22 m high lobby |
| gz_goldlion | 金利来数码网络大厦 / Goldlion Digital Network Center | 135.0 | 2 | 8630 | OSM footprint; 32 F; height from floor count x 4.2 m |
| gz_grand_hyatt | 富力君悦大酒店 / Grand Hyatt / R&F Junyue | 110.0 | 2 | 9886 | OSM footprint; height estimated |
| gz_grandview | 正佳广场 / Grandview Mall | 188.0 | 1 | 16124 | OSM footprint; 188 m (OSM), 25 F |
| gz_gtland_autumn | 高德置地广场（秋） / GT Land Plaza Autumn | 36.0 | 3 | 3555 | OSM footprint; height estimated |
| gz_gtland_spring | 高德置地广场（春） / GT Land Plaza Spring | 140.0 | 2 | 15584 | OSM footprint; 15 F tag; height estimated |
| gz_gtland_summer | 高德置地广场（夏） / GT Land Plaza Summer | 170.0 | 2 | 14154 | OSM footprint; height estimated |
| gz_gtland_winter | 高德置地广场（冬） / GT Land Plaza Winter | 216.0 | 2 | 26095 | OSM footprint; 46/47 F; height from floor count x 4.2 m |
| gz_guangzhou_gymnasium | 广州体育馆 / Guangzhou Gymnasium | 30.7 | 1 | 2193 | OSM footprint (three shells); 2001, Paul Andreu, translucent roofs like carambola slices |
| gz_guangzhou_hotel | 广州宾馆 / Guangzhou Hotel | 86.5 | 1 | 1347 | OSM footprint; 86.5 m, 27 F, 1968 (OSM) |
| gz_guangzhou_station | 广州站（广州火车站） / Guangzhou Railway Station | 31.0 | 1 | 2912 | OSM footprints; 1974 terminal, c. 28 m, roof slogan signs and clock |
| gz_gwm | 广物中心 / GWM Center | 150.0 | 3 | 8176 | OSM footprint; height estimated |
| gz_haixin_bridge | 海心桥 / Haixin Bridge | 59.2 | 1 | 2292 | OSM deck outline; 198 m span, arch leaning 10deg east, 56 m high, deck 15 m (Archiposition) |
| gz_haixinsha | 海心沙亚运公园主看台 / Haixinsha Asian Games Park grandstand | 72.0 | 2 | 7370 | OSM footprints and mapped masts; four sail screens on c. 70 m steel towers (2010 opening ceremony); two mapped lighting towers as plain masts, height estimated |
| gz_haiyin_bridge | 海印大桥 / Haiyin Bridge | 71.4 | 1 | 1072 | pylon positions from Sentinel-2 10 m mosaic (Copernicus) ; 1988, twin-pylon single-plane cable-stayed bridge 35+87.5+175+87.5+35 m; pylons 57.4 m above deck |
| gz_haizhu_bridge | 海珠桥 / Haizhu Bridge | 24.0 | 1 | 1304 | 1933, rebuilt 1950, restored 2013; steel truss spans 67+48+67 m, axis from OSM; grey-green trusses, height estimated |
| gz_hedong_bridge | 鹤洞大桥 / Hedong Bridge | 128.0 | 2 | 1960 | pylon positions from Sentinel-2 10 m mosaic (Copernicus) ; 1998, 144+360+144 m; pylon height estimated |
| gz_hengda_huanshi | 寰城中心广场 / Huancheng Center Plaza | 205.0 | 2 | 12658 | OSM footprint; 50 F; height from floor count x 4.2 m |
| gz_huanglong | 黄龙信息科技总部 / Huanglong IT HQ | 172.0 | 1 | 7152 | OSM footprint; 172 m, 33 F (OSM) |
| gz_huangpu_bridge_n | 黄埔大桥（北汊斜拉桥） / Huangpu Bridge north channel | 226.1 | 1 | 1556 | pylon positions from Sentinel-2 10 m mosaic (Copernicus) ; 2008, single-pylon cable-stayed, 383 m main span, 226.14 m pylon (structurae.net) |
| gz_huangpu_bridge_s | 黄埔大桥（南汊悬索桥） / Huangpu Bridge south channel | 192.5 | 1 | 4732 | pylon positions from Sentinel-2 10 m mosaic (Copernicus) ; 2008, suspension bridge 290+1108+350 m, pylons c. 190 m (structurae.net) |
| gz_huanju | 欢聚大厦 / Huanju (YY) Tower | 146.0 | 2 | 7662 | OSM footprint; height estimated |
| gz_huanmao | 广州环贸中心 / Guangzhou Huanmao Center | 214.0 | 2 | 14538 | OSM footprint; 51 F; height from floor count x 4.2 m |
| gz_huaxia_hotel | 华厦大酒店 / Hotel Landmark Canton | 156.0 | 2 | 5986 | OSM footprint; 39 F; 4 m per floor |
| gz_huayitai | 华以泰国际大厦 / Huayitai International Building | 139.0 | 2 | 6448 | OSM footprint; 33 F; height from floor count x 4.2 m |
| gz_humen_bridge | 虎门大桥 / Humen Bridge | 150.0 | 1 | 4268 | pylon positions from Sentinel-2 10 m mosaic (Copernicus) ; 1997, 888 m suspension span, side spans 302/348.5 m on piers |
| gz_ifc | 广州国际金融中心（西塔） / Guangzhou International Finance Centre | 440.0 | 1 | 39548 | OSM footprint; 440.2 m, 103 F, diagrid diamonds 54 m high (CTBUH, WilkinsonEyre) |
| gz_ifp | 合景国际金融广场 / International Finance Place | 198.0 | 1 | 9237 | OSM footprint; 198 m, 39 F |
| gz_igc | 天汇广场 / IGC Mall | 34.0 | 2 | 704 | OSM footprint; 6 F; height from floor count x 4.2 m |
| gz_itc | 广州国际贸易中心 / Guangzhou International Trade Center | 202.0 | 2 | 8781 | OSM footprint; 48 F; height from floor count x 4.2 m |
| gz_jiayu_center | 嘉裕中心 / Jiayu Center | 200.0 | 2 | 10226 | OSM footprint; 47 F; height from floor count x 4.2 m |
| gz_jiefang_bridge | 解放大桥 / Jiefang Bridge | 34.0 | 1 | 2648 | 1998, three-span tied tube arches 55+83.6+55 m, axis from OSM polygon; arch height estimated |
| gz_kaihua | 凯华国际中心 / Kaihua International Center | 252.0 | 2 | 21208 | OSM footprint; 252 m / 53 F (forum source) |
| gz_langham | 广州朗豪酒店 / Langham Place Guangzhou | 120.0 | 2 | 9226 | OSM footprint; height estimated |
| gz_leatop | 利通广场 / Leatop Plaza | 302.7 | 1 | 11782 | OSM footprint; 302.7 m, 64 F (CTBUH); sloped glass crown, tube bracing (Jahn) |
| gz_library | 广州图书馆 / Guangzhou Library | 50.0 | 2 | 23416 | OSM footprint; south block 8 F, north block 10 F (gz.gov.cn), c. 50 m (Nikken Sekkei) |
| gz_liede_bridge | 猎德大桥 / Liede Bridge | 128.0 | 1 | 2206 | pylon positions from Sentinel-2 10 m mosaic (Copernicus) ; single shell pylon 128 m above water-level datum, 47+167+219+47 m self-anchored suspension (design data); shell section estimated |
| gz_lifung | 丽丰广场 / Li Fung Plaza | 160.0 | 2 | 6916 | OSM footprint; 38 F; height from floor count x 4.2 m |
| gz_lotus_hill_guanyin | 莲花山望海观音 / Lotus Hill Guanyin | 41.0 | 2 | 1086 | OSM footprint; gilded bronze statue 40.88 m incl. base; pose simplified |
| gz_lotus_pagoda | 莲花塔 / Lotus Hill Pagoda | 49.3 | 1 | 2740 | OSM footprint; 49.3 m (OSM), 1612, 9 storeys octagonal |
| gz_mayors | 中国市长大厦 / China Mayors Plaza | 118.0 | 2 | 746 | OSM footprint; 28 F; height from floor count x 4.2 m |
| gz_mingzhuwan_bridge | 明珠湾大桥 / Mingzhu Bay Bridge | 120.0 | 2 | 9056 | pylon positions from Sentinel-2 10 m mosaic (Copernicus) ; 2021, three-main-truss double-deck steel arch, 436 m main span, arch 109 m high; springing level and distance between the decks (10.5 m) estimated |
| gz_museum | 广东省博物馆 / Guangdong Museum | 44.5 | 1 | 4510 | OSM footprint 114x114 m; 44.5 m "lacquer treasure box" (Rocco) |
| gz_museum_of_art | 广东美术馆 / Guangdong Museum of Art | 24.0 | 2 | 3325 | OSM footprint, 1997; granite volumes; height estimated |
| gz_nanfang | 南方大厦 / Nanfang Building (former Sun Company) | 53.0 | 2 | 4107 | OSM footprint, 1922 department store, 12-13 F; height by floors |
| gz_nanfang_center | 湖南建投南方中心 / Hunan Construction South Center | 130.0 | 1 | 7236 | OSM footprint; 130 m (OSM) |
| gz_nansha_bridge_e | 南沙大桥·坭洲水道桥 / Nansha Bridge, Nizhou Channel | 260.0 | 1 | 6268 | pylon positions from Sentinel-2 10 m mosaic (Copernicus) ; 2019, 658+1688+522 m, 260 m pylons |
| gz_nansha_bridge_w | 南沙大桥·大沙水道桥 / Nansha Bridge, Dasha Channel | 193.0 | 1 | 5036 | pylon positions from Sentinel-2 10 m mosaic (Copernicus) ; 2019, 360+1200+480 m, 193 m pylons |
| gz_nansha_ferry | 南沙客运港 / Nansha Passenger Port | 22.0 | 2 | 1360 | OSM footprint; shell-shaped terminal, height estimated |
| gz_nansha_port_1 | 南沙港区一期码头 / Nansha Port Phase I | 76.0 | 2 | 5798 | terminal polygon from OSM land use; crane count approximate, crane positions by rule along the mapped quay |
| gz_nansha_port_2 | 南沙港区二期码头 / Nansha Port Phase II | 76.0 | 2 | 8028 | terminal polygon from OSM land use; crane count approximate, crane positions by rule along the mapped quay |
| gz_nansha_port_3 | 南沙港区三期码头 / Nansha Port Phase III | 76.0 | 2 | 8028 | terminal polygon from OSM land use; crane count approximate, crane positions by rule along the mapped quay |
| gz_nansha_port_4 | 南沙港区四期全自动化码头 / Nansha Port Phase IV (automated) | 76.0 | 2 | 3122 | terminal polygon from OSM land use; crane count approximate, crane positions by rule along the mapped quay |
| gz_nansha_tin_hau | 南沙天后宫 / Nansha Tin Hau Palace | 63.0 | 2 | 14188 | OSM temple precinct and plaza polygons; 1996, axis from the sea plaza up the hill; building positions along the axis estimated; pagoda 45 m, statue 14.5 m |
| gz_olympic_aquatics | 广东奥林匹克体育中心游泳跳水馆 / Guangdong Olympic Aquatics Centre | 32.5 | 2 | 4416 | OSM footprint; 2010, wave roof in blue/white; height estimated |
| gz_olympic_stadium | 广东奥林匹克体育场 / Guangdong Olympic Stadium | 60.0 | 1 | 5366 | OSM ribbon-roof outlines; 80,012 seats, NBBJ, roof ribbons to c. 60 m |
| gz_onelink | 万菱国际中心 / Onelink International Center | 218.0 | 1 | 9454 | OSM footprint; 218 m (OSM) |
| gz_opera_house | 广州大剧院 / Guangzhou Opera House | 43.0 | 1 | 35007 | OSM footprint; 43 m, Zaha Hadid "double pebble": dark granite 1804-seat hall, light granite multipurpose hall |
| gz_oppein | 欧派总部大楼 / Oppein HQ | 180.0 | 1 | 8040 | OSM footprint; 180 m, 34 F (OSM) |
| gz_panyu_bridge | 番禺大桥 / Panyu Bridge | 140.0 | 2 | 2076 | pylon positions from Sentinel-2 10 m mosaic (Copernicus) ; 1998, 161+380+161 m; pylon height estimated |
| gz_panzhong_bridge | 番中大桥 / Panzhong Bridge | 110.0 | 2 | 1864 | pylon positions from Sentinel-2 10 m mosaic (Copernicus) ; cable-stayed span c. 340 m between Nansha and Zhongshan; pylon height estimated from shadow |
| gz_pazhou_2bf | 琶洲AH040214大厦 / Pazhou West office tower | 172.0 | 1 | 9524 | OSM footprint; 172 m, 34 F (OSM) |
| gz_pazhou_6ae | 琶洲西区36层大厦 / Pazhou West office tower II | 161.0 | 1 | 8802 | OSM footprint; 161 m, 36 F (OSM) |
| gz_pazhou_6b2 | 琶洲西区34层大厦 / Pazhou West 34-storey tower | 172.0 | 1 | 7104 | OSM footprint; 172 m, 34 F (OSM) |
| gz_pazhou_pagoda | 琶洲塔 / Pazhou Pagoda | 59.0 | 1 | 2740 | OSM footprint; 59 m (OSM), 1600, 9 storeys octagonal brick |
| gz_pearl_river_intl | 珠江国际大厦 / Pearl River International Building | 171.5 | 1 | 7250 | OSM footprint; 171.5 m (OSM) |
| gz_pearl_river_tower | 珠江城大厦 / Pearl River Tower | 309.6 | 1 | 17464 | OSM footprint; 309.6 m, 71 F, wind openings on two mechanical levels (SOM) |
| gz_picc | 人保大厦 / PICC Tower | 110.0 | 2 | 9484 | OSM footprint; 26 F; height from floor count x 4.2 m |
| gz_pinnacle | 广晟国际大厦 / The Pinnacle | 360.0 | 1 | 14906 | OSM footprint; 360 m to spire tip (350.3 CTBUH), 60 F |
| gz_poly_center | 保利中心 / Poly Center | 140.0 | 1 | 7072 | OSM footprint; 140 m (OSM) |
| gz_poly_expo | 保利世贸博览馆 / Poly World Trade Center Expo | 28.4 | 2 | 1412 | OSM footprint; height estimated |
| gz_poly_intl_plaza | 保利国际广场 / Poly International Plaza | 164.1 | 2 | 2220 | OSM podium outline; two 165 m slabs by SOM with diagonal bracing; slab positions on the podium estimated |
| gz_poly_parcel5_a | 保利广场A塔 / Poly Pazhou parcel 5 tower A | 96.0 | 2 | 3820 | OSM footprint; 96 m (skyscrapercenter lists two parcel 5 towers near 96 m) |
| gz_poly_parcel5_b | 保利广场B塔 / Poly Pazhou parcel 5 tower B | 96.0 | 2 | 3988 | OSM footprint; 96 m (skyscrapercenter lists two parcel 5 towers near 96 m) |
| gz_poly_parcel5_c | 保利广场C塔 / Poly Pazhou parcel 5 tower C | 96.0 | 2 | 4444 | OSM footprint; 96 m (skyscrapercenter lists two parcel 5 towers near 96 m) |
| gz_poly_skyline | 保利天幕广场 / Poly Skyline Plaza | 311.0 | 1 | 41888 | OSM footprints; C2 311 m, top floor 265 m, C1 198 m, open "gazebo" crowns letting the wind through (SOM, CTBUH, Wikipedia); fin spacing estimated |
| gz_poly_vdo | 保利V座 / Poly V Tower | 170.0 | 2 | 17450 | OSM footprint; 40 F; height from floor count x 4.2 m |
| gz_poly_world_trade | 保利世界贸易中心 / Poly World Trade Center | 190.0 | 2 | 22708 | OSM footprint; 45 F; height from floor count x 4.2 m |
| gz_post_office | 广东邮务管理局旧址 / Former Guangdong Post Office | 21.5 | 1 | 1078 | OSM footprint, 3 F, 1916 (rebuilt after fire); classical colonnade; height by floors |
| gz_quanqiutong | 广东全球通大厦 / Guangdong Mobile GoTone Tower | 170.0 | 2 | 9807 | OSM footprint; height estimated |
| gz_renfeng | 壬丰商业大厦 / Renfeng Building | 172.0 | 2 | 5150 | OSM footprint; 41 F; height from floor count x 4.2 m |
| gz_rf_46f | 珠江新城46层大厦 / Zhujiang New Town 46-storey tower | 195.0 | 2 | 11377 | OSM footprint; 46 F; height from floor count x 4.2 m |
| gz_rf_center | 富力中心 / R&F Center | 243.0 | 1 | 12236 | OSM footprint; 243 m, 54 F (CTBUH) |
| gz_rf_new | 富力新天地中心 / R&F Xintiandi Center | 230.0 | 2 | 12676 | OSM footprint; 55 F; height from floor count x 4.2 m |
| gz_rf_yingkai | 富力盈凯广场（柏悦酒店） / R&F Yingkai Square (Park Hyatt) | 296.5 | 1 | 10760 | OSM footprint; 296.5 m, 66 F (Goettsch): notched corners, sky terraces |
| gz_rf_yinglong | 富力盈隆广场 / R&F Yinglong Plaza | 177.0 | 2 | 9924 | OSM footprint; 42 F; height from floor count x 4.2 m |
| gz_rf_yingtong | 富力盈通大厦 / R&F Yingtong Building | 190.0 | 2 | 8798 | OSM footprint; 45 F; height from floor count x 4.2 m |
| gz_rf_yingxin | 富力盈信大厦 / R&F Yingxin Tower | 178.0 | 2 | 7202 | OSM footprint; 41 F; height from floor count x 4.2 m |
| gz_sacred_heart | 石室圣心大教堂 / Sacred Heart Cathedral | 58.5 | 1 | 2120 | OSM footprint + parts; granite, 78.7 m long, twin spires 58.5 m, 1888 |
| gz_science_center | 广东科学中心 / Guangdong Science Center | 49.9 | 1 | 3135 | OSM footprint: kapok flower / aircraft-carrier shape, c. 64 m; roof heights estimated |
| gz_shamian | 沙面历史建筑群 / Shamian Island historic quarter | 58.0 | 2 | 27882 | OSM/Overture footprints on the island; storeys tagged where known, else 3; colonial facades and hipped roofs by rule |
| gz_shangrila | 广州香格里拉酒店 / Shangri-La Guangzhou | 140.9 | 3 | 5683 | OSM podium; 37-storey slab, height 140 m and slab position estimated |
| gz_sinopec | 中石化大厦 / Sinopec Tower | 180.0 | 1 | 18416 | OSM footprint; 180 m (OSM) |
| gz_six_banyan_pagoda | 六榕寺花塔 / Flower Pagoda, Temple of the Six Banyan Trees | 57.6 | 1 | 3044 | OSM footprint; 57.6 m, 9 visible storeys (17 inside), octagonal, 1097 |
| gz_six_banyan_temple | 六榕寺 / Temple of the Six Banyan Trees | 13.5 | 2 | 3172 | OSM footprints |
| gz_south_station | 广州南站 / Guangzhou South Railway Station | 48.8 | 1 | 9683 | OSM footprint; 15 platforms/28 tracks, TFP Farrells: banana-leaf roof shells with central skylight, c. 50 m |
| gz_southern_securities | 南方证券大厦 / Southern Securities Building | 118.0 | 2 | 6970 | OSM footprint; 28 F; height from floor count x 4.2 m |
| gz_star_river_center | 星河湾中心 / Guangzhou Star River Center | 259.5 | 1 | 22424 | OSM footprint; 259.5 m, SOM: parabolic taper, pleated facade |
| gz_sys_hospital | 中山大学孙逸仙纪念医院 / Sun Yat-sen Memorial Hospital tower | 100.0 | 1 | 4572 | OSM footprint; 100 m, 26 F (OSM) |
| gz_sys_memorial_hall | 中山纪念堂 / Sun Yat-sen Memorial Hall | 58.0 | 1 | 8920 | OSM footprint; 1931, Lu Yanzhi; octagonal hall, blue glazed tiles, height 58 m incl. finial |
| gz_taikoo_hui | 太古汇 / Taikoo Hui | 212.0 | 1 | 24080 | OSM footprint; 49/38/27 F, Arquitectonica; towers 212/165 m |
| gz_taying | 塔影楼 / Taying Lou | 19.8 | 1 | 392 | OSM footprint, 4 F, 1919; red brick and granite, open roof pavilion; height by floors |
| gz_telecom_plaza | 广东电信广场 / Guangdong Telecom Plaza | 260.0 | 1 | 11306 | OSM footprint; 260 m, 66 F, 2003 (OSM, CTBUH, structurae) |
| gz_telecom_tianhe | 广州市电信局 / Guangzhou Telecom Building | 113.0 | 2 | 9056 | OSM footprint; 27 F; height from floor count x 4.2 m |
| gz_tencent | 腾讯广州总部大楼 / Tencent Guangzhou HQ | 206.8 | 1 | 12396 | OSM footprint; 206.75 m, 39 F (OSM) |
| gz_tianhe_45f | 天河北45层大厦 / Tianhe North 45-storey tower | 189.0 | 2 | 10692 | OSM footprint; 45 F; height from floor count x 4.2 m |
| gz_tianhe_48f | 天河北48层大厦 / Tianhe North 48-storey tower | 198.8 | 1 | 5570 | OSM footprint; 198.8 m (OSM), 48 F |
| gz_tianhe_city | 天河城 / Teemall | 215.0 | 1 | 26596 | OSM footprint; 215/195 m (OSM) |
| gz_tianhe_curved | 天河北29层弧形大厦 / Tianhe North 29-storey curved tower | 122.0 | 2 | 7114 | OSM footprint; 29 F; height from floor count x 4.2 m |
| gz_tianhe_ellipse | 天河北40层椭圆塔楼 / Tianhe North oval 40-storey tower | 168.0 | 2 | 6680 | OSM footprint; 40 F; height from floor count x 4.2 m |
| gz_tianhe_gym | 天河体育馆 / Tianhe Gymnasium | 26.0 | 1 | 1284 | OSM footprint; hexagonal hall 1987 |
| gz_tianhe_natatorium | 天河体育中心游泳馆 / Tianhe Natatorium | 24.0 | 1 | 1420 | OSM footprint; 1987 |
| gz_tianhe_stadium | 天河体育中心体育场 / Tianhe Stadium | 35.2 | 1 | 6042 | OSM footprint; 54,856 seats, cantilevered ring roof |
| gz_tianhe_twin | 海航大厦·威斯汀酒店 / HNA Tower and The Westin Guangzhou | 174.9 | 2 | 16347 | OSM outlines; 174.9 m tag, 40 F |
| gz_tianlun | 天伦大厦 / Tianlun Building | 118.0 | 2 | 5350 | OSM footprint; 28 F; height from floor count x 4.2 m |
| gz_tianying_east | 天盈广场东塔 / Tianying Plaza East Tower | 262.0 | 2 | 13546 | OSM footprint; 57 F; height from floor count x 4.2 m |
| gz_tianying_west | 天盈广场西塔（康莱德酒店） / Tianying Plaza West Tower (Conrad) | 180.0 | 2 | 10960 | OSM footprint; 39 F; height from floor count x 4.2 m |
| gz_times_property | 时代地产中心 / Times Property Center | 164.0 | 2 | 7432 | OSM footprint; 39 F; height from floor count x 4.2 m |
| gz_trendy_hq | 赫基国际大厦 / Trendy International Tower | 193.1 | 1 | 6360 | OSM footprint; 193 m, 39 F; gmp, facade of woven steel tubes |
| gz_tv_tower_guangdong | 广东电视塔（越秀山） / Guangdong TV Tower, Yuexiu Hill | 200.0 | 1 | 2464 | OSM footprint and height tag |
| gz_tv_tower_guangzhou | 广州电视塔（越秀山） / Guangzhou TV Tower, Yuexiu Hill | 250.0 | 1 | 1576 | OSM footprint and height tag |
| gz_utown_stadium | 大学城中心体育场 / University Town Central Stadium | 39.2 | 1 | 23610 | OSM footprint; 39,346 seats, 2007; canopy height estimated |
| gz_victory_east | 维多利广场东座 / Victory Plaza East Tower | 177.0 | 2 | 11780 | OSM footprint; 42 F; height from floor count x 4.2 m |
| gz_vipshop | 唯品会总部大厦 / Vipshop HQ | 172.0 | 1 | 13031 | OSM footprint; 172 / 138 m (OSM) |
| gz_w_hotel | W酒店 / W Guangzhou | 140.0 | 2 | 13672 | OSM footprint; height estimated |
| gz_wanling_yide | 万菱广场 / Onelink Plaza (Yide Road) | 138.9 | 1 | 9553 | OSM footprint; 138.9 m, 37 F (OSM) |
| gz_wansheng | 万胜广场 / Wansheng Plaza (Guangzhou Metro HQ) | 184.0 | 2 | 14160 | OSM footprint; heights estimated |
| gz_wansheng_a | 万胜广场A塔 / Wansheng Plaza Tower A | 194.0 | 2 | 7973 | OSM footprint; 46 F; height from floor count x 4.2 m |
| gz_white_swan | 白天鹅宾馆 / White Swan Hotel | 98.0 | 1 | 11163 | OSM footprints; 1983, c. 100 m / 28 F (OSM tower 90 m), She Junnan & Mo Bozhi |
| gz_xiaomi | 小米大厦 / Xiaomi Tower | 172.0 | 1 | 11000 | OSM footprint; 172 / 106 m (OSM) |
| gz_xidi_69d | 西堤骑楼 / Xidi arcade block | 24.2 | 3 | 2002 | OSM footprint, 5 F (estimated); arcaded shophouse front; height by floors |
| gz_xinde | 信德商务大厦 / Xinde Business Building | 160.0 | 2 | 6828 | OSM footprint; 38 F; height from floor count x 4.2 m |
| gz_xinghai_hall | 星海音乐厅 / Xinghai Concert Hall | 31.2 | 2 | 5329 | OSM footprint; hyperbolic-paraboloid concrete shell with raised corners, 1998 (global-sci.org article); height and corner heights estimated |
| gz_xinguang_bridge | 新光大桥 / Xinguang Bridge | 116.0 | 1 | 11764 | pylon positions from Sentinel-2 10 m mosaic (Copernicus) ; 2008, 177+428+177 m steel truss arch with V-shaped concrete frames; main arch 416 m clear, rise 104 m, side arches 171 m, rise 56 m, truss 7.5-12 m deep (cces.net.cn); springing level estimated from the lifting height |
| gz_xinhua | 新华大酒店 / Xinhua Hotel | 27.9 | 2 | 2011 | OSM footprint, 6 F; arcaded shophouse front; height by floors |
| gz_xinyu | 新裕大厦 / Xinyu Building | 147.0 | 2 | 6672 | OSM footprint; 35 F; height from floor count x 4.2 m |
| gz_xinzhongguo | 新中国大厦 / Xinzhongguo Building | 180.0 | 2 | 13294 | OSM footprint; 43 F; height from floor count x 4.2 m |
| gz_yajisha_bridge | 丫髻沙大桥 / Yajisha Bridge | 88.0 | 1 | 4824 | pylon positions from Sentinel-2 10 m mosaic (Copernicus) ; 2000, half-through concrete-filled steel-tube arch 76+360+76 m, rise 76.45 m, springing level estimated |
| gz_yaozhong | 耀中广场 / Yaozhong Plaza | 180.0 | 1 | 14412 | OSM footprint; 180 m (OSM) |
| gz_yongantang | 永安堂 / Yong’an Tang (Tiger Balm House) | 41.0 | 1 | 1812 | OSM footprint, 5 F, 1937; stepped front with clock tower; height by floors |
| gz_yuecai | 粤财大厦 / Yuecai Building | 177.0 | 2 | 10408 | OSM footprint; 42 F; height from floor count x 4.2 m |
| gz_yuecaimei | 粤传媒大厦 / Guangdong Media Tower | 150.0 | 3 | 5534 | OSM footprint; height estimated |
| gz_yuexiu_43f | 越秀43层大厦 / Yuexiu 43-storey tower | 181.0 | 2 | 8337 | OSM footprint; 43 F; height from floor count x 4.2 m |
| gz_yuexiu_city_n | 越秀城市广场北塔 / Yuexiu City Plaza North Tower | 139.0 | 2 | 4318 | OSM footprint; 33 F; height from floor count x 4.2 m |
| gz_yuexiu_financial | 越秀金融大厦 / Yuexiu Financial Tower | 309.4 | 1 | 13452 | OSM footprint (rhomboid); 309.4 m, 68 F |
| gz_zengcheng_east | 增城东塔 / Zengcheng east tower | 200.0 | 1 | 12401 | OSM footprint; 200 m, 36 F (OSM) |
| gz_zengcheng_hyatt | 广州增城凯悦酒店 / Hyatt Regency Guangzhou Zengcheng | 100.0 | 1 | 3972 | OSM footprint; 100 m, 25 F (OSM) |
| gz_zhengjia_huanshi | 正佳环市中心 / Zhengjia Huanshi Center | 216.0 | 1 | 9439 | OSM footprint; 216 m, 54 F (OSM) |
| gz_zhenhai_tower | 镇海楼 / Zhenhai Tower | 28.0 | 1 | 4520 | OSM footprint; 28 m, 5 storeys, 31x16 m (OSM / museum) |
| gz_zhonghe | 中和广场 / Zhonghe Plaza | 160.0 | 2 | 7740 | OSM footprint; 34 F; height from floor count x 4.2 m |
| gz_zhonghui | 中汇广场 / Zhonghui Plaza | 126.0 | 2 | 9590 | OSM footprint; 30 F; height from floor count x 4.2 m |
| gz_zhongjing_a | 中景A座 / Zhongjing Tower A | 155.0 | 2 | 6620 | OSM footprint; 37 F; height from floor count x 4.2 m |
| gz_zhongtai | 中泰国际广场 / Zhongtai International Plaza | 197.0 | 2 | 12400 | OSM footprint; 47 F; height from floor count x 4.2 m |
| gz_zhukong | 珠控国际中心 / Zhukong International Center | 147.0 | 2 | 9550 | OSM footprint; 35 F; height from floor count x 4.2 m |
| gz_znt_lens | 珠江新城42层大厦 / Zhujiang New Town 42-storey tower | 177.0 | 2 | 12016 | OSM footprint; lens-shaped footprint, 42 F; height from floor count x 4.2 m |
| gz_znt_south_tower | 珠江新城南塔 / Zhujiang New Town south tower | 150.0 | 1 | 9228 | OSM footprint; 150 m (OSM) |
| jm_finance | 江门国际金融大厦 / Jiangmen International Finance Tower | 150.0 | 3 | 15772 | OSM footprint; height estimated (no tag) |
| jm_huangmaohai_bridge | 黄茅海大桥 / Huangmaohai Bridge | 254.7 | 1 | 7420 | pylon positions from Sentinel-2 10 m mosaic (Copernicus) ; 2024, 2x720 m three-pylon cable-stayed, 254.7 m slender-waist round pylons (ycwb.com) |
| jm_kaiping_zili | 开平碉楼·自力村 / Kaiping Diaolou, Zili Village | 22.8 | 1 | 10634 | OSM footprints and names of 14 houses; 22.61 m (Mingshi Lou) and 18.88 m (Yunhuan Lou) from OSM, other heights and the crown types estimated |
| jm_sports_centre | 江门体育中心体育场 / Jiangmen Sports Centre Stadium | 44.2 | 1 | 6042 | OSM footprint, white petal roof from Sentinel-2; 25,000 seats, height estimated |
| jm_sports_halls | 江门体育中心体育馆群 / Jiangmen Sports Centre Halls | 29.5 | 1 | 13845 | OSM footprint, overlapping leaf roofs from Sentinel-2; height estimated |
| jm_station | 江门站 / Jiangmen Railway Station | 38.7 | 1 | 1393 | OSM footprint, white vault from Sentinel-2; 2020, height estimated 38 m |
| jm_tv_centre | 江门广播电视中心 / Jiangmen Radio and TV Centre | 132.0 | 3 | 4673 | OSM footprint; height and massing estimated |
| qy_giraffe_hotel | 清远长隆长颈鹿城堡酒店 / Chimelong Giraffe Castle Hotel | 53.0 | 2 | 8404 | OSM footprint; thatched-castle look simplified, heights estimated |
| qy_gymnasium | 清远体育中心体育馆 / Qingyuan Sports Centre Gymnasium | 33.0 | 1 | 10217 | OSM footprint; height estimated |
| qy_natatorium | 清远体育中心游泳馆 / Qingyuan Sports Centre Natatorium | 27.0 | 1 | 13915 | OSM footprint; height estimated |
| qy_sports_stadium | 清远体育中心体育场 / Qingyuan Sports Centre Stadium | 48.2 | 1 | 6041 | OSM footprint, white crescent roof from Sentinel-2; height estimated 40 m |
| zh_airport_t2 | 珠海金湾机场T2航站楼 / Zhuhai Jinwan Airport Terminal 2 | 35.4 | 1 | 3993 | OSM footprint, ribbed silver roof from Sentinel-2; 2024, height estimated 38 m |
| zh_chimelong_bay_hotel | 长隆横琴湾酒店 / Chimelong Hengqin Bay Hotel | 74.0 | 1 | 16689 | OSM footprint; 1,888 rooms, c. 12 F, blue domes and coral-pink walls; heights estimated |
| zh_chimelong_circus | 长隆横琴国际马戏城 / Chimelong Hengqin International Circus | 55.0 | 2 | 565 | OSM footprint; tent form, height estimated |
| zh_chimelong_theatre | 长隆剧院 / Chimelong Theatre (Hengqin) | 63.0 | 2 | 566 | OSM footprint (12-lobed), golden roof from Sentinel-2; height estimated |
| zh_convention | 珠海国际会展中心 / Zhuhai International Convention and Exhibition Center | 32.0 | 2 | 1533 | OSM footprint, striped dark metal roof from Sentinel-2; height estimated 32 m |
| zh_fisher_girl | 珠海渔女 / Fisher Girl Statue | 11.0 | 2 | 1108 | place point, position checked on Sentinel-2; 8.7 m granite statue, pose simplified |
| zh_gaolangang_bridge | 高栏港大桥 / Gaolan Port Bridge | 254.7 | 1 | 4936 | pylon positions from Sentinel-2 10 m mosaic (Copernicus) ; 2024, 700 m cable-stayed span, 254.7 m round pylons (ycwb.com) |
| zh_hengqin_hq_t2 | 横琴总部大厦T2栋 / Hengqin Headquarters Tower T2 | 278.0 | 1 | 19744 | OSM footprint; 278 m (OSM tag) |
| zh_hengqin_hq_t3 | 横琴总部大厦T3栋 / Hengqin Headquarters Tower T3 | 289.0 | 1 | 20224 | OSM footprint; 289 m (OSM tag) |
| zh_hengqin_ifc | 横琴国际金融中心 / Hengqin International Financial Center | 338.9 | 1 | 22903 | OSM podium outline; 339 m, 69 F, Aedas (CTBUH); tower position from Sentinel-2, twist and flares estimated |
| zh_hengqin_port | 横琴口岸 / Hengqin Port | 36.7 | 2 | 1361 | OSM footprints; layered white canopy, height estimated |
| zh_honghe_bridge | 洪鹤大桥 / Honghe Bridge | 168.5 | 2 | 4312 | pylon positions from Sentinel-2 10 m mosaic (Copernicus) ; 2020, two cable-stayed bridges in series with 500 m main spans (oeeee.com); tallest pylon 168.484 m, water-drop shape (zhuhaidaily.hizh.cn), used for all four |
| zh_hzmb_east_island | 港珠澳大桥东人工岛 / HZMB East Artificial Island | 27.0 | 2 | 7211 | OSM building footprint, position checked on Sentinel-2; tiered building with white fins, heights estimated; the island ground itself is left to the terrain layer |
| zh_hzmb_jianghai | 港珠澳大桥·江海直达船航道桥 / HZMB Jianghai Channel Bridge (dolphin towers) | 112.0 | 1 | 3050 | 110+129+258+258+129+110 m, three steel dolphin towers c. 110 m; positions OSM |
| zh_hzmb_jiuzhou | 港珠澳大桥·九洲航道桥 / HZMB Jiuzhou Channel Bridge (sail towers) | 120.0 | 1 | 1700 | 85+127.5+268+127.5+85 m, two sail-shaped steel towers 120 m; positions OSM |
| zh_hzmb_port | 港珠澳大桥珠海公路口岸 / HZMB Zhuhai Port | 35.0 | 1 | 5524 | OSM footprints, white "ruyi" ring roof from Sentinel-2; heights estimated |
| zh_hzmb_qingzhou | 港珠澳大桥·青州航道桥 / HZMB Qingzhou Channel Bridge | 163.0 | 1 | 2336 | 110+236+458+236+110 m, 163 m H pylons with Chinese-knot crossbeam; pylon positions OSM |
| zh_hzmb_west_island | 港珠澳大桥西人工岛 / HZMB West Artificial Island | 27.0 | 2 | 6543 | OSM building footprint, position checked on Sentinel-2; tiered building with white fins, heights estimated; the island ground itself is left to the terrain layer |
| zh_jinhai_bridge | 金海大桥 / Jinhai Bridge | 137.0 | 2 | 3220 | pylon positions from Sentinel-2 10 m mosaic (Copernicus) ; 2024, road-rail four-pylon cable-stayed 3x340 m, 49.6 m wide deck, pylons 106.8 m above deck (thepaper.cn); tower shape simplified |
| zh_opera_house | 珠海大剧院（日月贝） / Zhuhai Opera House (Sun and Moon Shells) | 90.0 | 1 | 11328 | position/orientation from Sentinel-2 mosaic; 90 m and 56 m shells (sznews.com), disc curvature estimated |
| zh_penguin_hotel | 长隆企鹅酒店 / Chimelong Penguin Hotel | 48.4 | 2 | 8723 | OSM footprint; iceberg-like white/blue wings, heights estimated |
| zh_sheraton | 珠海华发喜来登酒店 / Sheraton Zhuhai | 104.0 | 2 | 7723 | OSM footprint; tower wing 25 F estimated |
| zh_spaceship | 长隆宇宙飞船 / Chimelong Spaceship | 62.0 | 1 | 5877 | OSM footprint, silver hull with dark domes from Sentinel-2; 2023, height estimated 58 m |
| zh_stadium | 珠海体育中心体育场 / Zhuhai Sports Centre Stadium | 41.2 | 1 | 6036 | OSM footprint, white membrane crescents from Sentinel-2; height estimated |
| zh_zhuhai_center | 珠海中心大厦 / Zhuhai Center Tower | 328.8 | 1 | 28604 | OSM footprint; 328.8 m, 65 F, RMJM (CTBUH); entasis profile and facade folds estimated |
| zq_liqiao_tower | 丽谯楼 / Liqiao Tower | 18.9 | 2 | 778 | OSM footprint; city gate platform with timber hall, height estimated |
| zq_meian | 梅庵 / Mei An Temple | 11.5 | 2 | 2408 | OSM plot; Song dynasty timber hall 996 AD; hall sizes estimated |
| zq_sports_centre | 肇庆新区体育中心 / Zhaoqing New Area Sports Centre | 34.0 | 1 | 46371 | OSM footprint, silver connected shells from Sentinel-2; 2018, height estimated 40 m |
| zq_star_crags_arch | 七星岩牌坊 / Seven Star Crags Gateway | 15.1 | 2 | 3450 | gateway at the south plaza (OSM junction, plaza seen on Sentinel-2); white stone five-bay archway with golden glazed roofs, size estimated |
| zs_agri_bank | 中山农商银行大厦 / Zhongshan Rural Commercial Bank Tower | 180.0 | 3 | 11852 | OSM footprint; height estimated (no tag) |
| zs_expo | 中山博览中心 / Zhongshan Expo Center | 22.5 | 1 | 2027 | OSM footprint, white modular membrane-like roof grid from Sentinel-2; height estimated |
| zs_gymnasium | 中山体育馆 / Zhongshan Gymnasium | 26.0 | 2 | 8210 | OSM footprint; height estimated |
| zs_library | 中山纪念图书馆 / Zhongshan Memorial Library | 45.0 | 2 | 4622 | OSM footprint; 2019, folded terracotta/glass volumes simplified, height estimated 45 m |
| zs_shenzhong_bridge | 深中大桥（伶仃洋大桥） / Shenzhong Bridge (Lingdingyang Bridge) | 270.0 | 1 | 6164 | pylon positions from Sentinel-2 10 m mosaic (Copernicus) ; 2024, 580+1666+580 m, 270 m pylons |
| zs_sys_memorial_hall | 孙中山纪念堂（中山） / Sun Yat-sen Memorial Hall, Zhongshan | 41.0 | 2 | 2356 | OSM footprint; 1983, twin round halls with tiled conical roofs simplified; height estimated |
| zs_sys_residence | 孙中山故居纪念馆 / Museum of Dr Sun Yat-sen, Cuiheng | 14.6 | 2 | 2994 | OSM footprint; low Lingnan-style halls, height estimated |
| zs_zhongshan_bridge | 中山大桥（深中通道） / Zhongshan Bridge (Shenzhen-Zhongshan Link) | 213.5 | 1 | 2516 | pylon positions from Sentinel-2 10 m mosaic (Copernicus) ; 2024, 110+185+580+185+110 m, 213.5 m diamond pylons |
