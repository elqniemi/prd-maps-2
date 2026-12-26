# views – perspective pictures of the neighbourhoods

30 cameras, day and night (about 20:30), real-city mode: no network lines, railways above ground as built objects. Path tracer: `src/lumen` (docs/lumen.md).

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
| `src/views/sheet.py` | contact sheets for review |

`run.sh [-w px] [-l day|night|both] [-d spp_day] [-n spp_night] [-o dir] [-k] [-r] name…` Scenes and tiles are in `data/tmp_views` and are deleted after each view (about 0.5 GB each).

## Camera keys
lon, lat; `h` metres above ground or `z` metres above sea level; `look` [lon, lat, z above sea level]; `hfov` horizontal angle in degrees; `aspect`; `level` 1 = horizontal lens axis
(vertical edges stay vertical), `cy` = height of the horizon in the picture (0 top, 1 bottom); `range` m; `sun` [azimuth, altitude]; `wet` 0…1 wet streets; `hide` [[lon, lat, radius]…].
Railway: `rail_detail` m, `train_gap` factor for the spacing, `train_at` [[lon, lat]…] = a train stands at this point. `led_lamps` m: lamps nearer than this are warm white LED instead of sodium.
Sky and haze: `vis_day` m (haze coefficient = 3 / vis_day; default 120000 here, 62000 in the renderer), `clouds`, `clouds_night`, `dusk` 0…1 (0 full night, 1 blue hour), `body` colour of the water. The builder does not pass the first four on, run.sh writes them into scene.json; before 26 December 05:00 `vis_day` had no effect.
`carsfrom` m: no road vehicles nearer than this.
Land use: `fields` radius m, `fields_az` row direction, `bamboo` [[lon, lat]…]. `crop_day`, `crop_night` [top, bottom]: shares of the picture height that run.sh cuts off after rendering (Tsim Sha Tsui: less water by day, all of it by night for the reflections). `extras`: list of {type: railing (line, z, in) | junk (at) | cship (at, size) | led (line, z [low, high], out, cell, e)}.
The other keys (near, signs, ground, terrain, trees, boats_at) are described in docs/lumen.md.

Night: `wind_night` (waves at night, else `wind`), `ev_night` (factor on the automatic exposure), `glow` (light scattered over the city, 1 = normal). `peoplefrom` (no person nearer than this, 12 m).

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
railing. The large screen in `hk_causeway_bay` hangs where the official 3D model has the housing of the real screen (about 73 x 14 m); its picture is invented and abstract. Night emission of the landmark models: q 2 (extent and level assumed).

- Tsing Ma Bridge: tower legs, cross beams and tower heads have one plain light grey concrete instead of the official photograph (teal on almost half of the west tower); see `src/landmarks_hk/tsing_ma_clean.py`. The night light of cable bridges is described in `docs/lumen.md`.
- Pictures over 1000 px use one slot per view for scene, day and night.

## Status
Set (26 December): hk_peak_front (main Peak picture), hk_peak, hk_tst_promenade, hk_west_kowloon, hk_north_point, hk_sha_tin, hk_che_kung_viaduct, hk_kwai_chung, hk_tsing_ma, hk_causeway_bay, sz_lianhuashan, sz_futian_aerial, sz_luohu, sz_north_station, gz_canton_tower, gz_haixinsha, gz_pazhou, gz_tianhe, gz_shamian, mo_peninsula, mo_cotai, fs_dongping.
To be decided on the next preview: hk_kwun_tong, sz_houhai, pr_shenzhong_bridge, zh_fishponds, pr_humen_bridge, sz_xiasha; hk_mongkok only if it becomes clearly better. Dropped: `cams/dropped/` (sz_qianhai, jm_kaiping, fs_zumiao: temple hemmed in by plain buildings, replaced by fs_dongping).
Finals (7680 px, Peak 10000 px) follow after a test round with the new sky.

## Known limits
Street level shows every simplification; therefore only Mong Kok and Causeway Bay are street views. Bare lots stay bare where no buildings are mapped (Qianhai, West Kowloon east of M+).
Under the Sai Van, Tsing Ma and Kap Shui Mun bridges the railway tracks were up to 20 m below the deck before the last rail run; no close views there.
