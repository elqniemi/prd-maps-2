# Terrain (src/terrain → data/derived)
All rasters: PRDTM, extent x −150000…135000, y −120000…120000 (dem_hk5: Hong Kong only). Heights in metres above mean sea level (msl = HKPD − 1.23).

| file | content | real detail |
|---|---|---|
| `dem_10.tif` f4 | bare ground + seabed, crisp 10 m shoreline, level ponds, lakes and rivers. **Use this one outside Hong Kong** | land 30 m, shoreline from vectors, seabed ≈ 460 m |
| `dem_30.tif` f4 | same surface sampled at 30 m, for overviews | as above |
| `dem_hk5.tif` f4 | Hong Kong at 5 m, joined to shoreline, seabed and mainland | 5 m on land, seabed ≈ 460 m |
| `dem_q_30.tif` u1 | quality, see below | |
| `landcover_10.tif` u1 | 1 water 2 trees 3 grass/shrub 4 crops 5 fishpond 6 built-up 7 bare 8 mangrove/wetland 9 tidal flat | 10 m |
| `canopy_4.tif` u1 | tree height in m, no trees on roofs and water | ≈ 1.2 m source, stored at 4 m |
| `albedo_10.tif` 3×u1 | natural colour, dry season | 10 m |
| `land_mask_10.tif` u1 | 1 land 0 water; breakwaters are land | 10 m |
| `water_poly.parquet` | shoreline as polygons (WKB, PRDTM): kind 1 sea 2 river/canal 3 lake/reservoir 4 pond 0 breakwater (subtract from the water) | vector |

## Final versions (frozen, UTC)
| file | written | bytes |
|---|---|---|
| `dem_10.tif` | 2026-12-27 14:20 | 629,583,549 |
| `dem_30.tif` | 2026-12-27 14:21 | 96,957,378 |
| `dem_hk5.tif` | 2026-12-27 14:10 | 405,212,087 |
| `dem_q_30.tif` | 2026-12-25 23:57 | 1,603,806 |
| `landcover_10.tif` | 2026-12-25 23:57 | 42,306,131 |
| `canopy_4.tif` | 2026-12-27 14:35 | 976,436,728 |
| `albedo_10.tif` | 2026-12-25 23:57 | 1,374,792,514 |
| `land_mask_10.tif` | 2026-12-25 23:57 | 4,178,641 |
| `water_poly.parquet` | 2026-12-25 23:57 | 15,066,435 |

Faulty versions were live on 2026-12-25: `dem_10`/`dem_30` 22:27–22:43 and the mainland strip of `dem_hk5` 22:28–22:44 (slopes beside water cut too low), `landcover_10` 22:47–22:57 (water above 40 m shown as bare). Results computed from them must be redone; this includes the `src/ground/all.sh` run of 22:48–22:54, which read the faulty land cover.

## Quality (dem_q_30)
0 Hong Kong official ground; 1 surface model with learned correction, or water level of the surface model; 2 same, built-up area; 3 reclamation younger than the radar data: level estimated (3.5–6 m); 4 seabed interpolated from GEBCO; 5 river depth from depth values mapped in OSM; 6 river depth unknown: placeholder (0.6 m at the bank, slightly deeper in the middle).
Depth contours are only meaningful where q = 4, and there not finer than about 5 m interval; leave them out where q = 5 or 6 and inside harbours.

## Sources
| data | used for | date | licence |
|---|---|---|---|
| Copernicus DEM GLO-30 (surface model, radar) | land outside Hong Kong | 2011–2015 | free, attribution "© DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018 provided under COPERNICUS by the European Union and ESA" |
| Ground of the project generated-hk-twin-game (`data/terrain.hk`; from Lands Department data) | Hong Kong land | see docs/hktwin.md | see docs/hktwin.md |
| Lands Department HKSAR 5 m DTM (CSDI) | land outline, gaps | file 2022 | CSDI / DATA.GOV.HK terms, attribution |
| Lands Department Building Outline, BaseHeight | check | 2026-12 | same |
| CEDD 2020 LiDAR DTM 0.5 m, 9 sample tiles | check | 2020 | same |
| GEBCO_2025 grid (its gaps: 2024, 2026) | seabed | 15″ ≈ 460 m, whole metres | public domain, attribution |
| Overture Maps water, OpenStreetMap (coast, water, breakwaters, depths, summits, land use) | shoreline, levels, classes | 2026 | ODbL |
| ESA WorldCover v200 | land cover base | 2021 | CC BY 4.0 |
| Sentinel-2 quarterly cloudless mosaics (Copernicus L3 MCQ), Q4 2023, 2024, 2025 | colour, wetness | 2023–2025 | Copernicus free data, "contains modified Copernicus Sentinel data" |
| Meta / WRI canopy height v2 | tree height | mostly 2018–2020 images | CC BY 4.0 |
| Global Mangrove Watch v4 | mangrove | 2025 | CC BY 4.0 |
| GWL_FCS30D | tidal flats | 2022 | CC BY 4.0 |

