# Stations

Dimensionally true cut-aways of metro stations, made by one generator in two forms: in-map meshes for the atlas renderer, and single station plates.

## Use
```
python3 src/stations/make.py --set hk  --stage map                            # meshes for the map, 98 Hong Kong stations
python3 src/stations/make.py --set hk  --stage json,plate --width 6000        # day plates; --stage night = same scene, own lights
python3 src/stations/make.py --only admiralty --stage layout                  # typography only, from the stored render
python3 src/stations/make.py --set osm --only gongyuanqian --stage map,json,plate
bash src/stations/stnrt/build.sh <target dir> [training scene.scn]             # path tracer, profile guided when a scene is given; its path goes into STNRT, scratch folder into STN_TMP
python3 src/stations/batch.py [--set hk|cn] [--n N] [--list]   # unattended, resumable series, day and night plate from one scene build; hk = 99, cn = the 68 mainland stations of class q 1. data/stations/plates_last: slugs to draw last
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
| q 1 | Hong Kong West Kowloon and mainland stations with mapped platforms | platforms, underground outlines, passages and exits as mapped in OpenStreetMap | by rule: first basement 7.0 m below the street, then 6.5 m per storey, moved onto the track heights of docs/rail.md | map, plate without depth figures |
| q 2 | mainland interchanges without mapped platforms | outline and tracks mapped, platforms by rule | from docs/rail.md, by rule | map only: outline, tracks, platforms, trains; no halls, rooms, passages or figures |

- A hall is drawn only where the outline is mapped as underground. Mapped platforms up to 1.9 m short of the train are widened to it.
- Class q 1 on the mainland: 68 stations (Guangzhou 57, Foshan 8, Shenzhen 2: Futian Checkpoint and Nanyou, Dongguan 1). Class q 2: 14 Shenzhen interchanges. No single plates for q 2.
- The lists of the mainland stations are `SZ`, `FS`, `DG` in `src/stations/rule_station.py` and the set in `osm_station.py`. Macau has none: the Taipa line is elevated.
- In Hong Kong only exits of the survey are shown.
- Stair flights and landings missing between two surveyed ends are completed by rule and carry q 2 in the json.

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
- Footbridge pieces that touch neither the ground, the station nor a longer deck are left out.
- Buildings on plates are cut at about 60 m, those in front of the station are glass or left out over the excavation, landmark models are opened together with the ground.

## Night
Same geometry and view as the day plate. Light sources: ceiling lights of the halls and platforms (3 m above the floor on a 7 m grid; small exits 2.1 m, closer and dimmer), street lamps, vehicle lights, shopfronts and signs with plain lettering, windows lit by chance (42 % of the panes), and the `e` value of the landmark models. On walls that carry an official photograph this floodlight is multiplied with the photograph. Which windows are lit and the colours of shop signs are dressing.

## Path tracer
`src/stations/stnrt` (Rust, CPU, AVX-512): visibility is rasterised, sun shadows use a tree in light direction with whole blocks of rays, indirect light is sampled at a third of the picture size along Owen-scrambled Sobol points, with more samples where the first round is noisy, then filtered and brought back along the surfaces. The picture is kept in 20 bytes per pixel and written tone mapped. Clear panes reflect with one exact ray, so they show no noise. Glass filters light once per pane; the earlier version counted panes several times, so shadows below glass are now slightly lighter.
Working fonts `data/raw/stations/fonts/stock-*` and `data/stations/glyphs.pkl` are caches and may be deleted.

## Blocked hosts
Refused by the network, not used: data.map.gov.hk, open.hkmapservice.gov.hk, geodata.gov.hk, 3d.map.gov.hk (alternative downloads of the Lands Department 3D data), opendata.mtr.com.hk (MTR station and line lists).
