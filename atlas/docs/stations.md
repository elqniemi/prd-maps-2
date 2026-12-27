# Stations

Dimensionally true cut-aways of metro stations, made by one generator in two forms: in-map meshes for the atlas renderer, and single station plates.

## Use
```
python3 src/stations/make.py --set hk  --stage map                            # meshes for the map, 98 Hong Kong stations
python3 src/stations/make.py --set hk  --stage json,plate --width 6000        # day plates; --stage night = same scene, own lights
python3 src/stations/make.py --only admiralty --stage layout                  # typography only, from the stored render
python3 src/stations/make.py --set osm --only gongyuanqian --stage map,json,plate
bash src/stations/stnrt/build.sh <target dir> [training scene.scn]             # path tracer, profile guided when a scene is given; its path goes into STNRT, scratch folder into STN_TMP
python3 src/stations/batch.py [--set hk|cn] [--n N] [--list]   # unattended, resumable series, day and night plate from one scene build; hk = 99, cn = the 66 mainland plates. data/stations/plates_last: slugs to draw last
python3 src/stations/make.py --set rule --stage map                            # mainland stations built from the rail model
python3 src/stations/contact.py out.jpg slug,slug <columns> <cell width>       # contact sheet of finished plates
python3 src/stations/sheet.py out.jpg <columns> <tile width> hk|osm|slug,slug  # contact sheet of map meshes from the map camera
```
Long renders run through `src/common/slot.sh`.

## Files
| file | content |
|---|---|
| `data/stations/<slug>.json` | storeys, rooms, tracks, platforms, exits, connectors with elevations and q flags |
| `data/stations/mesh/<slug>.npz` | o f8[2] PRDTM origin; v f4[N,3] local x, y, z above mean sea level; f u4; c u1 rgb; m u1 material; e f2 night emission (linear rgb, 1 = office window); part u1 |
| `data/stations/mesh/<slug>_cut.json` | slug, o, floor_z, zmin, zmax, lip (opening at street level), footprint, floors, box (area opened as a hall), tubes (passages longer than 60 m that stay closed), near_wall (state of the wall towards the camera), hide + hide_xy (own halls), grade (terrain corrections), ground_pts, ground_ref (terrain file the surface parts stand on) with its mtime and size, q |
| `data/stations/underground_platforms.json` | platform polygons of OpenStreetMap without `layer`, `level`, `location` or `tunnel` tag whose tracks within 8 m all run in tunnel: id, kind (w way, r relation), centre x, y, area. They do not belong on the ground |
| `out/stations/<slug>.png`, `.pdf` | plate; all text in the PDF is vector text |
| `out/stations/<slug>_night.png`, `.pdf` | night plate |
| `data/derived/hk_station_levels.json` | storey elevations of the 98 stations, for other modules |

part: 0 floors, 1 walls and rooms, 2 platform edge, doors, signs, 3 trains, 4 tracks and tunnel lining, 5 escalators, stairs, lifts, 6 lights and fittings, 7 people, 8 earth section, 9 pit floors, 10 street edge, 11 street exits, 12 raised structure, 13 closed passages and dressing (map), city (plates).
`data/stations/check/<slug>.json` holds the automatic check of each plate: writing over writing, writing off the page, surveyed exits without a sign, exits mapped only in OpenStreetMap, enclosed white areas (these can be real gaps, for example between viaducts).

Two further tests (`src/stations/audit.py`, also run for each plate) use the finished 3D scene and share no code with the part that builds it:

- **Floors**: share of every surveyed platform and concourse floor that the plate camera sees, against the share it would see without walls, earth faces and city. Platforms losing more than 30 % are listed.
- **Walls**: for every house on the block with an official model, the official wall area that is really drawn. Listed: less than 70 % with any wall near it, or less than 90 % with the official wall itself where the house is drawn from its model.

`python3 src/stations/audit.py [slug,slug]` runs both without rendering; results in `data/stations/audit.json`. Limit of the wall test: houses without an official model are not covered.

Rules for the cut, all in `scene.py` and `city.py`:

