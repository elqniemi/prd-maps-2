# Module ground – areas, lines, points, big bridges

Code: `src/ground/extract.py` (OSM pbf → parquet), `classes.py` (class enumeration), `bridges_src.py` (big-bridge data), `build.py` (npy output), `deckfix.py` + `bridge_overrides.json` + `clearance.json` (bridge corrections), `hktwin_dec.py` (reader of the official Hong Kong packs), `hkstreet.py` (Hong Kong street layer), `hkmerge.py` (official Hong Kong data into ln_/pt_), `detail.py`, `gendoc.py` (this file).
Rebuild everything in the right order: `src/ground/all.sh <osm.pbf>` (about 5 min, up to 3 GB; do not run it beside another heavy job). Abutment heights depend on the terrain: rerun after a new `dem_30.tif`.

## Sources
- OpenStreetMap planet extract of 2026-12-20 for lon 111.9–115.6, lat 21.4–24.4 (all tags). Licence: ODbL 1.0 – attribution "© OpenStreetMap contributors".
- `dem_30.tif` (terrain module) for bridge abutment heights.
- Hong Kong surveys, taken from the compact packs in the project (docs/hktwin.md): Highways Department (pavement, street-name plates, trees, lamp posts, channels, gullies, manholes, planters), Transport Department (Traffic Aids Drawings v2: lane paint, crossings, signals, railings), Lands Department (3D pedestrian network, iB1000 walls and fences, 3D-BIT00 decks), Leisure and Cultural Services Department (park trees). DATA.GOV.HK terms: free re-use, attribution to the HKSAR Government as owner of the IP.
- Big-bridge spans, tower tops and deck heights: published figures (see `src/ground/bridges_src.py`); tower positions in Hong Kong from the LandsD Building Outline (official outlines of the tower legs).

## Files (data/derived)
- `ar_items.npy` structured `x0,y0,x1,y1 f4 | ring0 u4 | nring u2 | cls u1 | pr u1 | area f4 | h f4 | layer i1 | seed u4 | q u1`; `ar_rings.npy` u4 [M,2] (vertex start, count; first ring outer CCW, holes CW, open), `ar_verts.npy` f4 [K,2].
  **Items are already in painter's order** (`pr` ascending, then large before small): draw them in index order. `h` only for storage tanks (47) and tagged piers.
- `ln_items.npy` structured `x0,y0,x1,y1 f4 | cls u1 | width f4 | layer i1 | flags u1 | lanes u1 | v0 u4 | nv u4 | h f4 | seed u4`; `ln_verts.npy` f4 [K,3] x,y,z.
  flags: 1 bridge, 2 tunnel, 4 one-way, 8 watercourse centreline that already lies in mapped water (skip when drawing), 16 viaduct, 32 stair or approach ramp that joins a footbridge (z filled, draw as stair/ramp slab on supports), 64 embankment (with 1: raised road on fill, no piers), 128 cutting (with 1: road below the 30 m terrain, z filled; a renderer that keeps lines above the terrain shows it on the surface). z = absolute deck height for bridges, NaN = drape on terrain (~400 odd bridges such as pipelines and dams stay NaN; tunnels are also NaN: draw dashed or hide). Bridge vertices are at most 20 m apart. `h` = tagged height (walls, tree rows, power lines), 0 unknown.
  Items sorted by 2 km tile of the bbox centre.
- `ar_tiles.npy` / `ln_tiles.npy` i8 [120,143,2] = (start,count) into `ar_tileidx.npy` / `ln_tileidx.npy` (u4 item indices): every item is listed in **every** 2 km tile its bbox touches (area indices ascending = draw order).
- `pt_items.npy` structured `x f4 | y f4 | cls u1 | h f4 | seed u4` (h: tagged height; for peaks the elevation).
- Wind turbines (`windfix.py`): class 9 = large turbines, `h` hub height and `pt_attr.len` rotor diameter, 80/100 m on land, 100/155 m offshore, 110/158 m for turbines tagged 7 MW (all estimates, q 2). Class 42 = small turbines: `sub` 0 vertical axis on a roof (5 m, rotor 2.4 m), `sub` 1 on the ground in parks and on Town Island (10-12 m).
- Names: `ar_names.parquet`, `ln_names.parquet` (all lines: osm way id, name, name_en, ref, bridge_name), `pt_names.parquet`.
- `bridges.json`: big bridges for modelling – type, main span, pylons (lon/lat + PRDTM x/y, top in m above sea level, shape, pos_q, h_q), cable planes, deck height, anchorages, status, item ids of the LandsD tower outlines (`bld_csuid`).

Rail classes 24 and 25 belong to the rail module (its alignments are better); they are included only as a fallback and should be skipped when `rail.json` is loaded.
Sea, tidal water and land/sea boundary come from the terrain module (`land_mask_10.tif`, `dem_30.tif`); there is no sea polygon here.