## Method
1. **Bare ground outside Hong Kong.** GLO-30 shows roofs, treetops and viaducts. Its error against the 5 m Hong Kong ground was learned with gradient-boosted trees (`s7e_debias.py`; 1.2 million cells of 30 m; inputs: canopy height, roof share, built volume, bridge share, height above several lower envelopes, slope; no coordinates). The correction cannot exceed what trees, roofs or decks in the cell can add, so small wooded hills in cities stay. Flat districts are then smoothed towards the open cells. 80-odd built-over hills (Penha, Monte, …) are restored where a summit height in OSM confirms the surface model. Built-up ground below 1.8 m is raised softly (excavations and radar shadow in the 2011–2015 data).
2. **Hong Kong.** Ground of generated-hk-twin-game, 1.23 m subtracted; missing piers and quays filled from the nearest ground. Two leftover mounds flattened by hand (Nam Cheong D1, Tin Shui Wai E). Blended with the mainland over 300 m.
3. **Water.** Shoreline from vectors. One level per lake or pond polygon; tidal water at 0 with the seabed below; rivers follow the smoothed level of the surface model. The seabed rises to −0.6 m at the shore over 150 m (Hong Kong 70 m); this strip is a drawing rule, not a survey. Breakwater crests are set to 3.8 m where no survey exists. On built-up shores outside Hong Kong the ground is at most 3 m above the water at its edge and rises no steeper than 45° behind it (fading out 50–100 m from the water), because the 30 m model smears hillsides onto shore roads.
4. **Seabed.** GEBCO, isolated spikes removed, whole-metre steps smoothed. GEBCO_2026 only fills gaps, because it has rectangular patches and blobs in the estuary. Dredged channels appear only as far as GEBCO shows them.

## Checks
**Hong Kong** (heights of `dem_hk5` / `dem_10` minus reference)

| reference | dem_hk5 | dem_10 | before (official 5 m DTM, msl) |
|---|---|---|---|
| 197,616 building base levels: median / half within / 95 % within | 0.00 / 0.07 / 3.0 m | 0.04 / 0.26 / 3.7 m | +1.02 / 1.09 / 7.6 m |
| 287 surveyed station exits: median; more than 2 m off; more than 5 m off | −0.17 m; 42; 19 | −0.18 m; 43; 19 (dem_30) | |

The base levels are partly an input of the Hong Kong ground, so the first row is a consistency check. Independent check against nine CEDD 2020 LiDAR tiles: median −0.26 to +0.33 m in seven tiles, +1.0 and +1.6 m in two wooded ones; the official DTM was +0.9 to +6.7 m there. Most exits more than 5 m off lie on podiums, decks or in cuttings; Kwun Tong C2 is unexplained.

**Learned correction, cross-validated in Hong Kong** (3 km blocks held out; metres, + = still too high)

| class (30 m cells) | 10 % / median / 90 % | mean absolute error |
|---|---|---|
| flat city, roof share 0.05–0.2 | −1.3 / 0.0 / +1.2 | 0.8 |
| 0.2–0.35 | −1.7 / −0.2 / +1.0 | 0.9 |
| 0.35–0.5 | −1.7 / −0.1 / +2.2 | 1.2 |
| above 0.5 | −2.3 / −0.4 / +2.3 | 1.5 |
| city next to hills | | 1.4–2.4 |
| hills | | 2.0 |

The raw surface model is about 10 m too high (median) in the densest class.

**Twenty dense spots per city, before and after.** This shows the change, not the accuracy: there is no official ground in these cities. "Open ground" is the median of the surface model on open cells within 400 m, where there are any.

| medians | surface model | dem_30 before | now |
|---|---|---|---|
| Shenzhen | 12.6 | 8.8 | 4.7 |
| Guangzhou | 10.4 | 5.5 | 6.0 |
| Macau, Zhuhai | 12.2 | 5.9 | 5.0 |