- The surveyed track area contains shafts and side rooms. Trackbed and track walls follow the tracks themselves (3 m either side); platforms and rooms keep their surveyed outline.
- Ground stays up to the trackbed of a shallow platform storey wherever it hides no deeper storey from the camera.
- The opening has a working margin of 2.6 m around the station. It steps back around houses that reach only a little into it, so their fronts stay whole. Surveyed rooms and tunnels are never covered.
- Remains of cut canopies and signs that touch nothing are left out.

Platform floors whose height in the indoor map contradicts the official city model are corrected through `data/stations/level_fix.json`; the station JSON keeps both values (`z`, `z_indoor_map`, `z_source`, `q`).

`grade` is applied to the terrain in list order: w = smoothstep(clip(1 - d/feather, 0, 1)), z = min(z, z_grade)*w + z*(1 - w).

## Sources and licences
| data | source | licence |
|---|---|---|
| Hong Kong stations: storeys, units, openings, platform edges, connections, exits, shops | 3D Indoor Map (MTR stations) and 3D pedestrian indoor network, Lands Department, via portal.csdi.gov.hk / static.csdi.gov.hk | free commercial and non-commercial use with attribution, "as is": Hong Kong map data from CSDI Portal (portal.csdi.gov.hk), © The Government of the HKSAR, Lands Department |
| stations elsewhere, streets, greenery | OpenStreetMap extract | ODbL, © OpenStreetMap contributors |
| running tracks, termini, track structure | `data/derived/rail*` | docs/rail.md |
| buildings, landmark models | `data/derived/bld_*`, `data/models` | docs/buildings.md; outside Hong Kong this includes GlobalBuildingAtlas, CC BY-NC 4.0 (non-commercial only) |
| kerbs, carriageways, road decks, markings around Hong Kong stations | `data/derived/hks_*`: Highways Department, Transport Department, LCSD of the HKSAR via DATA.GOV.HK | DATA.GOV.HK terms, attribution |
| Hong Kong buildings on plates | official 3D building models with facade photographs, Lands Department | as the first row |
| wall colours of the older MTR stations | Liang & Xiang, JAIC 39 (2025), read from the table in generated-hk-twin-game | facts, cited |
| terrain, land cover, canopy | `data/derived` | docs of the terrain module |

## Quality
| class | stations | plan | heights | output |
|---|---|---|---|---|
| q 0 | 98 in Hong Kong | surveyed | published per storey, z = mPD - 1.23 m | map, plate with depths |
| q 1 | Hong Kong West Kowloon and 65 mainland stations with mapped platforms | platforms, underground outlines, passages and exits as mapped in OpenStreetMap | by rule: first basement 7.0 m below the street, then 6.5 m per storey, moved onto the track heights of docs/rail.md | map, plate without depth figures |
| q 2, with plate | Civic Center (Dongguan) | only a strip of the platform is mapped, width by rule | by rule | map, plate without depth figures |
| q 1 and q 2, map only | Foshan West (q 1), Shunde College (q 2) | as above; too little is mapped around them for a plate, and the metro at Foshan West lies wholly under the railway station | by rule | map |
| q 2 | mainland interchanges without mapped platforms | outline and tracks mapped, platforms by rule | from docs/rail.md, by rule | map only: outline, tracks, platforms, trains; no halls, rooms, passages or figures |