## Method and quality
- Widths: `width` tag, else lanes × 3.4–3.6 m + shoulders, else class default (table below).
- Bridge decks (estimated, q 2, except documented spans): graph per mode (road, foot, rail, taxiway) of all bridge segments. Abutments (nodes shared with a non-bridge way) are fixed to the terrain; between them a straight interpolation is raised to a clearance of 6.5 m + 7 m per extra layer above ground (foot 5.8/5.5, rail 8/7.5; +3.5 m over water) with a maximum grade of 4.5 % (foot 12 %, rail 2.2 %), 3 % next to documented spans; then smoothed.
- Documented main spans fix the deck to the published height; sea viaducts get a base height (HZMB 16 m, Shenzhen–Zhongshan 20 m …).
- River bridges: the deck in the middle of a water crossing of 90 m or more = water level + 2.3 m flood reserve + navigation clearance + girder depth (2.2 m, 3.2 m above 450 m span). Clearance: published where found (`clearance.json`, each entry with source and q), 22 m on the West River trunk, else from the width of the water (2.5 m at 90 m to 18 m at 1.5 km). Approach ramps up to 6 % (rail 1.8–2.2 %).
- Level of stacked bridges = number of mapped bridges really crossed underneath, not the bare `layer` tag.
- Long-span bridges with a landmark model: the deck level is set per bridge (`bridge_overrides.json` → `shared_deck`: Fulong Xijiang, Haiyin, Hedong, Huangpu N, Jiefang, Liede, Mingzhu Bay, Panyu, Panzhong, Xinguang, Yajisha, Dongping, Honghe, Nobre de Carvalho, Shenzhen Bay; `bridges_src.py`: Sai Van, Friendship, Macau Bridge), flat over the main span, 3 % ramps, up to 6 % where the bridge is short; source and q in each entry, table in `docs/landmarks_gz.md`. On the upper West River the flood reserve is larger than 2.3 m (highest navigable level 11.5 m at the Zhuhai–Zhaoqing railway bridge, 4.2 m at Wudou Bridge on the Dongping waterway); used for Fulong and Dongping only, so Jiujiang and Jiangshun may be some metres too low (q 2).
- Tsing Ma, Kap Shui Mun, Ting Kau, Stonecutters: road surface of the official LandsD 3D map mesh every 20 m (`official_decks.json`, q 0), put in by `hkmerge.py lines`. Mid-span: Tsing Ma 76.1 m, Kap Shui Mun 57.7 m, Ting Kau 71.6 m, Stonecutters 86.3 m. Service lanes and railway of the two double-deck bridges 6.2 m below (estimated).
- `lay` (Haixin footbridge: given height along the axis), `lower_deck` (Sai Van enclosed lanes 6.2 m below the upper deck), `steep_ramps`: last corrections in `deckfix.py`.
- Gradient limit (`gradefix.py`, last height step): motorway 6 %, trunk 8 %, primary 10.5 % on bridges and their ramps; slip roads and minor roads keep their own gradient. Linear program per connected area: smallest sum of height changes, weighted by length; shared end points stay shared; published decks, surveyed long spans and decks over water stay, 5.8 m clearance is kept at crossings where it was there before. Heights that meet the limit are not touched. Where a deck ended at a bare abutment 4 to 8 m above the ground, the adjoining ground way is split and its raised part becomes an embankment (flags 1|64; plain bridge above 8 m), a sunken part a cutting (1|128). About 7 km of cuttings lie more than 20 m below the terrain model, mostly mapped bridges on ridges, where the terrain model is wrong or older than the road; they stay cuttings, because no tunnel is mapped there. Ground parts may keep terrain slopes up to 11.5 %. All results of this step are estimates (q 2). `refit` in `bridge_overrides.json`: Stonecutters, Tsing Yi approach, where the survey fit had dropped onto the hillside before the Nam Wan Tunnel portal (now straight between the sound ends).
- Left over: 46 motorway places (0.7 km), 10 trunk (0.2 km) and 3 primary (40 m) steeper than 12 % over 30 m, where a ramp returns to steep 30 m terrain; before the step it was 433, 217 and 233 places. A second pass gives such places 600 m instead of 160 to 300 m to level out. Ground roads away from bridges are draped on the terrain and not checked.
- New sea (`src/terrain/sea_corrections.geojson`, terrain module): `build.py` cuts land areas and roads on the ground with these outlines (Macau Area D and seven smaller places); water, tidal flats, piers, dams and bridge decks stay.
- Parallel carriageways of one named bridge, less than 40 m apart and on the same layer, get one common height (`deckfix.py`). Pairs more than 1 m apart away from the abutments: 62,696 before, 484 after. The rest are motorways on slopes where one carriageway stands on the ground; list with maximum difference per bridge: `data/raw/ground/parallel_decks.json`.
- `bridge_overrides.json`: Honghe Bridge straightened between the pylons (Sentinel-2), Jinhai Bridge road and railway on one deck at 30.2 m.
- Pylons of the big mainland bridges: measured on Sentinel-2 (pos_q 1).
- Storage tank heights without tag: 0.55·√area, 5–18 m (estimated).
- OSM completeness: mainland service roads, footpaths and minor water are thinner than in Hong Kong/Macau.


### Racecourses (corrected 26 December 2026)
`leisure=track` with `sport=horse_racing` or `equestrian` and no hard surface is mown turf: class 3, the look of a golf fairway, without lanes or markings. A mapped sand or dirt surface gives class 12 (sand colour). Before, these tracks were class 7 (running track) and came out orange-red.
Nine items were changed in place in `data/derived/ar_items.npy` and `data/staging_edge/ar_items.npy`: 232600 and 232879 (Sha Tin), 232602 (Happy Valley), 232601, 232614, 232765, 232774 (Conghua), 232812 (Shenzhen), 233865 (Macau, Taipa, 113.549 E 22.156 N). Only `cls` changed; `pr`, order, file size and **file date** stayed the same, so programs that compare file dates do not notice. No surface is mapped for any of the nine: turf is the rule, not a survey, also for the inner sand tracks of Sha Tin.

