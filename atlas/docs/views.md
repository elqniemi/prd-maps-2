# views – perspective pictures of the neighbourhoods

One camera file per view, day and night (about 20:30), real-city mode: no network lines, railways above ground as built objects. Path tracer: `src/lumen` (docs/lumen.md).

## Files
| file | content |
|---|---|
| `src/views/cams/<name>.json` | one camera per file |
| `src/views/default.json` | values for every camera |
| `src/views/frame.py` | fast composition check: z-buffer picture with plain shading and a test of the camera position. `frame.py [name…] [--w 1000] [--out dir]` |
| `src/views/rail_mesh.py` | railways above ground for lumen scenes, called by `src/lumen/build_scene.py` |
| `src/views/extras.py` | foreground and land-use objects: harbour junk, container ships, railing, container stacks, fish pond banks, paddies, bamboo, lit wall screen |
| `src/views/people.py` | 24 pedestrian figures for close views (picture: `people.py out.png`), used by lumen nearer than 95 m |
| `src/views/vehicles.py` | seven road vehicles for close views (picture: `vehicles.py out.png`) |
| `src/views/nopier.py`, `bridge_spans.py` | `data/derived/bridge_nopier.json`: spans of modelled bridges in which no generic piers, girders or decks may stand; `inspan(x,y,z,what)` |
| `src/views/run.sh` | builds the scene, renders and resolves; can be interrupted and continued |
| `src/views/houhai_fine.py` | finer sports centre and pebble halls for the Houhai view |
| `src/views/haixinsha_fine.py` | finer sails of the Haixinsha grandstand for the views |
| `src/views/grand_lisboa.py`, `fountains.py`, `luohu_port_roof.py`, `station_roof.py`, `station_cover.py` | finer models for the views only, see below |
| `src/views/front_table.py` | writes the lights of own observation (`src/lumen/fronts.json`) for one camera |
| `src/views/sheet.py` | contact sheets for review |

`run.sh [-w px] [-l day|night|both] [-d spp_day] [-n spp_night] [-o dir] [-k] [-r] name…` Scenes and tiles are in `data/tmp_views` and are deleted after each view (about 0.5 GB each).

## Camera keys
lon, lat; `h` metres above ground or `z` metres above sea level; `look` [lon, lat, z above sea level]; `hfov` horizontal angle in degrees; `aspect`; `level` 1 = horizontal lens axis
(vertical edges stay vertical), `cy` = height of the horizon in the picture (0 top, 1 bottom); `range` m; `sun` [azimuth, altitude]; `wet` 0…1 wet streets; `hide` [[lon, lat, radius]…]: these buildings and their signs are left out.
Railway: `rail_detail` m, `train_gap` factor for the spacing, `train_at` [[lon, lat]…] = a train stands at this point. `led_lamps` m: lamps nearer than this are warm white LED instead of sodium.
Sky and haze: `vis_day` m (haze coefficient = 3 / vis_day; default 120000 here, 62000 in the renderer), `clouds`, `clouds_night`, `dusk` 0…1 (0 full night, 1 blue hour), `body` colour of the water. The builder does not pass the first four on, run.sh writes them into scene.json.
`carsfrom` m: no road vehicles nearer than this.
Land use: `fields` radius m, `fields_az` row direction, `bamboo` [[lon, lat]…]. `crop_day`, `crop_night` [top, bottom]: shares of the picture height that run.sh cuts off after rendering (Tsim Sha Tsui: less water by day, all of it by night for the reflections). `extras`: list of {type: railing (line, z, in) | junk (at) | cship (at, size) | led (line, z [low, high], out, cell, e)}.
The other keys (near, signs, ground, terrain, trees, boats_at) are described in docs/lumen.md.

Night: `wind_night` (waves at night, else `wind`), `ev_night` (factor on the automatic exposure), `glow` (light scattered over the city, 1 = normal). `peoplefrom` (no person nearer than this, 12 m).