- A hall is drawn only where the outline is mapped as underground. Mapped platforms up to 1.9 m short of the train are widened to it.
- Earth walls in the map meshes: a wall ends where the view ray to the lowest storey behind it passes, so that none stands in front of the station. One function for both modules: `trim()` in `src/renderer/openwalls.py`, called by `write_map` in `scene.py`.
- Platform floors taken from the official 3D structure model instead of the indoor map (`level_fix.json`; trackbed measured, rail = trackbed + 0.22 m and floor = rail + 1.10 m assumed), m above mean sea level: Kwun Tong 18.49, Ngau Tau Kok 13.91, Kowloon Bay 14.26, Shek Mun 14.14, Ma On Shan 23.71, Wu Kai Sha 23.94, Kowloon Tong East Rail 18.44, Airport upper level 16.87.
- Airport: the survey's two level names carry the platform numbers the wrong way round compared with its own platform edges; the plate follows the edges.
- Foshan West: platforms of the main-line station that cross the metro track are left out.
- Mainland stations with fitted interiors: 68 (Guangzhou 57, Foshan 8, Shenzhen 2: Futian Checkpoint and Nanyou, Dongguan 1). 66 of them have plates; Foshan West and Shunde College are on the map only. The 14 Shenzhen interchanges without mapped platforms are on the map only.
- See "Mainland stations by rule" for the other underground stations on the mainland (map only).
- The lists of the mainland stations with plates are `SZ`, `FS`, `DG` in `src/stations/rule_station.py` and the set in `osm_station.py`.
- In Hong Kong only exits of the survey are shown.
- Storeys with more than one floor height (`steps.py`): at 26 stations the indoor map gives one height for a storey whose parts lie at different heights in the official walking network. Those storeys are split at the network heights; floors agree with the network to 0.07 m (Shek Kip Mei 0.27 m). Passages that rise evenly are sloped as in the network (Tai Koo 9 %, Shau Kei Wan 13 and 23 %). Level labels give the height of the storey proper.
- Moving walkways that would be steeper than 22 % (Hong Kong 29 %, Admiralty 46 %) are drawn as escalators, a reading of the heights, not a surveyed type.
- Objects the survey calls "Ramp" but steeper than 45 % (18 at 13 stations) are drawn as steps, above 100 % as a plain change of level (Fanling, Kwun Tong, Po Lam, Quarry Bay).
- 44 stair and escalator ends at 27 stations lie outside every surveyed floor, mostly at neighbouring buildings and subways. Each has a short landing at its surveyed height (dressing).
- Hong Kong West Kowloon: exits D, E, F, L, M and P are mapped where the ground is cut away on the plate, so they have no sign.
- Stair flights and landings missing between two surveyed ends are completed by rule and carry q 2 in the json.

### Fittings of the 68 mainland stations
OpenStreetMap has platforms, tracks, halls, passages and exits there, but hardly a stair. `equip.py` completes them by rule, in the plates and in the map meshes. All of this is q 2 and none of it is surveyed; mapped parts are not moved.

| made by rule | number |
|---|---|
| flights of escalators and stairs between platform and hall, 2 to 4 per platform | 501 |
| lifts, one per platform | 127 |
| exit stairs with canopy at mapped exits | 301 |
| short passages from a hall to a mapped exit | 104 |
| halls over platforms that have none mapped | 86 |
| joints between mapped pieces of one hall, up to 32 m apart | 17 |
| gate lines / groups of ticket machines / service counters | 354 / 211 / 182 |
| station rooms | 922 |