## Street-level detail for the 1:5 000 sheets (`detail.py`)
Parallel files: row i belongs to item i of the main file; the main dtypes are unchanged.
- **`ln_attr.npy`** (‖ `ln_items`): `oneway i1` (1 along the line, −1 against, 0 two-way) · `lanes_f u1`, `lanes_b u1` lanes along / against the line · `lanes_src u1` (1 tagged, 0 class default) · `turn_f u4`, `turn_b u4` turn arrows, 4 bit per lane, lowest nibble = leftmost lane in driving direction (1 left, 2 through, 4 right, 8 merge/U-turn; 0 = none) · `sidewalk u1` (0 unknown, 1 none, 2 left, 3 right, 4 both, 5 mapped separately) · `surface u1` (1 asphalt 2 concrete 3 paving 4 unpaved 5 wood 6 metal) · `covered u1` (roofed walkway) · `conveying i1` (escalator/moving walkway: 1 along, −1 against, 2 reversible) · `steps u2` tagged step count · `sub u1` · `drive_left u1` (1 = Hong Kong and Macau, 0 = mainland) · `lit u1` (1 yes, 2 no).
  `sub`: footways 10 + crossing kind (10 unknown, 11 unmarked, 12 marked, 13 zebra, 14 signals, 15 signals + zebra), 20 traffic island, 21 sidewalk; walls (cls 40/41) 1 wall 2 fence 3 hedge 4 retaining wall 5 city wall; cls 46: 1 roller coaster 2 water slide.
- **`ar_attr.npy`** (‖ `ar_items`, filled for pitches, courts, tracks, pools, playgrounds, helipads): `sport u1` · `surface u1` (1 grass 2 artificial turf 3 asphalt 4 concrete 5 tartan 6 acrylic 7 clay 8 sand 9 wood) · `rot f4` direction of the long axis (degrees counter-clockwise from E) · `L`, `W` metres of the minimum rectangle · `hoops u1` · `lit u1`.
  `sport`: 1 basketball 2 soccer 3 tennis 4 badminton 5 running 6 volleyball 7 athletics 8 multi 9 table tennis 10 futsal 11 golf 12 skateboard 13 baseball 14 bowls 15 gateball 16 cycling 17 roller skating 18 equestrian 19 horse racing 20 handball 21 shooting 22 archery 23 beach volleyball 24 softball 25 pickleball 26 field hockey 27 cricket 28 five-a-side 29 rugby 30 swimming 31 padel 32 climbing 33 fitness 34 other.
- **`pt_attr.npy`** (‖ `pt_items`): `dir f4` degrees counter-clockwise from E, NaN unknown · `len f4`, `wid f4` metres · `sub u1` · `q u1`.
  Crossings (21): `dir` = direction of the road, `len` = road width to be crossed, `wid` = band width (4 m / 3.6 m, assumed), `sub & 15` = 0 unknown 1 unmarked 2 marked 3 zebra 4 signals 5 signals + zebra, `sub & 16` = refuge island. Trees of a mapped row (22): spacing 7 m assumed (q 2). Traffic signals (24): `dir` = driving direction when one-way. Metro/rail entrances (25/26): `dir` = way in (into the stair or passage), `sub` 1 step-free, 2 escalator, 4 direction known. Bus stop (28) `sub` 1 = shelter, `dir` along the road. Gate (32) `sub` 1 = lift gate. Playground (34) `sub`: 1 slide 2 swing 3 structure 4 sandpit 5 climbing frame 6 springy 7 seesaw 8 roundabout 9 basket swing 10 zip wire 11 playhouse. Cranes (8 node, 40 outline: `dir`,`len`,`wid`) `sub`: 1 portal 2 gantry 3 floor-mounted 4 tower 5 travel lift 6 ship-to-shore. Advertising (37) `sub`: 1 billboard 2 board 3 totem 4 screen 5 sign.
- **`entrances.parquet`**: metro and rail entrances: `i` (row of pt_items), x, y, kind, `ref` (exit letter/number as mapped), name, `station_near` (nearest mapped station within 700 m, q 2), `dir_in`, level.
- Real vs assumed: positions, kinds, exit refs, sports, surfaces, turn lanes are mapped (OSM). Assumed: lane counts where `lanes_src` = 0, crossing band width, tree spacing in rows, all walkway deck heights.
- Footbridges: deck aims at 5.2–5.6 m above every road crossed (reached at 82 % of 10,881 crossings within 0.7 m; the rest end too close to the road for a plausible slope, median of all 5.2 m); road bridges over roads: median 6.5 m, 18 % below 4.5 m, mostly because the approach embankment or underpass is missing in the 30 m terrain; end stairs (grade ≤ 0.6) and approach ways shorter than 120 m carry the deck down (estimated, q 2).
- Drawing hints: zebra bars run along `dir`, 0.5 m wide at 1 m pitch across `len`; in Hong Kong a signal crossing (4) has two rows of studs instead of bars; on the mainland signal crossings are painted as zebras.

## Hong Kong: official data
**In the general files** (`hkmerge.py`), so readers of ln_/pt_ get them without changes:
- Official lines have a negative `osm_way_id` (−PedestrianRouteID) in `ln_names.parquet`. 57,445 lines with surveyed heights (q 0): footbridges and raised walkways (flags 1), subways (flags 2, **z filled**, below ground), stairs (cls 12, flags 32, z filled, also free-standing outdoor stairs). They replace 11,287 OSM ways. `ln_attr.sub`: 30 raised walkway, 31 subway, 32 stairs, **33 runs inside a building or podium (do not draw, except in cut-aways)**. `covered` 1 = roofed, `conveying` 1 = escalator or moving walkway. Widths are defaults by type (2.25–4.65 m).
- Road decks (9,216 ways) carry the profile fitted to the 3D-BIT00 infrastructure meshes (q 1). 1,746 ways without bridge tag are split into ground part and raised approach (flags 1). Long spans over water and documented bridges keep the heights of this module: the source has no survey there (it runs Tsing Ma at 15 m instead of 70 m).
- `pt_`: 302,009 street trees and 29,873 park trees (`h` height, `len` crown diameter, `wid` trunk diameter in m, `sub` 0 broadleaf 1 spreading 2 palm 3 flowering 4 conifer 5 eucalyptus/paperbark; street trees measured, q 0; park trees: position and species surveyed, size sampled from measured trees of the same genus, q 2). 144,995 lamp posts (`ref` = lamp number, `dir` = arm, `len` = arm length, both fitted, `h` only where a deck limits it, `sub` = fitting family, assumed). 31,078 signals (`sub` 1 vehicle 2 pedestrian, `dir` = facing). 10,840 bus stops (`sub & 1` shelter, `& 2` bench, `& 4` tactile, `>> 3` operator; `ref` = stop id;route~destination;…). 1,679 lifts (27, `h` = travel + 3 m).
- `entrances.parquet`: 640 surveyed station exits with `z` (door level), `dir_in`, `station_code`.
- `ln_hks.npy` u1 ‖ `ln_items`: share × 255 of a ground line lying on official pavement. **Above 128: do not draw the OSM road or footway band there, the polygons below show the true shape.**

