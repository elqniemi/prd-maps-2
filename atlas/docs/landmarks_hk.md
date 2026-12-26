# landmarks-hk – Hong Kong and Macau landmark models

Output: `data/models/hk_*.npz`, `mo_*.npz`, `hk_tile_*.npz` (+ texture pages `<slug>_t<k>.jpg`) and `data/models/index_hk.json`.

## Sources
| data | use | licence / attribution |
|---|---|---|
| Lands Department HKSAR, **3D Visualisation Map**: individualised (textured) and non-textured models, glTF sheets via the CSDI portal | geometry, facade photographs of all Hong Kong landmarks, bridges and city tiles | free re-use with source acknowledgement (terms of data.gov.hk / CSDI): "Map data © Lands Department, HKSAR Government" |
| Lands Department, **Building outline** (Base/TopHeight, mPD) | footprints for `replaces`, foundations, building heights for download priority | same |
| Lands Department, 5 m DTM (terrain module) | check of base heights, detection of crane positions | same |
| OpenStreetMap | Macau footprints and part heights, bridge axes, lighthouses | ODbL, © OpenStreetMap contributors |
| Overture Maps buildings | ids in `replaces` | ODbL / CDLA |
| Web sources per model | heights and features of Macau buildings | see `sources` in the index |
Heights are Hong Kong Principal Datum; `z0 = HKPD - 1.23 m` = height above mean sea level. Published accuracy of the 3D map: 0.3 m horizontal, 0.5 m vertical.

## Contract extensions (agreed with the renderer)
- `uv` f4[M,3,2], `ti` i2[M], pages `<slug>_t<k>.jpg`; `c` stays the mean colour. m=6 punched windows, m=7 curtain wall (procedural), only on faces without photo.
- Index: `z0` (absolute base height, m above sea level) or `zref:"msl"` (z in the mesh is already absolute); `kind:"tile"`; `lsd` = official model ids; `tris`, `bbox`, `mesh_top_m`.
- Hong Kong meshes have a plain foundation 4 m below their base, so small terrain differences do not leave gaps.
- Night: `e` f2[M,3] (linear, 1 = lit office window), LED lines are real thin tubes at the end of the mesh (`nx` faces), index entry `night`.

## Pipeline (src/landmarks_hk)
`osmdb.py`, `landsd.py` local tables → `sites.py` landmark list → `select3d.py` official model ids → `grab.py` download by byte range (only the needed model folders) →
`lsd_build.py` + `official.py` + `hooks.py` landmark meshes → `prio.py`, `tilefetch.py`, `tiles.py` city tiles → `hk_proc.py`, `mo_casinos.py`, `mo_other.py` with `kit.py`, built by `build.py` →
`night.py` emission (run last, it can be repeated) → `view.py` contact sheets. The archive addresses are read from the CSDI index files at run time and are not stored in code, logs or this document.

### Photo light
Facade photographs contain sun, shadow and reflections. `official.py` (1) gives all facades of one building a common brightness per orientation and 30 m height band, (2) flattens brightness
changes larger than about 9 m (shadow edges) while keeping windows and joints, (3) lifts dark photographs, (4) for listed curtain-wall towers (`hooks.py`) replaces the mirrored surroundings
by the tower's own glass tint; joints and floor lines stay from the photograph.

(5) `official.py` removes photographed shadow from horizontal surfaces (roofs, terraces, lawns), because the map casts its own shadow; `relight.py` did the same on pages built earlier. City tiles use the same
converter; sampled colours are one normalised colour per face and contain no shadow. Faces whose photograph is missing get at least a medium brightness.

### City tiles
82 sheets of 750 x 600 m: Kennedy Town to Quarry Bay, Tsim Sha Tsui to Mong Kok and West Kowloon, Kai Tak to Kwun Tong (`order_b.json`: build order and proof area). Two stages:
1. `tilefetch.py`: exact official mesh of every building, footbridge, flyover and railway structure plus the first 36 KB of each facade photograph; wall and roof colours are sampled from that part,
   windows are procedural (m 6/7).
2. `photofetch.py`: complete facade photographs, building by building, for the harbour rows (<= 450 m from the shore and > 18 m high, or > 110 m high within 1.6 km) within the transfer limit (8 GB in total);
   `tiles.py --final` rebuilds the tiles with them. Pages 1.6-3 texels per metre.