## Evening light set after own observation
Three viewpoints (Braemar Hill wide and upright, 87th floor in Luohu) were set by eye against the real evening view: `hk_braemar_wide`, `hk_braemar_hill`, `hk_braemar_hill_night`, `sz_st_regis`. Everything taken from there is marked "own observation" (q "o"); no picture and no part of one is in the data.
- `src/views/front_table.py <camera> <scene dir>` holds a table of light fronts, screens and lamps: box in the picture, colour, level, pattern. The ray through the box meets our own building, which gives plane and distance. It writes `src/lumen/fronts.json`. Options: `wall` (takes the direction of the wall behind), `glow` (extra lamp in front), `flood` (hidden lamps on the roof edge), `be` (lit panel), `views` / `not`.
- `src/views/front_check.py <view> <scene dir>` sends rays through the lit parts of each front and lists fronts that have no building behind them. The tracer also leaves out cells of wall patterns with no building within 45 m behind (flag 64). A pattern is a flat sheet: on stepped or tapered towers it stands up to about 13 m before the wall along the line of sight.
- `src/views/front_gap.py <view> <scene dir> [limit m]` measures how far each front stands before the wall straight behind it; `src/views/front_snap.py <view> <scene dir> [write [id,id]]` moves fronts onto the fitted plane of that wall. Order: `front_table.py`, then `front_snap.py` (a new run of the table undoes the snap). Moved so far: the grid block and the amber tower in Kowloon.
- No single flat wall stands behind these fronts, so they keep their own plane: crowns and masts, the observation wheel, free roof letters, the waterfront towers a, c, d and e, the club shed, the pink edge, the library cornice and corner, the top of the framed block. The hour and minute fronts and the lower pattern of ICC differ from the wall by about 7 degrees and stay as set.
- `src/views/model_light_check.py slug...` tests the light parts of a landmark model against its mesh. Ping An, KK100, Canton Tower, Guangzhou IFC and CTF, 1 and 2 IFC, Bank of China, Central Plaza, The Center: no part hangs free. ICC: two parts 1.4 and 2.3 m from the next one.
- Panels carry no writing by rule, except real names of real signs; logos are not drawn.

### Keys for night light
| key | meaning |
|---|---|
| `mood` | set of values in `mood.py`; views without own observation also take the values `REG` for Hong Kong / Macau or the mainland |
| `skytab` | measured sky colours by height, `src/views/skies/*.json`; `veil`, `airc` haze share and its colour |
| `lit`, `win`, `wallk` | share of lit rooms, tint of the windows, darkness of walls at night |
| `streetglow`, `_near`, `_col` | light of the street lamps on the lower walls, computed from the lamp data |
| `lampgain`, `lampcol`, `lamptone`, `lampsplat`, `lamphead` | level, colour and drawn size of street lamps; `lamphead`: near lamp heads also glow from above |
| `bld_lit`, `bld_wall`, `bld_roof`, `bld_h`, `bld_cls`, `bld_add`, `bld_photo` | corrections of single buildings after own observation |
| `roof_edge`, `accents`, `boatfill`, `dark_at`, `trees_at` | lit roof edges, small coloured lights (by rule), more boats at the moorings, unlit buildings, trees beside the camera |
| `adverts`, `adverts_from`, `tenantboards` | display surfaces within this many metres, from this height above ground, become single panels; with `tenantboards` a few evenly lit boards with the whole name of a real tenant of the same building (place on the wall, size and colour by rule), the wall between them stays |
| `whiteboards`, `signlevel`, `neon`, `namemax` | level of white boards and of all other boards, neon tubes, greatest height of free letters (m) |
| `vertsigns` | share of the boards over the pavement that stands upright, characters below each other; the name is real, size and colour are by rule |
| `wholenames` | names nearer than this many metres that the edge of the picture would cut, or that a house beside the camera half hides, are left out |
| `wallfall` | [height m, share]: light on the walls falls off above the shop floors with this height, down to this share |
| `modelgain` | level of the light parts of single landmark models, `*` = all others |
| `onewall` | houses within this many metres get one wall colour from the pavement to the roof (median of the official model; flush outlines on top of each other count as one house) |
| `shopspill`, `spillrange`, `ac_all`, `hkwalls` | shop light on the pavement and how far, air conditioners, Hong Kong walls with first storeys let to trades |
| `near_night`, `soft_night` | leaves nearer than this many metres are out of focus by so many pixels (picture 7000 px wide) |
| `city_night` | 0-1: deeper blacks and clearer lights in the city alone, by the distance in the tiles; sky and water keep their values. The curve comes from the shares of dark and light in own evening photos |
| `bayrange`, `wallrange` | curved walls (340 m) and flat walls (260 m) nearer than this get whole windows |
| `photocoarse` | a photographed wall nearer than 900 m whose photo pixels would cover more than this many picture pixels (3, counted for a picture at least 7680 px wide) is drawn as a modelled wall, one colour per house taken from the photo; 0 = off. Landmark models: photographed walls nearer than 600 m, twice the threshold, plain wall without windows. Small coarse pieces beside sharp ones (stair heads, roof boxes) become plain wall too |
| `works` | building sites on the areas that OpenStreetMap maps as under construction, up to this distance (1000 m; 0 = off) |
| `sun`, `sun_time`, `air_day` | sun by day (azimuth, height in degrees), the date and time it stands there, sight through the haze in metres. 60 km (Tsim Sha Tsui, Peak) is a clear morning after rain, chosen for the picture, not a typical day |
| `farboards` | boards of shops beyond this many metres keep the size of a shop sign (700) |
| `bld_lit` | share of lit windows of single buildings {id: share} |
| `ports`, `portrange` | 1 = containers, moored ships, cargo and small craft from `port_items.npy`; moorings of the camera file then count only if they are `moving` |
| `figures` | radius of the detailed pedestrian figures (95 m) |
| `people`, `parkcrowd` | radius of the people (m), least density on foot paths of parks and promenades |
| `traffic` | how far vehicles go (m), see docs/lumen.md |
| `podium_bld` | rows of `bld_items.npy`: large flat roofs of mapped buildings that carry roof plant by rule |
| `atlas` | width of the lettering atlas in pixels |
| `viewtiles` | sheets of the official 3D map that are used in this view only, e.g. `["11-SE-2C"]` (see below) |
| `dup` | rows of `bld_items.npy` that a landmark model already contains (same walls twice give speckled surfaces); the rows of `bld_hide.npy` (false houses, see docs/buildings.md) are left out in every view |
| `capz` | list of [lon, lat, radius, z]: faces of a mapped footbridge that would come up through the canopy above it stay below z |
| `nolamp` | list of [lon, lat, radius]: single street lamps left out because their post stands inside a house |
| `roofposts` | 1 = street lamps whose post would come up through a roof are left out (Cotai) |
| `headgain` | strength of the headlights of vehicles (0.4; Che Kung 0.35, Cotai 0.3) |
| `noscreens` | 1 = no display surface without a source (set in every camera) |
| `exp`, `ev`, `con`, `lift`, `lsat`, `glare` + `_day` / `_night` | development of the picture |