**New files** (`hkstreet.py`), same formats as `ar_`, `ln_`, `pt_` + `pt_attr`:
- `hks_ar_*` 180,997 polygons, classes below. Side lanes (110) carry the finish in `layer` (1 asphalt 2 concrete 4 clay 5 concrete pavers 6 granite). `hks_ar_seam.npy` u1 ‖ `hks_ar_verts`: 1 = the edge starting at this vertex is a cut of the 160 m survey tiles, not a real edge (no kerb, no outline).
- `hks_ln_*` 555,668 lines, `hks_ln_q.npy`. For paint (120/121) `lanes` = marking code RM1xxx (xxx) and `h` = phase in metres along the dash pattern. Painted/gap metres: 101 2/4 · 102 3/6 · 103 4/8 · 104 4/2 · 105 6/3 · 7, 48, 106, 107 1/1 · 108 1/3.5 · 178 .72/.64 (8 cm) · 54, 55, 58, 161 .53/.51 · 13, 15 .6/.3 double · other codes solid. Double lines: 1, 12, 14, 40; 2 = left solid + right 4/2 dashed, 3 the reverse. Single stroke 0.11 m, 11–15 0.2 m, 35–37 0.22 m; `width` = total band.
- `hks_pt_*` 366,841 points: 50 road symbol (`sub` = RM1xxx code, `dir` = driving direction): 17/18 straight, 19/20 left, 21/22 right, 23/24 straight+left, 25/26 straight+right, 27/28 left+right, 29/30 all (odd 4 m, even 6 m long), 33 BUS LANE, 34 TRAM LANE, 47 BUS STOP, 115 give-way triangle, 135 LOOK RIGHT 望右, 136 LOOK LEFT 望左 · 51 street-name plate (name, name_en, `dir` along the plate) · 52 gully grating · 53 manhole.
- `hks_piers.npy` 18,568 piers: x, y, `z_top` (underside of the cross head, m above sea level), `dir` across the deck, width, depth, span, kind 0 road 1 walkway 2 metro 3 light rail 4 station, q 2 (positions fitted between lanes by rule, not surveyed).

| cls | polygons (`hks_ar`) | suggested RGB | | cls | lines (`hks_ln`) |
|---|---|---|---|---|---|
| 101 | carriageway, asphalt | 74,76,79 | | 120 | white paint |
| 102 | carriageway, concrete | 150,150,146 | | 121 | yellow paint |
| 103 | footway, concrete | 190,188,182 | | 122 | yellow box |
| 104 | footway, clay pavers | 196,140,118 | | 123 | pedestrian railing 1.1 m |
| 105 | footway, concrete pavers | 176,172,166 | | 124 | crash barrier 0.7 m |
| 106 | footway, granite | 200,196,186 | | 125 | planter wall 0.65 m |
| 107 | traffic island | 178,178,170 | | 126 | surface channel with grating |
| 108 | cycle track | 162,84,70 | | 127 | sea wall, z = top (harbour only) |
| 109 | vehicle crossing over footway | 186,184,172 | | 128 | promenade railing, z = deck |
| 110 | side / back lane | 150,146,138 | | 129 | estate wall |
| 111 | crossing bar (yellow) | 243,198,59 | | 130 | estate fence |
| 112 | tactile paving | 219,173,79 | | 131 | gate |
| 113 | boardwalk deck | 184,139,90 | | | |

Not taken over: yards, planting groups and door links of the estate pack, pile positions of the quays (generated there), sports courts, pools and barriers of the park pack (same OSM objects as here). Estate walls (q 1) are moved by up to 1 m by the source project. Only pavement kept by the Highways Department is covered: 2,759 of 5,994 km of Hong Kong roads; private estates, tunnels and decks have none.

## Edge strips west and south (`edge.py`)
Rotated overview sheets reach beyond the first data area. `edge.py` adds the strips x -158,520 to -150,000 (whole height) and y -135,540 to -120,000 from the same OSM file with the same rules.
- `src/common/slot.sh python3 src/ground/edge.py extract build merge` (SLOT_MEM=4300, about 3 min). `extract` writes data/raw/ground/edge_W and edge_S (whole objects, plus a band of the old area), `build` runs build, gradefix and detail on each strip with the heights of data/staging_edge, `merge` writes the complete files to data/staging_edge.
- Old records stay byte-identical and keep their index; new ones follow. Areas are cut at the old edge, so both parts meet there. Lines are whole ways: a way that comes within 500 m of the old area was already complete in the old files, only the others are new.
- The tile files (`ar_tiles`, `ln_tiles`) have a larger grid: origin (-160,000, -136,000), shape (128, 148, 2), still 2 km tiles.
- bridges.json and entrances.parquet are copied unchanged; no big bridge of the list stands in the strips. `ln_hks` is 0 for new lines.
- `all.sh` writes files without the strips: run `edge.py build merge` after it.