- Platform screen doors have full height everywhere below ground.
- Platforms without a stair because no hall lies over them or they are too narrow: Guangzhou East (Line 11 transfer hall), Higher Education Mega Center South, Tanwei, Wanshengwei, Kuiqi Road (side platforms of one level each).
- Guangzhou South: waiting hall 9.6 m above the rail deck by rule (floor, stairs, seats). The plate shows the far part of the roof and takes away the near half of the rail deck, so that the metro below can be seen. On the map the roof is the landmark model of the renderer.
- Tracks are drawn on the storey of the platform they run beside; lines that only cross are left to their own storey.
- Names of eight railway stations carry 站 as in the table `FULL` in `equip.py`, used for titles, building labels and direction signs, and the same on the maps: 广州南站 Guangzhou South Railway Station, 广州东站 Guangzhou East Railway Station, 广州北站 Guangzhou North Railway Station, 广州白云站 Guangzhou Baiyun Railway Station, 佛山西站 Foshan West Railway Station, 佛山火车站 Foshan Railway Station, 东莞西站 Dongguan West Railway Station, 深圳北站 Shenzhen North Station. The Foshan forms are from the station list of Foshan Metro Line 3 on Wikipedia; the others are usual forms, not checked against a page of the operator. All other names follow rail.json. Lines are listed when in service, also where their platforms are not mapped.
- Direction signs name two termini where a line branches. Ring lines have none: their signs name the next station.
- Exit letters come from the station data and, where a drawn stair reaches the street at an exit missing there, from `data/derived/entrances.parquet` (OpenStreetMap). Exits mapped without a letter, and exits below a roof or deck, carry no sign.
- Platforms at one height but more than 150 m apart get a label each.
- A platform without a mapped storey takes the layer of the track beside it (`own_storeys` in `osm_station.py`). Mapped storeys stay, their order against the tracks is kept, and both platforms of a line lie on one storey.
- Against the mapping: Huangsha (Line 6 two storeys below Line 1) and Jiahewanggang (Line 14 one storey below Lines 2 and 3), after track layer and the station pages on Wikipedia. Caihong Bridge keeps Line 11 above Line 8, after the platform tags and Wikipedia, against the layer of the Line 11 track.
- Lines named in the title of a plate without platforms in the drawing, because OpenStreetMap has none there: Guangzhou Railway Station (Guangzhou-Shenzhen Railway, its platforms carry no line), Canton Tower (tram THZ1), Guangzhou South (six railways, platforms without a line), Futian Checkpoint (Line 10), Hanxi Changlong (GHZ), Caihong Bridge (Line 13), Martyrs' Park (Line 12).
- Guangzhou Railway Station: Line 11 runs through without stopping. Its platforms are built and drawn, but without train, passengers, label or line badge. No other station outside Hong Kong has such a line (713 checked against rail.json).
- The view is taken from the side where the buildings along the street stand behind the opening. Where that view would lie against the light, the plate sun comes from azimuth 108 instead of 232 degrees.

### Depth order not settled
The sources disagree and none decides; the meshes are left as they are.

| station | open question |
|---|---|
| Shenjing | track of Line 7 one layer below the intercity, 1.5 m in rail.json; both platforms mapped on one storey, drawn on one |
| Xinshixu | Line 12 below Line 14 by layer and rail.json; one copy of the Wikipedia page puts Line 14 on the lowest storey |
| Shenzhen North | Lines 4 and 6 on one height in rail.json and in the mesh, track layers 4 and -2 |
| Linhe West, Shahe, Xiancun | track layers differ by one, rail.json has both lines within 1.6 m; drawn on one storey |
| Shayuan | Line 8 below the Guangfo line by layer, 6.8 m above it in rail.json; the mesh follows rail.json |
| Hubei | Line 5 two layers below Line 2, only 0.8 m in rail.json |

- Canton Tower stands at full height on an upright page.

### Surroundings of the mainland plates
- Buildings with a landmark model (`data/models`) are drawn from it. Where a model up to 60 m high touches the opening, its ground stays as far as it hides no hall, exit or own track (`stands` in `scene.py`); where the model is cut, a plain section face with floor lines closes it. The face is dressing, the storey height of 4.85 m in it is a rule. Cut this way: Guangzhou Railway Station, Guangzhou East, Futian Port.
- Main-line platforms within 3.4 m of the street level lie on the ground, without a pit.
- Large pieces of ground in front of the station stay, so the opening follows the passages (Guangzhou South, Tanwei, Haibang).
- Passages that end in the mapping without an exit get a wall at the last mapped point. The wall is by rule: OpenStreetMap does not say how the passage goes on. 102 ends in the 68 stations.
- Paths, zebra crossings, steps, car parks, railway land, construction sites, bus shelters and single trees: OpenStreetMap, extracted once with `osm_load.py <pbf> <out> street <boxes>` to `data/raw/stations/ctx_osm_street.pkl`. Lawns: greenness of the terrain module's ground colour. Trees: canopy height above 2.5 m. Paving joints, parking bays and road centre lines are dressing.
- Houses that only the height data shows, not OpenStreetMap, are left out directly in front of a modelled station building.
- Airport North: terminal 2 is 1.2 km long and would have to be sliced, so it is not on the block; the plate shows the station and open ground.

