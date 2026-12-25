# Stations

Dimensionally true cut-aways of metro stations, made by one generator in two forms: in-map meshes for the atlas renderer, and single station plates.

## Use
```
python3 src/stations/make.py --set hk  --stage map                            # meshes for the map, 98 Hong Kong stations
python3 src/stations/make.py --set hk  --stage json,plate --width 6000        # day plates; --stage night = same scene, own lights
python3 src/stations/make.py --only admiralty --stage layout                  # typography only, from the stored render
python3 src/stations/make.py --set osm --only gongyuanqian --stage map,json,plate
bash src/stations/stnrt/build.sh <target dir> [training scene.scn]             # path tracer, profile guided when a scene is given; its path goes into STNRT, scratch folder into STN_TMP
python3 src/stations/batch.py [--stage night] [--list]                         # unattended, resumable series of plates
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
q for plan position, zq for height. Hong Kong: 0 / 0 (elevation of every storey published, z = mPD - 1.23 m). Elsewhere: 1 / 2; platforms, underground outlines, passages and exits as mapped, storey heights by rule (first basement 7.0 m below the street, then 6.5 m per storey). A hall is drawn only where the outline is mapped as underground.

## What is measured, and what is dressing
- Published in Hong Kong: floors, room outlines, platform edges, door positions, gates, escalators, stairs, lifts, exits, shops, counters, machines.
- From type data: car count, car length and doors of the trains.
- Dressing, chosen for legibility, not surveyed: trains being present, people, columns, benches, light fittings, room contents, tunnel lining, viaduct piers, overhead-line masts, street traffic, shopfronts and projecting signs (no names), roof plant, canopies over street exits.
- Earth colours are 5 m depth steps, not geology. Upper floors are cut back in steps so that lower ones are visible.
- Plates stretch heights by the factor in `view.stretch` of the json (1 to 2.3); all printed heights are true. The map meshes are not stretched.
- Heights on plates count from the median published street-exit storey.
- Columns under road decks stand about every 26 m by rule where no pier is surveyed (q 2). Driveways, vehicles and people are dressing.
- Hong Kong West Kowloon: no indoor survey exists in the Lands Department data, so plan q 1 (14 mapped platforms, tracks to their buffer stops, passages), heights q 2 by rule, one common excavation. Printed depths of that station are therefore not surveyed values.
- Tracks run 1.62 m off the platform edge and follow the mapped alignment beyond the platforms.
- The 5 m terrain model of Hong Kong contains decks and podiums. Under elevated and at-grade stations the ground therefore comes from the published exit storeys. Which stations stand free follows from the official storey ordinals and the mapped track structure; Racecourse is set by hand.
- Buildings on plates are cut at about 60 m, those in front of the station are glass or left out over the excavation, landmark models are opened together with the ground.

## Path tracer
`src/stations/stnrt` (Rust, CPU, AVX-512): visibility is rasterised, sun shadows use a tree in light direction with whole blocks of rays, indirect light is sampled at a third of the picture size along Owen-scrambled Sobol points, with more samples where the first round is noisy, then filtered and brought back along the surfaces. The picture is kept in 20 bytes per pixel and written tone mapped. Glass filters light once per pane; the earlier version counted panes several times, so shadows below glass are now slightly lighter.
Working fonts `data/raw/stations/fonts/stock-*` and `data/stations/glyphs.pkl` are caches and may be deleted.

## Blocked hosts
Refused by the network, not used: data.map.gov.hk, open.hkmapservice.gov.hk, geodata.gov.hk, 3d.map.gov.hk (alternative downloads of the Lands Department 3D data), opendata.mtr.com.hk (MTR station and line lists).