## Fish farms, basins and yards (`ponds.py`, 27 December 2026)
OSM uses `landuse=aquaculture` both for a single pond and for the whole ground of a farm; until then both were class 22 and drawn as water, with houses and roads standing in it. Now class 22 is a pond surface only.
- Classes: 60 dike ground of a farm, 61 yard (buildings plus 4 m, or a whole yard), 62 verge of roads and tracks across mapped ponds (half width plus 1.6 m). All three are dry in the renderer: they lie above the 10 m land cover, without waves or mirroring. Farm parts that the satellite sees as cropland (WorldCover 2021) are class 31.
- Areas: of 6,982 aquaculture outlines 6,723 are single ponds (unchanged), 151 lie in open water (unchanged), 23 are one pond with a few dry patches, 15 farms (221 ha) have mapped ponds, 5 (545 ha) have them in part and were traced for the rest, and 65 (2,630 ha) were traced completely. 2,676 traced ponds; 237 ha of these farms are fields.
- In 70 farms the ponds are not mapped: they are traced from Sentinel-2 at 10 m and therefore generalised (shape and number of ponds are approximate, not surveyed).
- Traced ponds: outlines from the Sentinel-2 mosaic (10 m, 2023 to 2025). Dikes are lines brighter than their surroundings; a watershed on this contrast follows them, and a dike is drawn only where the contrast is clear, otherwise the water stays one pond. Kept only where WorldCover sees water and the ground is not bare. Traced: position good to about one pixel (10 m), narrow dikes that the picture does not resolve are missing, and small corners are rounded. q 2.
- Farms that lie in open water by more than 80 % (oyster rafts in Deep Bay, fish rafts in Hong Kong) stay water. Two edge strips west and south have no WorldCover; there the outline is one pond.
- Buildings in mapped ponds, basins and sewage ponds: 571 ordinary buildings now stand on dry ground. Water stays below a building where the satellite sees water around it, for pavilions, boats and towers by name, for buildings that a pier or footbridge leads to over the water, for buildings in bays, for long galleries in lakes, for buildings with less than a fifth of their footprint over the pond, for small buildings (below 900 m2) in parks, for single huts more than 10 m from the bank, and in lakes, reservoirs, canals, drains and ornamental pools. 24 basins that are more than half built over became yards.
- Sewage tanks (class 46) are painted above yards. Where buildings stand in one, the old row became a yard (61) and the tank surface without the buildings and their 4 m margin is a new row of class 46 (31 tanks).
- Boatyards (6) and salt-water pumping stations (5, tagged `water=sea`) are yards. At Cheung Sha Wan no slipways are drawn: no source at hand shows them (OSM has none; the official 5 m terrain model shows level yards with one lowered spot).
- Dry docks: `docks.json` (both table sets), 14 mapped dry docks as sunken basins: `row`, `name`, axis `a`-`b`, half width `hw`, `floor` and `rim` in metres above sea level, `sea` share of sea beyond each end, `bld` rows of `bld_items` inside (detected from satellite pictures, probably ships or cranes; not drawn), `q`. Place and outline are mapped; the depth is a rule by width (6 m below 30 m, 10 m below 50 m, else 12.5 m), q 2. 16 m of ground stay at the end towards the water for the gate. The basin on Niutou island is full of water in the satellite picture and stays water. Floating docks stay water.
- Row numbers of `ar_items` did not change; new rows stand at the end of each table (in `data/staging_edge` after the edge rows, so the check in `edge.py` reports a difference).
- `pond_tiles.json`: map tiles that change, per sheet.

## Holes in the tree heights (`canopy_gaps.py`, 27 December 2026)

`canopy_4.tif` had treeless holes in closed forest, often with straight edges. There are two causes.

1. The source (Meta/WRI Canopy Height v2) marks some cells as invalid. The import turned them into 0 m. Now they are filled where both land covers (`landcover_10.tif` and WorldCover 2021) say trees. The value under the mask is used where it looks like real forest: at least half of the cells within 40 m have trees, the height fits the forest around, and the surface is as rough as crowns. Many masked places hold cloud tops, which are smooth and flat; these are not used.
2. On steep north to north-west slopes the source itself says 0 m in 246 places, although the satellite picture shows closed forest. Probably they lay in shadow in its photo.

Everywhere else the height is estimated: the mean height of the forest around, with the crown pattern of forest within about 2 km. Mapped rock, water, fields, grass, scrub, roads, railways and buildings stay without trees. `canopy_fill_4.tif` marks the cells: 1 = source value under the mask, 2 = estimated. Both are quality 2. They are not measured trees.

Live since 27 December 2026, 14:35 UTC, in `staging_edge/canopy_4.tif` and `derived/canopy_4.tif` (same values). If `src/terrain/s5_canopy.py` is run again, the holes come back: then run `canopy_gaps.py` with `masks`, `holes`, `fill`, `write` and `check` again. The tiles to draw again, together with the river correction, are in `derived/tiles_rivers_forest.json`.

Filled: 32,350 ha in the whole grid, of which 2,490 ha lie on the wall page (1,090 ha from the source, 1,400 ha estimated). The rest lies in the outer strips of the grid. No other cell changed.

Not corrected: smaller patches under 0.5 ha, and straight borders that the source has inside its own valid data. Where mapped open ground or ground without trees in the land cover meets the old border of a mask, up to 156 m of straight border remain.

Second patch (27 December 2026, not in the live files): `derived/canopy_patch_2.pkl` fills ten more holes, 430 ha, found by eye among straight forest edges of 340 m and more. All of it is estimated (quality 2) and not marked in `canopy_fill_4.tif`. It is applied with `canopy_gaps.py write NEW OLD derived/canopy_patch_2.pkl`; the tiles are in `derived/canopy_patch_2_tiles.json`. Left as they are: two holes in wall section 4 (tiles 62_20 and 59_18), and one in tile 20_11, where the land cover has forest on only half of the ground.