### Mainland stations by rule
559 underground metro stations in Shenzhen, Guangzhou, Foshan and Dongguan (`make.py --set more --stage map`). Map only: opening, tracks, platforms, trains and mapped exits; no halls, passages, rooms or figures. Every `_cut.json` of this set carries `"by_rule": true` and its class `q`.

- Tracks: mapped in OpenStreetMap at all of them. Platforms: mapped at all platforms of 234 stations (q 1); at the other 325 at least one is placed by rule between or beside the tracks, from their spacing (q 2).
- Heights: from docs/rail.md, which sets most of them by rule from the mapped layer. They are estimates at all 559 stations.
- Trains: car type and length per line. Tracks run 14 m past the platform.
- Mapped exits (`railway=subway_entrance`) stand at the surface; nothing joins them to the station.
- Not counted here: stations of the intercity railways and airport expresses, and stations with an above-ground line.

### Macao and the Zhuhai airport intercity
Six openings by the same rule (`make.py --set extra --stage map`, list `XTRA` in `rule_station.py`), map only, q 2, `"by_rule": true`: barra, hengqin (intercity), hengqin-lrt, wanzai-north, shizimen, zhuhai-chimelong.
- Mapped: two tracks in tunnel at each, street exits at Barra (A, B, C; D1 and D2 are mapped below ground and not drawn), Hengqin (1, 5 to 9, 11), Wanzai North (4), Shizimen (1, 2). Hengqin also has the outline of the intercity station and of the platform storey of the light rail. No platform is mapped at any of them, so there is no plate.
- By rule: platform between the tracks, 46 m on the light rail (four cars of 11 m), 202 m on the intercity; trains of two and of eight cars; heights from docs/rail.md.
- Hengqin light rail: the rail module has one track that ends at the stop. The opening uses both tracks mapped in OpenStreetMap (the second is mapped as a siding), level at the height of the stop.
- Lotus and Union Hospital are above ground (tracks mapped as bridge).

Left out because the mapping does not fit together: feixiang-park, tianhe-south (no platform fits the tracks), baiyun-culture-square, donghu (a line without a platform), pazhou (tracks do not fit), zhenlong, nanzhuang (two levels too close), meitang (one track only), zhenmei, sun-yat-sen-university-sz2 (tracks not mapped).
Left out for the picture (45):
- landmark model in the opening: airport-sz2, baiyun-airport-south, dongguan-railway, guangzhou-baiyun, hongling-south
- turns OCT Baochen to glass: bao-an
- viaduct longer than 40 m over the opening: cangbian-road, chentougang, chigang, fenghuang-xincun, honghu, huaide, huangmugang, jianshe-6th-road, liyumen, modiesha, pingshan, renmin-south, ruyifang, tianhe-zhucun, tongfu-west, wanqingsha, xiaobei, xingye-east-road, xintang, yangji, yuancun-shanding, zhangcha, ziyuangang
- turns Nanshan Zhigu to glass: chaguang
- mapped water in the opening: diyuan, guangzhou-women-and-children-s-medical-center, haixinsha, huchong, railway-park, yihai
- turns Changfu Jinmao Tower to glass: futian-bonded-area
- turns two towers with their own model to glass: hi-tech-south
- turns China Merchants Bank headquarters to glass: hongshuwan-south
- turns R&F Yingtong to glass: huacheng-square-north
- turns CITIC Plaza to glass: science-museum
- turns a 250 m tower with its own model to glass: shenwan
- turns Ping An Finance Centre to glass: shopping-park
- turns China Hotel to glass: yuexiu-park
- track comes above ground: zhangbei