| city | nearest station (distance) | surface model | dem_30 before | new ground | open ground within 400 m |
|---|---|---|---|---|---|
| SZ | 塘朗 (457 m) | 56.6 | 57.5 | 40.3 | 66.2 |
| SZ | 赤湾 (2051 m) | 19.2 | 19.4 | 3.1 |  |
| SZ | 深大南 (355 m) | 4.3 | 6.0 | 3.5 | 8.7 |
| SZ | 宝安中心 (327 m) | 1.9 | 2.0 | 1.5 | 4.6 |
| SZ | 下沙 (506 m) | 13.7 | 8.8 | 6.4 | 8.5 |
| SZ | 南油西 (399 m) | 11.2 | 13.3 | 1.7 |  |
| SZ | 会展中心 (421 m) | 33.4 | 10.5 | 7.3 | 10.3 |
| SZ | 白石洲北 (368 m) | 13.7 | 14.9 | 12.4 |  |
| SZ | 后海 (216 m) | 13.0 | 6.4 | 4.3 | 6.5 |
| SZ | 向西村 (142 m) | 6.4 | 8.8 | 5.1 |  |
| SZ | 宝体 (316 m) | 5.8 | 5.4 | 3.0 |  |
| SZ | 沙尾 (380 m) | 12.2 | 7.9 | 5.9 |  |
| SZ | 大芬 (340 m) | 76.9 | 75.7 | 65.1 |  |
| SZ | 高新园 (453 m) | 2.2 | 3.6 | 2.6 | 6.1 |
| SZ | 南光 (107 m) | 17.2 | 10.2 | 6.6 | 4.1 |
| SZ | 华强北 (139 m) | 17.0 | 11.8 | 11.4 |  |
| SZ | 桂湾 (232 m) | 7.2 | 4.0 | 4.0 | 4.1 |
| SZ | 甲岸 (492 m) | 9.3 | 6.1 | 3.8 |  |
| SZ | 兴东 (300 m) | 20.3 | 19.9 | 18.3 |  |
| SZ | 文汇 (276 m) | 7.3 | 6.8 | 3.2 |  |
| GZ | 花城大道 (415 m) | 2.2 | 2.8 | 1.6 | 1.6 |
| GZ | 广州塔 (65 m) | 10.3 | 4.7 | 6.0 | 4.6 |
| GZ | 燕岗 (477 m) | 39.5 | 7.6 | 17.5 |  |
| GZ | 广钢公园 (545 m) | 22.3 | 8.7 | 10.6 | 9.8 |
| GZ | 市二宫 (728 m) | 16.2 | 4.6 | 6.2 |  |
| GZ | 滘口 (533 m) | 3.0 | 2.3 | 1.7 |  |
| GZ | 石牌南 (292 m) | 9.7 | 6.6 | 3.0 |  |
| GZ | 沙河顶 (631 m) | 21.8 | 23.3 | 18.1 |  |
| GZ | 宝岗大道 (566 m) | 33.6 | 8.8 | 9.6 |  |
| GZ | 林和西 (275 m) | 24.3 | 14.2 | 9.9 | 8.2 |
| GZ | 罗冲围 (345 m) | 10.5 | 3.5 | 3.6 |  |
| GZ | 滨江东路 (284 m) | 9.8 | 4.6 | 2.2 |  |
| GZ | 珠江新城 (365 m) | 5.0 | 3.2 | 1.4 |  |
| GZ | 杨箕 (377 m) | 10.2 | 6.4 | 3.7 |  |
| GZ | 龙口西 (102 m) | 12.2 | 10.3 | 6.5 |  |
| GZ | 芳村 (407 m) | 9.3 | 3.0 | 4.6 |  |
| GZ | 农讲所 (400 m) | 21.4 | 9.4 | 6.1 |  |
| GZ | 棣园 (348 m) | 9.3 | 4.2 | 6.1 |  |
| GZ | 江南西 (242 m) | 8.5 | 7.9 | 3.6 |  |
| GZ | 沙园 (581 m) | 16.8 | 4.4 | 8.5 |  |
| MO_ZH | 路氹東 (197 m) | 11.2 | 8.1 | 5.3 | 5.4 |
| MO_ZH | 新口岸 (505 m) | 2.5 | 2.3 | 1.3 |  |
| MO_ZH | 筷子基 (999 m) | 26.1 | 5.8 | 9.2 |  |
| MO_ZH | 運動場 (610 m) | 5.5 | 6.7 | 4.5 |  |
| MO_ZH | 東方明珠 (704 m) | 25.6 | 2.7 | 5.0 |  |
| MO_ZH | 排角 (274 m) | 24.1 | 4.6 | 1.8 | 5.6 |
| MO_ZH | 南灣 (321 m) | 20.9 | 5.2 | 2.1 |  |
| MO_ZH | 前山 (86 m) | 4.2 | 4.2 | 3.8 | 4.2 |
| MO_ZH | 前山 (836 m) | 7.8 | 6.6 | 5.7 | 7.1 |
| MO_ZH | 路氹西 (351 m) | 5.9 | 5.2 | 4.8 | 5.8 |
| MO_ZH | 市民運動公園 (46 m) | 12.1 | 5.0 | 4.4 | 12.2 |
| MO_ZH | 十字门 (438 m) | -2.7 | 6.0 | 2.0 | 4.9 |
| MO_ZH | 新口岸 (520 m) | 9.9 | 3.2 | 1.7 | 4.3 |
| MO_ZH | 內港 (576 m) | 20.1 | 8.9 | 10.4 |  |
| MO_ZH | 前山 (904 m) | 10.7 | 6.4 | 6.3 | -4.0 |
| MO_ZH | 前山 (1719 m) | 21.8 | 18.8 | 14.3 |  |
| MO_ZH | 柠溪 (3567 m) | 12.3 | 13.0 | 6.0 |  |
| MO_ZH | 西灣 (161 m) | 31.4 | 14.8 | 32.4 | 3.9 |
| MO_ZH | 馬會 (164 m) | 27.7 | 28.7 | 20.3 | 4.4 |
| MO_ZH | 拱北 (507 m) | 13.8 | 4.5 | 4.9 | 4.6 |