## Platforms of underground stations (`platforms.py`, 27 December 2026)
OpenStreetMap maps station platforms as areas. The renderer paints class 51 at street level whatever its `layer`, so the platforms of underground stations lay as pale strips on roads, lawns and squares. 1,143 of 2,131 rows now have class 0: the row stays where it is, nothing is drawn, and what lies underneath shows.

Rule (`classes.platform_below`, also used by `build.py`): a negative `layer`, or a negative `level` without a positive `layer` (990 areas), or an entry of `data/stations/underground_platforms.json` (150), or one of three metro platforms under construction whose own tracks run in tunnel. These stay:
- 44 entries of that list are stops of the bus rapid transit and other bus platforms on the road above a metro line.
- Nam Cheong (2 entries, at grade below the podium), Yau Tong 2 and 3 (surveyed storey at street level), Disneyland Resort, and two platforms with layer -4 on the viaduct near Chencun.
- 2 small covered platforms without a mode (41 and 10 m2) in that list.

Check against the tracks with solved heights: beside 1,099 of the areas all tracks run in tunnel; the others also have a tram, a surface line or a viaduct within 8 m. Checked against the official storeys of the Hong Kong stations.

The lamps that `lights.py` sets on platforms went with them: 13,304 lamps, `lights_platform_dropped_rows.npy` (rows of the edge table before the change). Tiles that change: `platform_tiles.json`, per sheet `day`, `night`, `hidden`. The areas stay in `ar_names.parquet` with their names. `build_scene.py` reports class 0 as a class without a material; that is harmless.

## Ports and moored craft (`port_items.npy`)
Containers, berthed ships, cargo working areas and moored small craft as straight solids in real metres. **The places are mapped, what stands or lies there is generated by rule (q 2)**: no real vessel, no real stacking plan, no names, logos or lettering.
- Record: `x f4, y f4` centre, `dx f4, dy f4` unit direction of the long side, `len f4, wid f4`, `z0 f4, z1 f4` metres above the reference, `ref u1` (0 ground, 1 sea level), `kind u1`, `rgb u1[3]`, `tiers u1`, `seed u4`, `q u1`. Sorted by cells of 512 m (x, then y).
- `kind`: 1 container stack (one bay of 20 or 40 ft, one row, `tiers` boxes of 2.59 m, colour per box from `seed`) · 2 pointed hull · 3 box hull · 4 deckhouse · 5 post, boom, hatch, cargo · 6 lorry · 7 deck lamp.
- Build: `src/ground/harbours.py` (outlines of shelters, marinas and cargo areas from OSM -> `data/raw/ground/harbours.parquet`), `src/ground/portboxes.py`, `src/ground/ports.py write` (about 4 min, under 1 GB; needs buildings and landmark models). `ports.py NAME …` builds single places into `data/tmp_ground/port_test.npy`. The random seed of each place comes from its name, so one place can be rebuilt without changing the others.
- Container yards (class 20, terminals by name): rows parallel to the nearest quay, blocks of six rows with a lorry lane, 1 to 5 high, some yard gantries. Kept free: quay apron (46 m at sea terminals, 24 m at river terminals), mapped service lanes, buildings + 4 m, crane models, trees, bridges, greens. General cargo ports mix containers, steel, covered goods and sand. Shipyards, oil, coal, car and air cargo terminals get nothing.
- The quay cranes stand in the landmark models `hk_kwai_tsing_cranes`, `sz_yantian_cranes`, `sz_shekou_cranes`, `sz_dachan_cranes` and `gz_nansha_port_1` to `4`; the file keeps clear of them and adds none. The Nansha models no longer hold stacks of their own (26 Dec 2026).
- Ships: about two thirds of the berths along straight quays of 175 m and more; 172 to 399 m long at sea terminals, 49 to 172 m at river ports; 1.6 to 8 m off the quay line. Deckhouses avoid lowered crane booms where the berth allows it.
- Public cargo working areas (Hong Kong): loose cargo, low stacks and lorries on the quay, derrick lighters alongside.
- Shelters and fishing harbours: rafts of fishing vessels, launches, sampans, lighters and yachts in rows; a fairway of 26 to 80 m stays open from every mouth, and 25 m on each side of ferry routes. Marinas: yachts and sailing boats at the mapped pontoons, about 80 % of the places. Mix and number are estimates.
- `bld_port_boxes.npy`: machine-detected "buildings" in mainland container terminals that are container stacks or quay cranes (row, kind 4, old heights); the buildings module hides them. `bld_port_keep.npy`: rows of the same places that are real sheds and offices; they keep their height and the stacks go around them. The first file holds the list as checked by the buildings module: do not run `portboxes.py` over it.
- `changed_tiles.json` (`changed_tiles.py`): page tiles touched by the changes of 26 Dec 2026, by sheet, day and night.

## Weaknesses
- `port_items.npy` shows typical, not actual, port traffic. Pak Sha Wan and Deep Water Bay are outlined by hand. The former Shekou fishing harbour is land in our data and stays empty. Sam Ka Tsuen, Shau Kei Wan, To Kwa Wan, Tuen Mun, Cheung Chau, Yim Tin Tsai, Sai Kung and Nan'ao have no mapped outline; their sheltered water is derived from shore and breakwaters. Hei Ling Chau, Guishan and Yantian are outlined by hand.
- The wind farm on Lamma (Lamma Winds) is mapped as an area in OSM, not as a point, and is missing in class 9.
- Mainland and Macau footbridge and most bridge decks are estimates (q 2); so are the clearances with q 2 in `clearance.json`.
- Hong Kong street polygons are cut at 160 m survey tiles; use the seam flag for outlines.
- Station exits on podiums keep the level of the door, which can lie above the street.
- Sand that is a building site: two Macau areas tagged natural=sand in OSM (New Urban Zone A, 136 ha, way 24254219; land beside the Taipa ferry terminal, 30 ha, way 1601822976) are class 39, not beach (`AR_FIX` in `classes.py`). All 234 sand areas above 0.5 ha were checked by tag, distance to water and satellite image; no other landfill was found.