The index lists per tile `facade: {photo: [...], sampled: [...]}` (official building ids), `rail_viaduct` (more than half of the elevated railway in the sheet exists in the official mesh) and `rail_viaduct_share`.
3. Last photo round, ordered by picture area: `visible.py` rasterises all buildings and the terrain in the skyline cameras (TST promenade, Peak, West Kowloon) and gives every building its visible area; `photofetch.py BYTES MIN_FREE_GB`
   fetches the photographs of the largest ones first, `finish.py` rebuilds a sheet as soon as its photographs are there and deletes its raw files, `patch13.py SHEET ID...` puts photographs on single buildings of a finished tile.
Result: 73 of 82 sheets contain buildings (9 are water), 20,235 buildings, 18.5 M triangles. Complete photo facades: 3,300 buildings. The last round fetched 331 buildings sheet by sheet; a second step (`patch13.py`) then the 25 with the largest remaining
visible area (Kowloon Station, Police Headquarters, The Austin 1/2/3/5, CCB Tower, Agricultural Bank of China Building, Prosperous Garden 1/5 and others). `patch13.py` repaints exactly matching faces only, vertices and faces stay the same.
Share of the visible tile area with photographs before / after: TST promenade 14 / 78 %, Peak 10 / 89 %, West Kowloon 1 / 62 %, together 8 / 79 % (cameras of 26 Dec 00:01 UTC; landmarks not counted).
Building ids without outline: 108 ids of the 73 tiles have no outline of the same id (outline and mesh use different ids), so `visible.py` does not see them; `noline.py` / `noline2.py` find them, list with heights: `data/derived/_link/ids_without_outline.csv`.
Patched because of this: International Gateway Centre (`B349971856402063A1`, `B350091844502063A0`), a glass building in 11-SW-9C, a planted podium in 11-SW-5C. The photographs of the International Gateway Centre show the unfinished building (rough decks, hoardings) and were taken off again: `unphoto.py`. The official mesh of the finished shape is unchanged, its walls are glass with drawn windows, decks and roofs plain; the true deck planting is not known here. Left out: Kai Tak towers in 11-NE-16D/17C (70-350 MB of photographs each, small in the pictures) and No.1 Hung To Road (faces do not match exactly).
Added later: 11-SW-13D (Mid-Levels, foreground of the Peak camera; 193 buildings, all with photographs), so 74 tiles, 20,428 buildings, 3,497 with photographs. `stage.py SHEET build|publish` builds a new sheet in a staging folder, removes faces equal to existing models, checks it and then
publishes it; `link_items.py --only SLUG --write` changes footprints of this sheet only (204 footprints; no overlap above 20 % and no hole in it). No other sheet outside the tiles covers more than 0.4 % of the building area seen from the Peak.
Transfer: 7.9 GB, last round 4.1 GB. The server refused nothing in the last round. `pack/` and `photo/` are deleted; more photographs for single buildings: `patch13.py`; for whole sheets the geometry is needed again (`tilefetch.py`, `REFETCH=1`).
Shaded lower wall parts of the photographs had a blue cast; `official.py` corrects the hue there.
Duplicates: models of neighbouring sheets and landmarks repeat parts of each other. `tiles.py` leaves out ids that belong to a landmark; `dupfaces.py` removes equal faces inside a model and between models (354,500 m2; landmark before tile, tile with more photographs
before the other).
Footprint layer: **run `link_items.py --write`, not `src/buildings/set_lm.py` alone.** It runs set_lm.py on a copy, then `link_check.py --fix` (official building id first; else >= 50 % covered by building faces: model; < 20 %: generic again), takes ids of generic
footprints out of `replaces`, compares with the stations list and swaps `bld_items.npy` and `bld_lm.json` together. 35,272 footprints near our models: 21,004 drawn by meshes, 14,268 generic. Generic and more than 20 % covered: 62 (146 before), none above 50 %; mostly
podiums that the official mesh does not contain. Switched off without mesh: 21 (169 before), 900 m2 in total, mostly sheds up to 9 m high.
Order after a rebuild: `tiles.py` / `lsd_build.py`, `dupfaces.py` (twice), `own.py`, `dedupe.py`, `link_items.py --write`, `check.py`, `check_all.py`, `dark.py`.
Tools: `check.py` (every model loads, pages present, missing tiles), `check_all.py` (buildings inside their sheet, nothing twice, all files load), `dedupe.py` (each replaced footprint belongs to one model).