Yangang (Guangzhou, 7.6 → 17.5 m) is a real low rise (Yanzigang, Shigang, Fenggang): the surface model shows 15–18 m on open spots such as the station exits and the stadium. The spot itself lies under a tower group and is probably still 2–4 m too high.


## Mapped land that is open sea

Checked 2026-12-25 after Macau's New Urban Zone Area D turned out to be water. Areas of land cells that read as water at 40 m in Q4 2025 and in at least two of the quarters Q4 2023, 2024, 2025 (near-infrared below 700 x1e-4, NDWI above 0.1), lie within 40 m of the sea and are larger than 1.5 ha: 109, together 2,610 ha. All were viewed at 10 m in natural colour (2024, 2025) and near-infrared. Eight are open water without a dyke and became sea (157.8 ha, 15,775 cells):

| Area | lon, lat | ha | near-infrared 2025 / 2024 (x1e-4) |
|---|---|---|---|
| Macau, New Urban Zone Area D | 113.5551, 22.1694 | 57.8 | 134 / 182 |
| Outside the pond dykes, two parts | 114.8858, 22.7285 | 68.2 | 140 / 221 |
| Bay outside a sea dyke | 113.2875, 22.0159 | 12.8 | 228 / 243 |
| Basin behind a mole, 120 m opening | 113.4703, 22.0948 | 5.6 | 273 / 274 |
| Water beside greenhouse ponds | 114.8067, 22.8096 | 4.4 | 303 / 381 |
| Island cove | 113.1575, 21.8732 | 3.4 | 124 / 158 |
| Shore behind fish rafts | 114.9530, 22.6964 | 2.9 | 185 / 151 |
| Shore strip | 114.9732, 22.6922 | 2.6 | 57 / 70 |

- Outlines: `src/terrain/sea_corrections.geojson`, applied by `s2_water.py patch`, so a rebuild keeps them.
- Changed: `land_mask_10`, `landcover_10` (class 1), `dem_10`, `dem_30`, `dem_q_30` (4, or 6 where GEBCO has no usable depth), `albedo_10` (smoothed water colour), `water_poly.parquet` (kind 1), and `waterkind_10.tif`, `q30.npy`. The seabed is GEBCO as everywhere else and eases to the shoreline over 150 m, so depths in sea cells within 150 m of the areas changed as well. A comparison cell by cell found no other change.
- Left as land: fishponds and other basins behind dykes, mudflats, and visible fill. None of the 109 needed a change in Hong Kong. The basin on Guishan island (113.7979, 22.1709, 3.9 ha) holds water in both years but has a gate that was closed in 2024, so it stays.
- The water at 114.8067, 22.8096 is shallow, with mudflat patches at its northern edge; where the shoreline runs there depends on the tide.

## Edge extension (data/staging_edge)

The rotated overview and wall sheets reach past the main grid. `data/staging_edge` holds the same rasters under the same names with a larger extent: x −158520…135000, y −135540…120000 (10 m: 29,352 × 25,554; 30 m: 9,784 × 8,518; 4 m: 73,380 × 63,885). The extent is a multiple of 60 m from the old origin, so all old cells keep their place; their values were unchanged when the strips were joined (`s11c_check.py` compares every cell) and have had the same repairs since (sections on spikes and shores). `dem_hk5.tif` needs no extension, `water_poly.parquet` already reaches past the new edge.

| file | written (UTC) | bytes |
|---|---|---|
| `dem_10.tif` | 2026-12-27 14:07 | 666,675,835 |
| `dem_30.tif` | 2026-12-27 14:20 | 102,832,820 |
| `dem_q_30.tif` | 2026-12-26 05:13 | 1,636,942 |
| `landcover_10.tif` | 2026-12-26 08:07 | 43,595,545 |
| `land_mask_10.tif` | 2026-12-26 05:11 | 4,361,409 |
| `canopy_4.tif` | 2026-12-27 14:28 | 1,030,714,534 |
| `albedo_10.tif` | 2026-12-26 08:08 | 1,165,773,570 |