## Blocked hosts
td.gd.gov.cn (Guangdong transport department, waterway clearance table 2017: `https://td.gd.gov.cn/u/cms/www/hdj/uploadfile/20170816142248608.pdf`) – not reachable; clearances from press and encyclopaedia instead.

overpass-api.de (OSM tag queries, `https://overpass-api.de/api/interpreter`) – not needed, planet extract used instead. No other ground source was blocked.


## Area classes (`ar_items.cls`)

| cls | meaning | RGB | draw priority | count |
|---|---|---|---|---|
| 1 | park | 176,206,150 | 40 | 6178 |
| 2 | golf course | 158,200,132 | 41 | 99 |
| 3 | golf fairway/green/tee | 140,196,112 | 60 | 1094 |
| 4 | golf bunker | 236,224,186 | 62 | 1601 |
| 5 | grass pitch | 110,170,92 | 64 | 4370 |
| 6 | hard court | 88,132,150 | 65 | 13401 |
| 7 | running track | 178,82,62 | 63 | 1335 |
| 8 | swimming pool | 92,190,220 | 72 | 2980 |
| 9 | parking | 186,186,188 | 50 | 8350 |
| 10 | plaza / pedestrian area | 214,206,196 | 52 | 2585 |
| 11 | pier / jetty deck | 196,190,180 | 80 | 998 |
| 12 | beach / sand | 238,224,184 | 30 | 842 |
| 13 | bare rock / scree | 182,172,160 | 31 | 2379 |
| 14 | runway | 92,94,98 | 70 | 2 |
| 15 | taxiway | 120,122,126 | 68 | 43 |
| 16 | apron | 176,178,180 | 66 | 96 |
| 17 | helipad | 150,152,156 | 71 | 253 |
| 18 | quarry | 196,176,150 | 22 | 154 |
| 19 | cemetery | 188,196,168 | 42 | 978 |
| 20 | container / port yard | 178,170,166 | 24 | 152 |
| 21 | solar farm | 52,66,104 | 58 | 444 |
| 22 | aquaculture pond | 134,170,170 | 34 | 9568 |
| 23 | river | 120,164,190 | 36 | 2303 |
| 24 | lake / reservoir / pond | 108,158,186 | 37 | 47038 |
| 25 | canal / dock basin | 116,158,180 | 36 | 1521 |
| 26 | wetland / mangrove | 132,160,118 | 33 | 1259 |
| 27 | tidal flat | 196,186,160 | 32 | 156 |
| 28 | woodland | 98,138,84 | 20 | 26197 |
| 29 | scrub / heath | 146,168,112 | 21 | 2970 |
| 30 | grass / meadow | 168,198,132 | 26 | 16059 |
| 31 | farmland | 200,208,146 | 14 | 7250 |
| 32 | orchard / nursery | 150,184,110 | 15 | 585 |
| 33 | greenhouse horticulture | 218,226,222 | 16 | 107 |
| 34 | residential land | 222,214,204 | 10 | 42157 |
| 35 | industrial land | 210,204,208 | 10 | 15284 |
| 36 | commercial land | 224,206,204 | 11 | 7233 |
| 37 | school / campus | 226,216,190 | 43 | 8659 |
| 38 | hospital grounds | 228,204,200 | 43 | 933 |
| 39 | construction / brownfield | 206,188,162 | 23 | 5919 |
| 40 | military land | 196,196,176 | 12 | 435 |
| 41 | railway land | 188,184,180 | 25 | 287 |
| 42 | dam | 170,166,158 | 74 | 965 |
| 43 | breakwater / groyne | 160,154,146 | 75 | 85 |
| 44 | bridge deck area | 190,188,186 | 82 | 2986 |
| 45 | substation / utility | 190,188,196 | 46 | 2331 |
| 46 | water treatment basin | 120,150,150 | 67 | 296 |
| 47 | storage tank | 228,228,226 | 84 | 1475 |
| 48 | playground | 222,176,130 | 61 | 1701 |
| 49 | stadium / sports centre grounds | 196,206,176 | 44 | 902 |
| 50 | aerodrome grounds | 190,204,160 | 18 | 20 |
| 51 | railway platform | 206,202,196 | 81 | 983 |
| 52 | theme park | 214,204,160 | 39 | 418 |
| 53 | religious grounds | 214,196,170 | 45 | 1422 |
| 54 | village land | 214,204,188 | 11 | 954 |
| 55 | road area | 168,168,170 | 56 | 2814 |
| 56 | fountain | 130,196,216 | 73 | 268 |
| 57 | flowerbed / garden | 150,190,120 | 59 | 2769 |
| 58 | traffic island | 170,186,150 | 57 | 286 |
| 59 | caravan / market ground | 214,196,184 | 47 | 790 |
| 60 | dike ground of a fish farm | 183,179,138 | 33 | 93 |
| 61 | yard among water | 203,197,186 | 38 | 844 |
| 62 | verge of a road between ponds | 183,179,138 | 37 | 47 |

## Line classes (`ln_items.cls`)