## What is measured, and what is dressing
- Published in Hong Kong: floors, room outlines, platform edges, door positions, gates, escalators, stairs, lifts, exits, shops, counters, machines.
- From type data: car count, car length and doors of the trains.
- Dressing, chosen for legibility, not surveyed: trains being present, people, columns, benches, light fittings, room contents, tunnel lining, viaduct piers, overhead-line masts, street traffic, shopfronts and projecting signs (no names), roof plant, canopies over street exits.
- Earth colours are 5 m depth steps, not geology. Upper floors are cut back in steps so that lower ones are visible.
- Plates stretch heights by the factor in `view.stretch` of the json (1 to 2.3); all printed heights are true. The map meshes are not stretched.
- Heights on plates count from the median published street-exit storey.
- Columns under road decks stand about every 26 m by rule where no pier is surveyed (q 2). Driveways, vehicles and people are dressing.
- Hong Kong West Kowloon: no indoor survey exists in the Lands Department data, so plan q 1 (14 mapped platforms, tracks to their buffer stops, passages), heights q 2 by rule, one common excavation, no depth figures.
- Tracks run 1.62 m off the platform edge and follow the mapped alignment beyond the platforms. Where the line derived from the edge bends away at a platform end, the mapped track takes over from the last point where both agree within 0.4 m. Extensions under construction are not continued.
- The 5 m terrain model of Hong Kong contains decks and podiums. Under elevated and at-grade stations the ground therefore comes from the published exit storeys. Which stations stand free follows from the official storey ordinals and the mapped track structure; Racecourse is set by hand.
- Buildings of the official Hong Kong sheets: a house standing whole on the block, or with facade photographs, is shown as modelled. Cut houses and terraced houses whose shared wall belongs to a neighbour are drawn as prisms on the footprint in the average colour of their sheet model; their window pattern is dressing. Storeys, columns and rooms in cut buildings are dressing. Houses with less than 30 % of the footprint on the block are left out.
- Facade photographs of the Lands Department show real shop and company names. They are used as supplied; signs drawn by the generator carry none.
- Photographed terrace houses with a missing side wall get a plain inner wall in their average colour (dressing). Overhanging upper storeys belong to the nearest house of fitting height.
- Pit floors that would lie above the terrain as thin rims stay street; walls below a wider pit floor reach up to that floor.
- Clean glass instead of the facade photograph, whose reflections look warped: International Commerce Centre, The Cullinan, Chater House, CCB Tower. Colour from the photograph, panes by rule.
- Window grids follow one direction per flat wall (`walldir.py`), otherwise uneven photo models tear the panes.
- Street names are set where nothing stands over or in front of them; otherwise they are left out.
- Storeys that share a name in the survey: landings filed under the name of the platform get no label (Quarry Bay, Sheung Wan), the two Island Line platforms of Central carry their numbers, the two concourse floors of Sheung Wan share one row.
- Lok Ma Chau: the survey names no exits, so the plate shows none.
- Ho Man Tin, Exit A1: the surveyed ramp ends 4.4 m above the road (34 % steep). It is drawn down to the road (7 %).
- Levelled ground beside a surveyed exit on natural slopes stays short, so that the hillside is not cut away (Lai King, Disneyland Resort, Hung Hom, Kwun Tong, LOHAS Park, Mong Kok East). At Lai King the hill stands more than 14 m above the tracks. There the slope is short only near Exit A1; in front of the platforms the hill is taken away so that platforms 3 and 4 are visible (plates only).
- Ledges narrower than about 0.9 m on pit walls go to the deeper pit beside them (plates only).
- Footbridge pieces that touch neither the ground, the station nor a longer deck are left out.
- Buildings on plates stand at full height. One is cut only if more than 25 m and more than a quarter of it would go and the plate would otherwise grow by more than a quarter, or if it would stand in front of the station. Cut neighbours share one level.
- No building is sliced upright at the edge of the block or the opening: it stands whole, with its own ground under it, or is left out. Only wide podiums above a station (IFC mall, Four Seasons, K11, V Walk) are shown as a section at the opening.
- The Cullinan: the closed base up to the podium deck, of which only the part below the towers is drawn, is by rule.
- A shortened building ends in a level section: dark faces where walls and core are cut, bare floor below. The core is placed by rule, not surveyed. Core size (about a third of the floor) and columns are by rule. The real height stands under the name.
- What remains of a cut podium whose tower is left out is left out too.