### Macau at night (26 Dec)
- `night.py` holds one definition per Macau model: casino main fronts .5-1.5 of a lit office window with floor lines, fins and edges; entrances and light boxes 1-3; crowns, domes and LED skins 2-4; monuments .6-1. Warm gold base, with the documented accents (see `night.sources` in the index). No signs or logos. `night.py --gz` writes the two Zhuhai models (opera house, Hengqin IFC) into `index_gz.json` (only their `night` entry).
- Project pages of the lighting designers could not be opened; they were read as search summaries and are marked so. Without a source (q=2, typical everyday light): Wynn Macau, Wynn Palace, Venetian, Grand Lisboa Palace, Hotel Lisboa, Sands, Altira, Bank of China, Four Seasons, L'Arc, Macau Tower and the monuments. StarWorld: LED glass skin documented, colours and pattern typical. Sai Van Bridge is shown in its steady warm yellow light, not in the colour show of 2024.
- Order after a rebuild: `build.py <slug>`, then `night.py <slug>`; a later run of `src/landmarks_gz/night.py` keeps faces that already have light.
- New models in `mo_towers.py`, all q=2: StarWorld (161.8 m; block division estimated), L'Arc (213.8 m OSM, 217 m Wikipedia; arch positions estimated), Four Seasons with Grand Suites (156.3 and 86.5 m, podium 26.7 m; window pattern estimated). Not built, because no source gives height and shape: Raffles and Andaz at Galaxy, Lisboeta; Grand Emperor, New Orient Landmark, Rio and Presidente have a height only.
- Course of light (`course`, `rooms`, `roofs` in `night.py`): stone fronts are brightest just above each cornice and darker at the corners; each window is one lit or dark room; roof edges are kept at about half the level of the first version. These patterns and the share of lit rooms are assumed.
- Podiums: Galaxy (23.8 m), Venetian (33.1 m), Parisian (34.8 m) and City of Dreams (32.9 m) are now part of the models, outline and height from OSM; cornices and windows are modelled. The pools on the roofs of Galaxy and Studio City have their mapped outline; timber deck, trees, parasols and lamps around them are typical, as is all roof plant, skylights included. No pool is drawn on the Venetian podium: the mapped ones lie beside it.
- City of Dreams: south front with curving colonnade and light boxes; length and height follow a search summary (illumination Physics), the spacing is estimated.
- Macau Tower: weak even light on the shaft is assumed; no source describes it (only blue light for Europe Day 2018 is reported).
- Bridges: a chain of lamps every 10 m along both railings; the spacing is typical, not surveyed.
- Wynn Macau and Wynn Palace: fountains now stand inside the mapped outline of the Performance Lakes; the former model basins beside them are removed.

### Bridges
Tsing Ma, Kap Shui Mun, Ting Kau, Stonecutters: decks, approach viaducts and pylons are official meshes. The official data has no cables: `cables.py` adds them (Highways Department fact sheets: Ting Kau 384 stays,
Kap Shui Mun 176; Stonecutters 224 stays, Tsing Ma cable sag, anchor heights and hanger spacing are estimated, q=2). The masts of the north and centre Ting Kau tower end at deck level in the official data and are completed after the south tower.

Tsing Ma, later change (views module): the loose lamp boxes beside the main cables are removed and the tower heads are plain light grey; `night.py` uses the common `cables` rule for it. After a rebuild from the official mesh run `tsing_ma_clean.py`.
The index still gives the old triangle count (54,101; the file has 52,881); the value is information only.

### More bridges and cable cars (26 Dec)
`hk_bridges.py`, `hk_bridges2.py` (bridges), `cableways.py` (cable cars); input `data/raw/landmarks_hk/bridges_osm.json` and `aerialway.geojson` (OpenStreetMap, ODbL). Alignment and pier lines from OpenStreetMap, deck level from the road or rail layer, main dimensions from the
sources below. **All of them were read as search summaries, not as the full papers.** Not published, hence estimated on every model: section sizes of ribs and truss members, stay and hanger spacing, colours of paint where not named.
Build: `build.py '<regex>' --noprev`, `night.py '<regex>'`, then `src/views/nopier.py` (takes the generic deck and piers out of the picture there).