| cls | meaning | RGB | default width oneway / two-way (m) | count |
|---|---|---|---|---|
| 1 | motorway | 232,150,86 | 15 / 24 | 26052 |
| 2 | trunk | 240,176,104 | 12.5 / 20 | 17807 |
| 3 | primary | 246,206,130 | 11.5 / 16 | 35797 |
| 4 | secondary | 250,226,160 | 9 / 12 | 43080 |
| 5 | tertiary | 250,244,214 | 7.5 / 9.5 | 62363 |
| 6 | residential / unclassified | 246,246,244 | 6 / 7 | 157735 |
| 7 | service road | 236,236,234 | 4.5 / 5 | 116887 |
| 8 | pedestrian / living street | 226,218,208 | 6 / 6 | 9661 |
| 9 | track | 196,176,140 | 3 / 3 | 9114 |
| 10 | footway | 214,200,180 | 2 / 2 | 199207 |
| 11 | path / hiking trail | 176,148,108 | 1.4 / 1.4 | 22034 |
| 12 | steps | 198,170,150 | 2.2 / 2.2 | 41278 |
| 13 | cycleway | 170,190,206 | 2.6 / 2.6 | 7644 |
| 14 | motorway link | 236,168,108 | 8 / 11 | 15893 |
| 15 | trunk link | 242,190,128 | 7.5 / 10 | 9546 |
| 16 | primary/secondary/tertiary link | 248,220,156 | 7 / 9 | 32736 |
| 17 | busway | 214,160,150 | 7 / 7.5 | 237 |
| 18 | road under construction | 206,190,170 | 10 / 12 | 8888 |
| 19 | raceway | 110,110,114 | 12 / 12 | 124 |
| 20 | taxiway | 120,122,126 | 23 / 23 | 2577 |
| 21 | runway | 92,94,98 | 60 / 60 | 38 |
| 22 | railway main line | 96,92,92 | 3.2 / 3.2 | 3513 |
| 23 | railway yard / siding / industrial | 120,116,112 | 3.0 / 3.0 | 5029 |
| 24 | high-speed railway (rail module) | 80,84,100 | 3.4 / 3.4 | 2968 |
| 25 | metro / light rail / tram / monorail (rail module) | 100,96,120 | 3.0 / 3.0 | 6778 |
| 26 | disused / abandoned railway | 150,140,128 | 2.6 / 2.6 | 267 |
| 27 | funicular / miniature railway | 140,90,70 | 2.0 / 2.0 | 73 |
| 28 | railway under construction | 150,146,150 | 3.2 / 3.2 | 1273 |
| 30 | river centreline | 120,164,190 | 30 / 30 | 5260 |
| 31 | canal | 116,158,180 | 14 / 14 | 3111 |
| 32 | stream | 126,170,196 | 2.5 / 2.5 | 12568 |
| 33 | drain / ditch | 130,160,170 | 2.5 / 2.5 | 7309 |
| 34 | ferry route | 70,110,160 | 0 / 0 | 230 |
| 35 | power line | 110,110,116 | 0.6 / 0.6 | 9476 |
| 36 | aerialway | 90,90,100 | 1.0 / 1.0 | 23 |
| 37 | pier (line) | 196,190,180 | 4 / 4 | 2289 |
| 38 | breakwater / groyne (line) | 160,154,146 | 7 / 7 | 153 |
| 39 | embankment / dyke | 170,176,146 | 6 / 6 | 458 |
| 40 | retaining / city wall | 150,142,132 | 1.2 / 1.2 | 1893 |
| 41 | wall / fence / hedge | 170,166,158 | 0.4 / 0.4 | 15173 |
| 42 | cliff | 140,130,118 | 2 / 2 | 2860 |
| 43 | tree row | 98,138,84 | 6 / 6 | 5027 |
| 44 | pipeline | 170,170,176 | 1.2 / 1.2 | 487 |
| 45 | dam / weir (line) | 170,166,158 | 7 / 7 | 1452 |
| 46 | roller coaster | 200,90,80 | 1.6 / 1.6 | 209 |
| 47 | conveyor / goods line | 150,150,156 | 2.5 / 2.5 | 62 |

## Point classes (`pt_items.cls`)

| cls | meaning | count |
|---|---|---|
| 1 | transmission tower (lattice) | 96015 |
| 2 | power pole | 530 |
| 3 | single tree | 348477 |
| 4 | lighthouse / beacon | 142 |
| 5 | chimney | 231 |
| 6 | mast / antenna | 666 |
| 7 | tower (other) | 462 |
| 8 | crane (port gantry / construction) | 101 |
| 9 | wind turbine | 760 |
| 10 | street lamp | 146055 |
| 11 | monument / statue / memorial | 1302 |
| 12 | fountain | 304 |
| 13 | flagpole | 258 |
| 14 | storage tank / silo | 60 |
| 15 | buoy / navigation mark | 2283 |
| 16 | mountain peak | 4933 |
| 17 | bridge pylon (mapped) | 11 |
| 18 | aerialway pylon | 0 |
| 19 | water tower | 54 |
| 20 | windsock / other | 0 |
| 21 | pedestrian crossing | 62687 |
| 22 | tree of a mapped tree row | 95338 |
| 23 | traffic island | 239 |
| 24 | traffic signal | 50878 |
| 25 | metro entrance | 4015 |
| 26 | railway station entrance | 76 |
| 27 | street lift (elevator) | 2670 |
| 28 | bus stop | 61826 |
| 29 | ferry terminal | 294 |
| 30 | bollard | 997 |
| 31 | toll booth | 2074 |
| 32 | gate / barrier arm | 15419 |
| 33 | helipad | 41 |
| 34 | playground / play equipment | 517 |
| 35 | bench / picnic table | 1798 |
| 36 | shelter | 5617 |
| 37 | advertising board / screen | 205 |
| 38 | fire hydrant | 625 |
| 39 | post box / telephone | 976 |
| 40 | crane with mapped outline or rail | 124 |
| 41 | aircraft jet bridge | 500 |