Quick-looks: `out/preview/terrain_edge_sw.png`, `terrain_edge_se.png`, `terrain_edge_albedo.png`; red ticks mark the old edge.

- **Method:** `s11_edge.py` runs the same steps with the same sources on two strips (west of x −144000, south of y −114000) that overlap the main grid by 6 km. `s11b_merge.py` joins them. In the overlap, more than 50 m inside the old edge, the strips give the finished heights again: median difference −0.1 m, 98 % of the land cells within 1.4 m.
- **At the old edge** the difference between main grid and strip is carried outwards and fades: heights within 60 m (single cells) and 600 m (smoothed), seabed and rivers up to 3 km, colour over the smoothed overlap. Steps across the old edge are as large as between ordinary neighbours beside it.
- **Sentinel-2:** the strips need four more tiles south of y −130000 (49QFD, 49QGD, 49QHD, 50QKJ). The west strip was computed without them; it has only open sea there.
- **Lakes across the edge** keep the level of their old part if the two differ by up to 1 m. Seven differ by more, because the old grid saw only a small arm of them; there the water surface slopes to the old level within 300 m of the edge. The largest is a reservoir at x −150000, y −101400 (28.5 m against 34.0 m).
- **Differences from the main grid:** the building footprints of the first download began at longitude 112.30, so main-grid cells west of x −145000 have no roofs in the tree and land cover masks, while the new strip has them. `dem_q_30` shows it as more cells of class 2 west of x −150000. Built heights in the strip (used only to correct the surface model) are estimated from the roof share. The corner of both strips is blended by direction.
- **Inputs:** `bld_w.parquet` (longitude 112.10–112.36, latitude 21.60–24.02) and `bld_s.parquet` (112.10–115.10, 21.60–21.92) are Overture buildings, release 2026-12-16.0; `chm_tiles.parquet` is `tiles.parquet` of `us-west-2.opendata.source.coop/tge-labs/meta-chm-v2/`. For each strip, `osmium extract -s smart` with the same boxes, then `lc.geojson` as below, `riv.geojson` from `w/waterway=river`, `bridge.geojson` from `w/bridge`. All deleted after the run.

## Spikes and pits in Hong Kong (repaired 2026-12-26)
`dem_hk5` had needles, pits and sharp cones, and part of them were in `dem_10` and `dem_30`. `src/terrain/s8b_hkfix.py` repairs them after `s8_dem.py`. `data/staging_edge/dem_10.tif` (20:34) and `dem_30.tif` (20:35) carry the same repair.

| cause | repair |
|---|---|
| Streams took their level from the 30 m surface model, not from the ground beside them (Kwai Chung needles; Tuen Mun and Shing Mun rivers 8–10 m too high) | level from the banks |
| Ponds under 50 m² had no level and fell to 0 m (pits up to 90 m); some reservoirs lay above most of their shore | level from the shore; ponds of up to 400 cells that are mapped across a slope follow the ground |
| Slivers without official ground at quays and cliffs pulled in the 30 m model over 60 m | filled from the ground beside them |
| Road and path corridors of the project ground (`hk_ground_5m_hkpd.tif`) cut or heaped far from the official 5 m model (the Peak, Ocean Park, Castle Peak, Quarry Bay) | official model with a transition of 35 m |
| First land cell on a cliff counted as water, so that water climbed the cliff | lowered to the water level |
| Mainland strip along the land boundary stepped by up to 170 m | faded into the surface model |

The official model is not taken blindly. It carries bridge decks and podiums as ground and lacks at least one hill (Signal Hill, Tsim Sha Tsui). Decks are removed and replaced by a smooth surface that never lies above the deck. In towns the project ground stays unless its own unsupported steps clearly outnumber those of the official model. Flat official ground is not used where the 30 m surface model shows a hill.

**Test over all of Hong Kong** (a step is unsupported if neither the project ground nor the official model has as much relief within 10 m):

| cells | before | after |
|---|---|---|
| unsupported step over 15 m | 2,501 | 10 |
| unsupported step over 8 m | 8,739 | 91 |
| any step over 15 m (rest: sea cliffs, quarries, cuttings) | 38,413 | 7,184 |
| more than 15 m from the official model and from the project ground | 204,734 | 194,421 |

The last row is mostly one area beyond the land boundary (about 172,000 cells), where both sources end. The 10 cells left are on a sea cliff at 69620, −63054. The ground at 287 station exits is as close to the official exit levels as before (median 1.17 m, was 1.18); none is worse by more than 0.3 m.
1.18 million cells changed (about 30 km²), 0.97 million of them by more than 1 m. All other cells kept their value. `dem_10`: 0.75 million cells, 0.38 million by more than 1 m; `dem_30` is still `dem_10[1::3, 1::3]`.