| model | dimensions used | source | estimated |
|---|---|---|---|
| Cross Bay Bridge | main span 200 m, twin steel arches, footway and cycle track on the north side, opened Dec 2022 | AECOM, CEDD, HKIE, ICE paper "The construction of the Cross Bay Link bridge" | arches over 40 m high; lean 17 degrees, rib section, hanger spacing, shape of the V piers |
| Tseung Kwan O Promenade Southern Bridge | about 150 x 6 m, 2024 | CEDD | arch form and rise, deck camber (q 2) |
| Hoi Ying - Hoi Tat footbridge | 145 m, main span 111 m, 6 m wide, top 37 m, 2021 | Hong Kong Housing Authority | springing level, rib section |
| Artist Square Bridge | span 73-79 m, total 94 m, deck 8 m, twin arch with Vierendeel web, 2021 | CEDD, Gammon, IABSE paper | arch rise, web spacing |
| Rainbow Bridge, Shenzhen | tied arch 150 m, rise 1/4.5, two ribs of four 750 mm tubes, deck 23.5 m | Li Yong et al. 2002; Fuzhou University arch bridge list | light grey paint, truss depth |
| Futian - Lok Ma Chau passenger bridge | one tower 72 m above and 18 m below the girder, 32 + 133.65 + 69.65 m, 16.5 m wide, two enclosed levels | China Railway Engineering Consulting; structurae.net | the 32 m span is put at the Shenzhen end (order of the published figures); girder level, number of stays |
| Luoxi Bridge | two cable-stayed bridges 30 + 95 + 305 + 110 + 30 m, towers 125 m, 13 m wide each; old bridge 65 + 125 + 180 + 110 m | journal abstract, press | spans of the old bridge from general knowledge; position fitted to the river |
| Dongping Waterway railway bridge | steel truss arch 85 + 286 + 85 m, two ribs | China Railway Siyuan papers 2011, 2015 | rise and truss depth; taken as the northern of two river crossings |
| Second Hengqin Bridge | steel truss arch 100 + 400 + 100 m, crown about 90 m above water, 33.5 m wide | IABSE paper, Monash University database | truss depth |
| Hengqin Bridge | one tower, two cable planes, 2 x 120 m, 31 m wide | maigoo.com; OpenStreetMap says suspension bridge | tower height 78 m (q 2) |
| Pingsheng Bridge | self-anchored suspension bridge, one tower 143.38 m, main span 350 m | structurae.net | three columns, side of the tower, sag (q 2) |
| Haixingang Bridge | 526 m, main span 250 m | Wikipedia list; OpenStreetMap: arch | plain tied arch, rise 1/5 (q 2) |
| Bantian Bridge, two bridges on the Xinzhou River, arch bridge in Sha Tin, footbridge in Shenzhen Bay Park | mapped length and width | OpenStreetMap | one plain deck arch form for all (q 2) |
| Ocean Park cable car | 252 round cabins, 17 masts, 1.5 km | Wikipedia; OpenStreetMap | mast heights from the terrain and cable clearance |
| Ngong Ping 360 | 108 cabins, 8 towers with mapped heights | Wikipedia; OpenStreetMap | station halls simplified |
| Guia, Macau SkyCab, Baiyun Mountain, Knight Valley (OCT East), Chimelong, Jingshan, Jinzhong, Qiushui, Jiujiang, Luofu, Gudou, Feitiancan, a hill in Heyuan | mapped lines, masts and stations | OpenStreetMap | cabin number and masts where none are mapped (Chimelong) |

- **Not built:** Zhongshan Second Bridge. OpenStreetMap tags it as suspension bridge, no second source found. Footbridge at the Huangsha ferry pier (lies under the mapped pier building) and a second, 15 m long footbridge in Shenzhen Bay Park (its banks are missing in the land mask, it would stand alone in the water). Long concrete girder bridges (Zhujiang bridges, Tsing Yi bridges) stay the generic viaduct. Two goods cableways (OSM w667963861, w667963862) have no model.
- Night: Cross Bay arches in the documented evening colours (blue to violet moment shown); all other bridges plain floodlight and lit parapets, not documented (q 2). Cable cars are dark except SkyCab: they close in the evening.
- Tseung Kwan O Southern Bridge: the road layer gives wrong low levels in mid-channel (0.75-5.3 m); the model has its own camber.
- Cross Bay Bridge: at the western approach the road layer puts the southern carriageway up to 3 m too low (items at x 57,540-57,720); the model deck covers it there, so its cars are hidden on about 70 m.

