# views – perspective pictures of the neighbourhoods

29 cameras, day and night (about 20:30), real-city mode: no network lines, railways above ground as built objects. Path tracer: `src/lumen` (docs/lumen.md).

## Files
| file | content |
|---|---|
| `src/views/cams/<name>.json` | one camera per file |
| `src/views/default.json` | values for every camera |
| `src/views/frame.py` | fast composition check: z-buffer picture with plain shading and a test of the camera position. `frame.py [name…] [--w 1000] [--out dir]` |
| `src/views/rail_mesh.py` | railways above ground for lumen scenes, called by `src/lumen/build_scene.py` |
| `src/views/run.sh` | builds the scene, renders and resolves; can be interrupted and continued |
| `src/views/sheet.py` | contact sheets for review |

`run.sh [-w px] [-l day|night|both] [-d spp_day] [-n spp_night] [-o dir] [-k] [-r] name…` Scenes and tiles are in `data/tmp_views` and are deleted after each view (about 0.5 GB each).

## Camera keys
lon, lat; `h` metres above ground or `z` metres above sea level; `look` [lon, lat, z above sea level]; `hfov` horizontal angle in degrees; `aspect`; `level` 1 = horizontal lens axis
(vertical edges stay vertical), `cy` = height of the horizon in the picture (0 top, 1 bottom); `range` m; `sun` [azimuth, altitude]; `wet` 0…1 wet streets; `hide` [[lon, lat, radius]…].
The other keys (near, signs, ground, terrain, trees, boats_at) are described in docs/lumen.md.

## Test of the camera position
Against buildings (distance to the outline and roof height), terrain (dem_30, dem_hk5), tree height (canopy_4) and the distance to the nearest visible surface. "free" = at least 6 m from every
building or above its roof, 1.6 m above the ground and 2 m above the trees. Aerial views are positions in free air; street views are at the height of the upper deck of a bus.

## Railway in the scenes
Position, level, structure and strip width come from `rail_phys.npy`, platforms from `rail.json`; only tracks in operation. By rule (q 2), with the same figures as the map renderer
(`src/renderer/src/dress.rs`): girder 1.9 m, parapet 1 m, piers 2.2 m every 32 m, masts 7 m every 50 m, car sizes and train lengths per line, trains at a plain spacing and with a plain livery
in the line colour (no logos, no real livery). Hong Kong tram: rails flush with the road. Inside long-span bridges and inside official city tiles with `rail_viaduct` the girder is left out.
Cuttings: the terrain grid is not cut, the track is lifted to the ground there.