Kept in `data/raw/terrain/hkfix`: `change_5m.tif` (new minus old height), `cause.tif` (1 stream, 2 pond, 3 sliver, 4 official model used, 5 cliff cell, 6 boundary strip), `places.json` (all places before and after: cells, steps, differences, PRDTM), `tiles.json` (changed map tiles).

## Shores, ponds and jetties outside Hong Kong (repaired 2026-12-26)
Outside Hong Kong `dem_10` had steps that the 30 m surface model does not show, nearly all beside water. Main cause: under water the ground was carried on from the hillsides, and at the shore it overshot, up to 116 m above the surface model. `src/terrain/s8c_mainfix.py` repairs it. There is no second ground model here; the 30 m surface model is the referee, because ground cannot stand above it.

| what | rule | cells (10 m) |
|---|---|---|
| shore | up to 100 m from the water the ground is at most 1 m above the surface model; new land that the surface model does not know: at most 6.5 m above the water. Applied where the shore was more than 6 m too high (new land: 2.5 m) | 1,957,777 |
| first land cell on a cliff that is drawn as water | lowered towards the water, as in Hong Kong | 50,446 |
| ponds and lakes (525 polygons) | new level where the shore and the surface model both contradict the old one; ponds drawn inside other water take its level | 14,453 |
| streams | lowered to the banks where both sources agree; never raised | 5,046 |
| breakwaters and jetties | crest 3.8 m or the surface model instead of the height of the hill behind them | 207 |

Step test, cells of `dem_10` outside Hong Kong whose largest step to a neighbouring cell exceeds the height range of the surface model over 70 m:

| by more than | before | after |
|---|---|---|
| 5 m | 224,933 | 34,823 |
| 12 m | 53,933 | 6,783 |
| 20 m | 16,480 | 3,233 |

203 km² changed, 163 km² of it by more than 3 m. The same values are in `data/staging_edge`; its strips outside the main grid are not repaired. `dem_hk5` changed in 11,938 cells of southern Shenzhen; nothing inside Hong Kong or within 150 m of it.
**Summits:** of 5,468 checks against OSM points with a height, one lost more than 5 m: the reef 火烧排 at 80027, −40185 (OSM 10.4 m, before 67.6 m, now 6.5 m).
**Left as it is, because nothing decides:** rivers far below their banks (real gorges that the surface model smears over), and ponds in which the surface model shows no flat water. Islets that the surface model lacks are at most 6.5 m high.
In `data/raw/terrain/hkfix`: `change_main_10m.tif` and `change_main_5m.tif` (new minus old height), `mainlev.json` (new pond levels), `main_10`, `main_5` (changed cells with cause), `tiles_main.json` (map tiles with a change of more than 1 px; `strong`: clearly visible).

## Lines across rivers (corrected 2026-12-27, live since 14:33 UTC)
Many rivers showed a line from bank to bank: on one side the water was drawn with an estimated bed (at least 0.6 m deep), on the other at its water level (at least 0.1 m above the sea), so the colour changed and the jump was shaded like a step. It comes from the last step of `s8_dem.py`, which gives each water cell either its bed or its level, with nothing in between. `src/terrain/s8d_joints.py` takes the jump out.

- **Rule:** before the joint the bed rises to the surface over 500 m (longer in deep channels, up to 1,500 m), measured through the water; behind it the water level falls to the sea level over 250 m. Both fade out towards measured depths and towards steps between two water levels.
- **Unchanged:** land, every depth from GEBCO or OSM (`dem_q_30` 4 and 5), and the map sheet hk-harbour.
- **Left alone:** joints shorter than 30 m, with a dam, weir, lock, sluice, waterfall or dyke mapped in OSM within 35 m, with land between the waters, beside a measured depth, in sea deeper than 3 m, or with a water level above 1.5 m.
- **Looked at one by one:** 20 joints with a level above 1.5 m and 51 steps between two water levels. Where a line was visible and neither OSM nor the Sentinel-2 image shows a structure, it is corrected too: 11 and 4 places, listed in `src/terrain/joints_reviewed.json`. Of the others, 28 have something real there (mostly pond dykes and field roads), 28 show no disturbing line.

| grid | joints corrected | cells changed |
|---|---|---|
| `dem_10` (larger extent) | 196 | 247,392 |
| `dem_hk5` | 21 | 115,821 |