## Quality (own rating after viewing; 5 = like the real building at 1:1000)
| group | rating |
|---|---|
| Hong Kong landmarks with official mesh and photographs (102) | 4-5 |
| Peak Galleria, Disneyland castle, Festival Walk, Chi Lin (parts without photograph or with a repeating texture) | 3-4 |
| Bridges (official deck and pylons, cables added) | 4 |
| PLA building, Ocean Park Tower, lighthouses, quay cranes (procedural) | 3 |
| Macau (30, procedural) | 3-4 |
| City tiles, photographed buildings | 4 |
| City tiles, sampled colours | 3 near, 4 at map scale |

## Known inaccuracies
- Near-black areas left on purpose (undercrofts, dark glass, a video screen): Sha Tin racecourse 733 m2, Hysan Place 402, Shun Tak Centre 301, Kai Tak cruise terminal 168, HKCEC 113, others below 100 m2 (`dark.py`).
- The official models show the state of the survey (individual sheets 2019-2025). Buildings under construction since then can be missing.
- Aerial photographs show tree crowns on some low roofs (Flagstaff House).
- Photographs contain real signs and names on the buildings as they were photographed.
- **No official model exists** for the PLA Forces Hong Kong Building and the Ocean Park Tower: procedural after footprint and published description; cabin position and facade module are schematic.
- Kwai Tsing quay cranes: 51 positions, directions and boom states measured in the official mesh, crane shape is generic. Cranes that are only fragments in the mesh are left out (official total: 99, Marine Department).
- Exchange Square: the server refuses four of the eight photo pages of one podium/tower part (HTTP 403); those walls have the mean photo colour and drawn windows.
- Very large podium models (> 40 MB) use about 20 MB of their photographs; the other walls have the mean colour and drawn windows.
- Lighthouses Cape D'Aguilar, Waglan: height estimated; Green Island 17.5 m (OSM).
- Macau: no open 3D data. Footprints are mapped, massing and facade rhythm are modelled after published descriptions. Estimated heights (q=2): MGM Cotai 155 m, Galaxy phase 2 190 m, Grand Lisboa Palace 135 m,
  crane heights. MGM Macau 154 m is not confirmed by a second source. Roof plant on casino podiums is schematic.
- Macau bridges: axis mapped; Sai Van main span 180 m, pylons 85 m; Friendship Bridge spans/pylon height and the truss outline of the fourth crossing are approximated (q=2); deck height profiles follow the
  known navigation spans, not a survey.
- Macau bridges, revision: deck height and axis now come from the road layer (levels and sources in `docs/landmarks_gz.md`, Bridge deck levels). Sai Van pylons at 22.17614 / 22.17470 N, Friendship openings at 22.1804 / 22.18998 N, read from Sentinel-2 (10 m pixels). Macau Bridge: truss planes between the carriageways, top 53 m at most; member layout approximated (q 2). After rebuilding, run `night.py "mo_(sai_van|friendship|macau_b)"`, else their night emission is missing.
- Night light: extent and levels are typical everyday values (q=2 unless a source is named in the index).

## Blocked hosts (not used)
- Macau night light, project pages: www.ledsmagazine.com, www.arc-magazine.com, www.acclaimlighting.com, www.ligman.com (name not resolved in this session; facts from search summaries).
- Bridges: www.hkengineer.org.hk (Cross Bay Link article, https://www.hkengineer.org.hk/issue/vol49-june_2021/cover_story/), en.wikipedia.org (https://en.wikipedia.org/wiki/Cross_Bay_Link): name not resolved in this session; facts from search summaries.
| host | dataset |
|---|---|
| 3d.map.gov.hk | download API of the 3D Visualisation Map |
| data.map.gov.hk | 3D tiles service (key needed) |
| services.landsd.gov.hk | 3D spatial data tiles |
| open.hkmapservice.gov.hk, www.hkmapservice.gov.hk | 3D-BIT00, iB1000 downloads |
| www.landsd.gov.hk | revision lists of the 3D map, DTM zip |