`src/views/crops.py name W day|night x,y ... [--spp] [--size] [--keep]` renders parts of a large picture at full size, finished exactly like the whole. `KEEPTILES=1 run.sh` keeps the tiles of a finished picture, so that the development can be changed without tracing again.

## Test of the camera position
Against buildings (distance to the outline and roof height), terrain (dem_30, dem_hk5), tree height (canopy_4) and the distance to the nearest visible surface. "free" = at least 6 m from every
building or above its roof, 1.6 m above the ground and 2 m above the trees. Aerial views are positions in free air; street views are at the height of the upper deck of a bus.

## Railway in the scenes
Position, level, structure and strip width come from `rail_phys.npy`, platforms from `rail.json`; only tracks in operation. By rule (q 2), with the same figures as the map renderer
(`src/renderer/src/dress.rs`): girder 1.9 m, parapet 1 m, piers 2.2 m every 32 m, masts 7 m every 50 m, car sizes and train lengths per line, trains at a plain spacing and with a plain livery
in the line colour (no logos, no real livery). Hong Kong tram: rails flush with the road. Inside long-span bridges the girder is left out. In official city tiles with `rail_viaduct` it is left out only where the tile model really has a deck under the track (surface within -1.6…+3.4 m of the track level). Track levels are taken unchanged from `rail_phys.npy` (26 December, 01:51 UTC), which follows the trackbed of the official models.
Tracks without a line id (parts of the Guangshen railway, sidings) carry a train only where `train_at` asks for one; it has a neutral livery and is shortened to the length of the track.
Direction of travel: from the side on which the other track lies; left-hand running in Hong Kong, Macau and on the national railway, right-hand on mainland metros (rule). The head end has white headlights, the other end red lights. Lit train windows: emission 1.25 = 75 cd/m² (assumed).
Yard lighting (q 2): where five or more open railway tracks lie within 40 m, one 20 m mast with white floodlight per 100 m cell, placed at least 2.6 m from any track.
Cuttings: the terrain grid is not cut, the track is lifted to the ground there.