The heights beside such a joint are drawn for a smooth picture. They are neither measured depths nor real water levels; `dem_q_30` still says 6 (unknown) for the bed. No step between two water cells grew by more than 1 m.
**Still visible:** a weaker line at 17958, −41788, where the seabed beside it is measured; faint pale bands at 19075, −39915, 19125, −40585 and 19065, −40745. The Sentinel-2 image has 10 m cells, so a small weir that OSM lacks could have been missed.
In `data/raw/terrain/joints`: `dem_10.npz`, `dem_hk5.npz` (row, column, old and new height), the same names as `.json` (every joint with the decision), `tiles.json` (map tiles to redraw), `test/` (comparison pictures, `remaining_20.jpg`, `remaining_51.jpg`). The old values in the `.npz` files give back the grids of 2026-12-26 exactly; the two old `dem_30.tif` are in `data/old_grids_2026-12-27` until the first new tiles are checked.

## Known weaknesses
- Outside Hong Kong there is no official ground to test against. The numbers above are cross-validated inside Hong Kong; Guangzhou and Shenzhen can differ. OSM heights in the mainland cities are too few and too inconsistent to serve as a check.
- Terrain outside Hong Kong cannot show anything smaller than about 30–60 m: no embankments, terraces or street-level steps. Earthworks after 2015 are missing except for mapped reclamation.
- Seabed detail is about 460 m. Victoria Harbour, typhoon shelters and quay walls are not resolved.
- Natural steep shores (southern islands, mountain reservoirs) can still show a wall of about 10–20 m at the water line, in places more, where the mapped coast and the radar model are offset.
- Two or three small hilltops in Macau (Monte, Mong Há) have a dimple about one cell (30 m) wide.
- Wooded islets in Nam Van lake (Macau) are mapped as such in OSM; they are not errors of the water layer.
- `albedo_10`: thin cloud shadows and bluish shaded slopes are reduced, not gone. Water colour is smoothed (160 m) and is not a measurement.
- Water levels of the smaller ponds are derived from the bank and can be off by 1–2 m.

## Blocked or unusable
- `open.hkmapservice.gov.hk` (refused by the network proxy, HTTP 403): iB20000 vector map, may contain submarine contours: `https://open.hkmapservice.gov.hk/OpenData/directDownload?productName=iB20000&sheetName=Fullset_Seamless&productFormat=FGDB`
- `extensions.duckdb.org` (refused): DuckDB spatial extension; not needed in the end.
- `bulkdata.csdi.gov.hk` works, but at about 10 kB/s per connection. The full CEDD 2020 LiDAR set (3,253 tiles, about 18 GB, `https://bulkdata.csdi.gov.hk/cedd/lidar/2020dtm/<file>`) was therefore not loaded; only sample tiles.
- Not tried, because not on the list of allowed hosts: `www.landsd.gov.hk` (`/landsd_psi_data/SMO/data/Whole_HK_DTM_5m.zip`, same DTM as CSDI), `sdportal.cedd.gov.hk` (LiDAR portal).
- No open bathymetry for Hong Kong waters was found on CSDI or DATA.GOV.HK by title search.

## Rebuild
`s1_fetch_base.py`, `s2_water.py`, `s2_water.py patch`, `s4_buildings.py`, `s5_canopy.py`, `s6_aux30.py`, `s6b_vol30.py`, `s7_hk5.py`, `s7b_osm_depth.py`, then `s8_dem.py` (steps decks30 base ground hkclean fields fields2 grids hk5; name single steps to run only those), `s10_landcover.py`, `s9_albedo.py balance`, `s9_albedo.py render`. Quick-looks: `preview.py`, `quick.py`.
After every run of `s5_canopy.py`: `src/ground/canopy_gaps.py` (`fill`, `write`), otherwise the holes in the tree heights come back (`docs/ground.md`, section "Holes in the tree heights").
After a change of buildings or bridges: `s6b_vol30.py`, then `s8_dem.py decks30 base ground fields fields2 grids hk5` (about 1 h).
After every `s8_dem.py … hk5` the Hong Kong repair has to run again: `s8b_hkfix.py prep`, `decks`, `base`, `hk5`, then `d10 data/derived` and `d10 data/staging_edge` while the unrepaired `dem_hk5.tif` is still in place (or linked as `WORK/old_hk5.tif`). It writes new files beside the old ones; swap them by rename. `HKFIX` sets the work folder WORK; delete `WORK/ground.tif` after a change of the rules. About 30 min, 2.8 GB of memory.
Then the rest of the region: `s8c_mainfix.py levels`, `calc data/derived/dem_10.tif 10`, `calc data/derived/dem_hk5.tif 5`, `apply IN OUT NAME` for the two files and for `data/staging_edge/dem_10.tif`, `d30 DIR` for both folders; swap by rename. No copies of the versions before a repair are kept: `s8_dem.py` makes the unrepaired grids again, the two repair scripts the rest, and new minus old height is in the `change_*.tif` files. Those three files are also read by the lamp scripts (`src/lumen/ground_shift*.py`) and must stay. Delete `WORK/main_10` and `WORK/main_5` before a new calculation. About 30 min, 2 GB of memory.
Then the lines across rivers, always from grids without this correction: `s8d_joints.py calc IN data/staging_edge/land_mask_10.tif data/staging_edge/dem_q_30.tif NAME` for `data/staging_edge/dem_10.tif` (NAME `dem_10`) and `data/derived/dem_hk5.tif` (`dem_hk5`), `s8d_joints.py apply IN data/staging_water/NAME.tif NAME` for both, then `s8e_swap.py check`, `build`, `go`, `verify`. Create `data/staging_water` first, and move an older `data/old_grids_2026-12-27` away. `s8e_swap.py` makes the smaller `dem_10` and both `dem_30` from the larger one. `barriers.geojsonl` (below) must exist. About 15 min, 4 GB of memory.
`s7c_hkground.py` is an unused alternative for Hong Kong (official DTM corrected with building base levels).