- Buildings drawn shorter than they are, with the real height under the name: International Commerce Centre (484 m, Kowloon), Cullinan West (178 m, Nam Cheong), The YOHO Hub (140 m, Yuen Long), MOKO (40 m, Mong Kok East).

## Night
- LED screens on buildings (`led.py`): place and size from the official signboard register as prepared in docs/lumen.md; the large screen of SOGO Causeway Bay, which the register lacks at that size, was measured on the official photo model (about 27 x 21 m). The picture on them is an abstract colour field.
- Weak service lamps every 9 m along the running tunnels are dressing.
Same geometry and view as the day plate, one scene build for both. Light sources:
- ceiling lights of halls and platforms, 3 m above the floor on a 7 m grid, also over atria and foyers but not over planting, and following sloped floors; small exits 2.1 m on a 2.6 m grid, dimmer
- street lamps at their surveyed places (by rule every 24 m where none are surveyed), with a lantern distribution that throws more light along the road
- headlights with their patch on the road, tail lights, lit bus windows
- shopfronts and signs of the generated houses; in front of modelled and photographed houses only light, no signs
- windows lit by rule (`stnrt/src/room.rs`): panes of clean glass by floor, by zone of 24 m or by room of 6 m; behind them ceiling lamps, desks, back walls, people and blinds. Punched windows: a share of up to 42 %, with curtains or a plain room. The rooms are drawn as if seen from slightly below, because the true 35 degree view down would show floor only. The lowest floors mirror the street faintly
- the `e` value of the landmark models, multiplied with the photograph where the wall carries one
- glass of modelled towers without facade photographs: the same offices by rule as behind other curtain walls (`M.rooms` in `city.py`); parapets, plant floors and Canton Tower stay without
- Hung Hom: a few lamp posts on the open yards, where the survey has none (dressing)

Every lamp that adds visibly to a surface gets its own shadow ray, the strongest first until less than 3 % of the light is left; one ray stands for the rest. Small bright faces (vehicle lights, lamp heads) are left out of the indirect light, since the lamps already carry it. Detached low houses get no shops.

Which windows and shops are lit, the goods in the shop windows, the traffic and the colours of shop signs are dressing.

## Page
- Heights stand at the level labels only; exit signs carry the number. Two openings of one exit less than 30 m apart share a sign.
- Label dots and platform discs avoid places covered by a storey, stairs, escalators or an exit canopy.
- Where a platform lies on a storey the survey calls a concourse (Hong Kong, Sunny Bay, Tai Wo), the platform number is added to its label. Hong Kong station: the survey has platforms 1, 3, 4 and an unnumbered "Future Platform", no platform 2.
- Kowloon Tong: the landing of exit B is filed as "Platform Level" in the survey and is not labelled.
- Level labels stand in order of depth; the side and the end point of each leader are chosen so that leaders do not cross.
- `data/stations/check/<slug>.json` lists automatic findings: crossing leaders, writing over writing, exits or platforms without a sign, holes, houses with missing walls.

## Path tracer
`src/stations/stnrt` (Rust, CPU, AVX-512): visibility is rasterised, sun shadows use a tree in light direction with whole blocks of rays, indirect light is sampled at a third of the picture size along Owen-scrambled Sobol points, with more samples where the first round is noisy, then filtered and brought back along the surfaces. The picture is kept in 20 bytes per pixel and written tone mapped. Clear panes reflect with one exact ray, so they show no noise. Glass filters light once per pane; the earlier version counted panes several times, so shadows below glass are now slightly lighter.
Working fonts `data/raw/stations/fonts/stock-*` and `data/stations/glyphs.pkl` are caches and may be deleted.

## Blocked hosts
Refused by the network, not used: data.map.gov.hk, open.hkmapservice.gov.hk, geodata.gov.hk, 3d.map.gov.hk (alternative downloads of the Lands Department 3D data), opendata.mtr.com.hk (MTR station and line lists).