Close to the camera (500 m) the Hong Kong tram is a detailed double-decker (8.95 m, front and rear differ, plain green, no advertising); direction of travel = direction of the mapped track.

## What is decoration by rule, not survey
Vehicles, pedestrians, trains, ships, container stacks (on mapped yards), pond banks and aerators (on mapped ponds), rice fields (on landcover classes; plots, colours and growth are invented), bamboo,
railing. The large screen in `hk_causeway_bay` hangs where the official 3D model has the housing of the real screen (73.2 x 14.5 m, lower edge 18.0 m, upper edge 32.5 m, 1 m in front of the wall); its content is not known, so it shows a calm even glow. The closed wall above and beside it has a weak stray light by rule (q 3). The names on the shop signs are real for the building or shop (OpenStreetMap, Overture) and the projecting panels have the place and size of the register of the Buildings Department (q 1); which name hangs on which panel is by rule (q 3). The light bands of the HSBC building run along the lower chords of its five trusses, read from the model; colour and strength by rule (q 2). Night emission of the landmark models: q 2 (extent and level assumed).

- Tsing Ma Bridge: tower legs, cross beams and tower heads have one plain light grey concrete instead of the official photograph (teal on almost half of the west tower); see `src/landmarks_hk/tsing_ma_clean.py`. The night light of cable bridges is described in `docs/lumen.md`.
- Tsing Ma Bridge, deck side: one plain light grey metal cladding over the whole length, spans and approach, instead of the photographs of the official model (aerial photo with hanger shadows on the spans, a repeating stain pattern on the approach). The shape is the official one. Published descriptions (read as search summaries) name stainless steel cladding along the edges and an approach deck of the same cross-section as the suspended one. Joints every 4.5 m, a quarter of the hanger spacing, are a rule (q 3). `src/views/bridge_detail.py`.
- The brown wall on both sides of the road for about 127 m around the Tsing Yi tower, 2.7 m high, is part of the official Lands Department model. Its purpose is not confirmed by a source.
- Places of the lamps at the foot of the bridge towers are a rule (q 3).
- Pictures over 1000 px use one slot per view for scene, day and night.

### More camera keys
`addwater` list of polygons [[lon, lat]…] of water missing in the shoreline data, open to the river. `leaf` brightness of leaves and lawns at night; `water_night` [r,g,b] light that comes out of the water body at night; `glow` light of the streets on walls; `neartrees` distance up to which trees have small leaves (420 m);
`modelgain` light of single landmark models (replaces the common list), `modelgain_add` the same on top of the common list; `lwall_plain` one colour for the light wall of M+ (not in use). `nosign` names left out in this view; `noscreens` 1 leaves out screens whose content is not known. `accents` small coloured lamps by rule: `share` of the houses, `range`, `level`, `from` = none nearer than this; they are warm or neutral white, `accentcol` 1 keeps the colours of the pictures finished before 28 December 2026. `ambient` has no effect where `eve` is set.
`groundnear` [cell in m, cells, metres ahead]: one finer level of the ground paint in front of the camera (Kwun Tong 0.04 m, 6,000 cells, centred 130 m ahead), so that edges of paving and roads show no steps at full size. `plantdark` 1 (Haixinsha): no light on roof plant of the K11 tower and on the arches of the Children's Palace; the library is brighter at the foot.

### Fronts from own observation: only in their own view
Light fronts, boards, names and lamps read from a photo (`src/lumen/fronts.json`, field `cam`) were placed along one line of sight: direction is right, depth is not certain. They are therefore drawn only in the view they were read for; the Braemar pictures share one standpoint. All other views take signs and boards from the mapped table, the official photographs and models, or the documented list of harbour signs. The light wall of M+ is in all views, see below.

- Braemar: lilac lamps that stood at wrong places on the Kowloon shore were taken out on 28 December 2026, and the shore lamps are warm white. The glass of the Regent Hong Kong has a tint chosen by eye (q 3, `WALLTONE` in `src/lumen/build_scene.py`).
- `sz_st_regis`: a light stays only where a photo or a mapped source shows it. Taken out on 28 December 2026: plates, tubes and signs without a wall or roof behind them, the lines of an arena roof, a mall entrance and a tower crown, three screens of unknown content, and three names (one cut by the edge of the picture, two that stood twice). The round plaza stays.
- `gz_canton_tower`: no lights of own observation. Names come from OpenStreetMap and Overture; wall and height of a name are by rule.