`s9_albedo.py fix` runs once after `render` (not twice on the same file): removes two brightness seams inside the source mosaics (north of Boluo and of Zhaoqing, steps of 0.004–0.006 reflectance in blue), damps the blue cast of shaded forest and gives small waters the colour of the nearest water with an estimate. `s10b_breakwaters.py in.tif out.tif` runs after `s10_landcover.py` (2,887 cells, water to bare).
The correction model is trained by `s7d_hktwin.py`, `s7g_truth.py`, `s7f_fit.py`; the table of dense spots comes from `check_spots.py`.
Edge strips: `s11_edge.py run WORKDIR w`, `… s`, the same with `colour`, then `s11b_merge.py WORKDIR heights classes colour` and `s11c_check.py`. Repeat them after any change of the main rasters.
After a new `dem_30.tif` or `landcover_10.tif`: `src/ground/all.sh data/raw/osm/prd.osm.pbf skip-areas` (`src/ground/build.py` reads both).

## Deleted raw and intermediate files
All in `data/raw/terrain`, deleted on 2026-12-25 to free disk.

| file | get it back with |
|---|---|
| `hk5/Digital Terrain Model.tif` (498 MB) | unpack `hk5/dtm5.zip` (kept) in `hk5/`; origin `https://static.csdi.gov.hk/csdi-webpage/download/common/e9a836d098a3a9ccf55a7f61f69a93e71923c722fb94ddf7b36be83a67b99140` |
| `hk5/lt/*.tif` (LiDAR check tiles 11NE14D, 11NE18D, 11NW19A, 11SE19A, 11SW7C, 6NW10C, 7NW18C, 7SE11C, 9SE18D) | `https://bulkdata.csdi.gov.hk/cedd/lidar/2020dtm/<file>`; names in `hk5/lidar_idx.geojson` (kept) |
| `s2_2023Q4_40.npy`, `s2_2024Q4_40.npy`, `s2_2025Q4_40.npy` | `s3b_quarter40.py 2023/Q4` and so on (network); 2024 is needed by `s9_albedo.py` render and fix |
| `hk5_twin.tif` | `s7d_hktwin.py` from `data/raw/hktwin/hk_ground_5m_hkpd.tif` |
| `ground30s.npy`, `near30.npy` | `s8_dem.py ground` |
| `land_c30.npy`, `z30.npy` | `s8_dem.py fields` |
| `bed_c30.npy`, `riverlevel_c30.npy`, `tidal30.npy` | `s8_dem.py fields2` |

So a new build of the final rasters starts at `s8_dem.py ground fields fields2 grids hk5` (about 20 min, offline).

## Inputs cut from the OSM extract (`data/raw/osm/prd.osm.pbf`)
Each: `osmium tags-filter prd.osm.pbf <tags> -o x.osm.pbf`, then `osmium export x.osm.pbf -f geojson -o <file>`.
- `breakwaters.geojson`: `nwr/man_made=breakwater,groyne,pier`
- `osm_ele.geojson`: `nwr/ele`
- `barriers.geojsonl` (`-f geojsonseq -x print_record_separator=false`): `nwr/waterway=dam,weir,lock_gate,sluice_gate,floodgate,waterfall nwr/man_made=dyke,groyne nwr/embankment=dyke`
- argument of `s10_landcover.py` (add `--geometry-types=polygon`): `nwr/natural=wetland,beach,shoal,sand,bare_rock,mud nwr/landuse=aquaculture,salt_pond,farmland,orchard,paddy nwr/water=fishpond,salt_pool nwr/wetland nwr/place=islet`

GEBCO grids (`gebco2024.npy`, `gebco2025.npy`, `gebco2026.npy`, kept): cut from the mirror `us-west-2.opendata.source.coop/ausantarctic/gebco`.