### Light wall of M+ (`mplus_wall.py`, `data/tex/hk_m_plus_wall.png` + `.json`)
- Place: on the harbour face of the official model itself, 110.69 x 65.80 m, turned 4.16 degrees; the light sits in the louvres, there is no panel in front. Spacing of the rows 0.561 m, measured in the official texture.
- Content: the letters "M+" on three colour areas, as the museum describes its night view. Word mark: polygons after the lettering in the official texture. The colours and the run of the areas were chosen for this project (27 December 2026); no measured source (q 3).
- Brightness by rule: white 32 cd/m2 at night; by day a level that stays readable. Lamps in the wall also light roof, park and water.
- The same wall stands in every view, the three Braemar pictures included.
- Walls: official texture on all sides, no rooms and no storeys. Rooms are lit only behind the glass of the two storeys below the podium and in the set-back storey on the terrace.

Checks before every final:
- `src/views/board_check.py <view> <scene>`: framed boards must have all posts on a flat roof, or a wall within 2.5 m.
- `src/views/sign_check.py <scene> [pixels]`: every sign of 14 pixels or more needs a wall within 3 m or a surface at most 7 m below.
- `src/views/front_check.py <view> <scene>`: light fronts must lie on a wall.
- The whole picture is looked over at 100 % in strips.

## Official building models for the views only
`python3 src/views/view_tiles.py VIEW SHEET [MB]` loads one more sheet of the Lands Department's 3D Visualisation Map and writes `data/derived/views_models/hk_tile_<sheet>.npz`, its texture pages and an entry in `index_views.json`
(field `rows`: footprints of `bld_items.npy` that the models replace). `data/models` stays as it is, so the maps do not change. The facade photographs are loaded for the buildings that take up most of the picture, up to 300 MB for a sheet and 90 MB for a building;
the others get the wall colour of their photograph and drawn windows. The raw files are deleted after each sheet, and nothing is loaded while less than 6 GB are free. `LOAD=1` does only the downloads.
North Point and Quarry Bay: 11-SE-2C, 7A, 7B, 7D. Sha Tin: 7-SE-6C, 6D, 11A.

Roads on survey viaducts (`src/lumen/tiledeck.py`, only in views with own sheets): where a road structure of a sheet carries a mapped road, the rule-made deck, parapets and piers are left out. Lane lines, lamps and vehicles stand on the top of the model; undersides are left out of the search, as they are level too. Place and width of the lanes from OpenStreetMap, height from the model (within 2.5 m), paint by rule. A vehicle without a carriageway on the model is dropped.

Footprints inside models: a sheet lists the footprints it replaces by building number. Some mapped outlines carry no number and stayed standing inside the model. `src/views/tools/tiledup.py VIEW -w` finds rows whose area is covered by the model over 80 % and writes them into the camera key `dup` (109 for hk_north_point, 392 for hk_sha_tin, mostly small sheds; one row in hk_sha_tin at 70 % by hand).

Tools for the look at 100 % (`src/views/tools/`): `crop.sh` traces one part of a final from its scene, `whatis.py` names the footprint and the model behind a point, `strips.py` lays a band of a final out in four rows, `fresh.sh` deletes scene and tiles of a view, `place.py` puts the final in place with its JPG.

`accentcol` belongs only to the pictures finished before 28 December. It had been copied into hk_north_point and hk_sha_tin and gave about 330 magenta, blue and turquoise lamps without a source; it was taken out on 29 December and the night of hk_north_point traced again. A new camera must not carry it.
`accentcol` was taken out of hk_mongkok on 29 December as well.
`carsout` [[lon, lat, radius]…]: single vehicles of the rule traffic left out (three in the box junction of hk_mongkok that stood across each other). `signsout` [[lon, lat, radius]…]: single signs left out, there two that stood inside a surveyed canopy so that only their stays were seen.
`pane` [[lon, lat, z]…]: one plain face in a glass front of the official model takes the surface of the pane beside it. `joint` [[lon, lat, radius]…]: closes slivers and bands between the wall strips of near houses (`src/lumen/joints.py`); without it they showed as cords and small plates before the windows. The walls move by a few centimetres at most. Used only in hk_mongkok; other scenes do not change.

Photographs: a building without an outline in the survey list counts as visible (two in 11-SE-2C). The density of the texture pages now counts no picture larger than it is (`official.EXACT`, only for these sheets; the tiles of the maps keep the old estimate). Railings and louvres of photographed buildings, which are transparent pictures in the source, are plain surfaces without windows.

## Luohu station
`src/views/station_roof.py` writes a finer model of the Shenzhen railway station for the views only (`data/derived/views_models/sz_station.npz`); the map keeps its simpler model. The outline comes from OpenStreetMap. The seven roof bays, glazed ridges, girders, gutters and the height of the hall are by rule (q 3): no public source for the roof was found.

`src/views/luohu_port_roof.py` writes a finer copy of the port building (`sz_luohu_port.npz`): rows of cover tiles, hips and a border on the red roofs. The roofs are mapped as tiled pyramid roofs; spacing and height of the rows are by rule (q 3).
Shun Hing Square has two masts, 23.6 m to each side of the middle. From this camera they stand almost behind each other.
No source describes the roofs of Luohu Commercial City (OSM: retail, 6 levels) and of the transport building beside the port; what stands on them is by rule.

## Houhai: sports centre and pebble halls
`src/landmarks_sz/m_nanshan.py` builds both; `src/views/houhai_fine.py` writes finer versions for this view (data/derived/views_models). Outlines: OpenStreetMap; height of the sports centre 52 m (press), of the halls about 30 m (estimate). Where the glass of the sports centre ends and white skin begins is a rule (q 3), no plan found. At night the halls carry no light of their own, because no source shows any; street light falls on them.

## Haixinsha: light at night
No measured light data for these buildings; levels are assumptions after public photographs (q 3). Sails: floodlight from the foot and from one side, neutral white. Landmark models at 0.5 of their drawn light, museum 0.065, library 0.17, IFC 0.07 (key `modelgain`). Crowns without a source are neutral white and not brighter than the Canton Tower picture has them. No coloured lamps, no screens of unknown content.

## Status
28 December 2026, 19:30 UTC.
- Finished and accepted: hk_braemar_wide (night), hk_braemar_hill (dusk and night), sz_st_regis (night), hk_mongkok, hk_peak_front (10,000 px), hk_west_kowloon and sz_houhai day and night, sz_futian_aerial day and night, hk_causeway_bay (night), hk_tst_promenade, gz_canton_tower and gz_haixinsha, hk_kwun_tong_b, hk_tsing_ma and hk_che_kung_viaduct day and night.
- Next, in this order: mo_peninsula, mo_cotai (finals released), shore of hk_tst_promenade (day), sz_luohu, hk_north_point, hk_sha_tin (preview first).
- Set, but not drawn: hk_kwai_chung, sz_lianhuashan, sz_north_station, gz_pazhou, gz_tianhe, gz_shamian, fs_dongping, pr_shenzhong_bridge, zh_fishponds, pr_humen_bridge, sz_xiasha. Their camera files stay.
- Dropped: `cams/dropped/` (sz_qianhai, jm_kaiping, fs_zumiao, replaced by fs_dongping).

## Macau
- Grand Lisboa: `src/views/grand_lisboa.py` writes a finer copy for the views (`data/derived/views_models/mo_grand_lisboa.npz`); the map keeps its model. Petals, shaft bands and dome are gold-toned mirrored glass in panes. That the tower is clad in such glass comes from summaries of the pages of the Skyscraper Center and Archello found by a search; the size of the panes and the exact tone are chosen (q 3). The light pattern at night is unchanged.
- The round building in the middle of the roundabout Praca de Ferreira do Amaral (OSM way 544119836, only `building=yes` and a height of 21.6 m) and its 16 signs are left out: no source says what it is, and an artwork is mapped in the middle.
- Cotai: 15 small and middle-sized blocks along the avenue and beside the Parisian are left out, because the data give only a footprint and an estimated height.
- Names left out because they stand on the wrong building: "新濠天地" and "氹仔彩蝶坊" on the peninsula; Wynn Palace mall and "Pony & Plume" on the Londoner; a pastry shop on a foot of the Parisian's tower.
- Bank of China tower: `src/views/roof_dark.py` writes a copy in which only the outer walls of the crown are lit, not the inner sides of the parapet and the boxes on the roof.
- The letters on the roof edge of the Wynn tower are left out on the peninsula: they face away from the camera, half behind the parapet, and only their light would be seen.
- Fountains of the Wynn lakes: `src/views/fountains.py` writes finer copies of the two Wynn models, in which the jets are columns of drops instead of cones. Places, number and heights of the jets are a rule (q 3).
- Vehicles: left-hand traffic, white buses and minibuses, black taxis with a cream roof.
- Hotel models at night: every window and every wall has one light level (mean over the connected faces of one plane, colour and material). The light of the Grand Lisboa keeps its pattern.

## Vessels
The green and white double-ended ferry stands only on the two mapped Star Ferry lines (OSM ways 224759247 Central to Tsim Sha Tsui, 4187007 Wan Chai to Tsim Sha Tsui) and where a camera file sets it. On all other ferry routes `boats.py` draws a plain white passenger catamaran, 28 x 8 m, without name or company colours (generic shape, q 3).

Container ships placed with the key `extras` carry dim side lights and a dark wheelhouse, as under way.
Camera key `treesout`: single trees left out, [lon, lat, radius in m].

## Bus stops
A stop or shelter whose mapped point lies on the side of the central reserve of a dual carriageway or on a carriageway moves to the nearest free kerb (rule in `src/lumen/street.py`, since 28 December; accepted pictures drawn before may still show one on the reserve). Stop plates give no light of their own.

## Known limits
Street level shows every simplification; therefore only Mong Kok and Causeway Bay are street views. Bare lots stay bare where no buildings are mapped (Qianhai, West Kowloon east of M+).
Under the Sai Van, Tsing Ma and Kap Shui Mun bridges the railway tracks were up to 20 m below the deck before the last rail run; no close views there.

## Elevated stations in Hong Kong
- Roof of Kwun Tong station: `src/views/station_cover.py` takes it unchanged from the building model of the station in the Lands Department 3D Visualisation Map (sheet 11-NE-18D, model B413781926201063C0): 3,223 m2, underside 21.92, edge 22.7, raised strip 23.21 m above mean sea level. The model fills the room under the roof with a solid body, so the inner part of the underside and the edge at both ends are closed by hand at the same heights. Colour plain grey (own choice). Not in the source and drawn by rule (q 3): one row of plain posts, 12 m apart, along the middle of the platform. The Lands Department building outline and the indoor map give no roof height.
- Sha Tin Wai station is drawn whole (`station_cover.py` mode `whole`) from sheet 7-SE-11C, model B381302642401063C0: 1,595 faces, open under the roof with its own posts, highest point 25.1 m above mean sea level. Faces above 19.5 m count as roof (grey), the rest is plain concrete; colours are our own choice (q 3). Our block of the station (building row 855213) is left out.
- Platforms: `rail_mesh.py` draws the whole surveyed outline (`hk_station_levels.json`) where there is one, before only a strip of 3.6 m behind each platform edge. Kwun Tong is one island platform of 1,831 m2; openings for stairs and lifts stay open.
- No masts under a roof; the contact wire runs just below it.
- Viaducts from the official models keep their real width (at Kwun Tong 9 to 17 m, solid between the tracks where the siding lies). New on them: the concrete strips under the rails as on the other viaducts (by rule), rails at least 0.20 m above the measured deck, no parapet across a neighbouring track. Between the end of the official deck (x 54,115) and the station (x 54,160) no official surface was found; the deck there is ours, by rule.
- Night over a lit viaduct: 24 samples per pixel leave cloudy noise beside the rails and on the train roof (weak light from many lamps and train windows). Kwun Tong has 96 samples there (x 2560-4096, y 1280-3840), set in with a soft border.
- View key `noscreens` also leaves out the advertising panels that `adverts` puts beside real names. `nosign` compares the name without leading blanks (names that exist only in English were missed before 28 December).

### Lost numbers in names (28 December)
The clean-up of the names in `src/lumen/signs.py` had taken the leading number of some names for a house number: 9 signs of 7天连锁酒店 (7 Days Inn) read 天连锁酒店. `build_scene.py` puts the 7 back while it reads `signs.parquet`. 24 names are only 号楼 (a block number without the number); none of them stands within 3.5 km of the mainland cameras.
