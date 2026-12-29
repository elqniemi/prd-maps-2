# Views: what is final, what is open, how to finish

State: 29 December 2026, 00:55 UTC. This file is updated after every finished view.

## Final (out/views/final, PNG and JPG, 7680 x 3840 unless noted)
| view | light |
|---|---|
| hk_peak_front (10,000 px wide), hk_west_kowloon, hk_mongkok, hk_tst_promenade, hk_kwun_tong_b, hk_tsing_ma, hk_che_kung_viaduct | day, night |
| gz_canton_tower, gz_haixinsha, sz_houhai, sz_futian_aerial, sz_luohu, mo_peninsula, mo_cotai | day, night |
| hk_braemar_wide, hk_braemar_hill, hk_braemar_hill_night, hk_causeway_bay, sz_st_regis | night |

## Open, in this order
| view | what is missing | state |
|---|---|---|
| hk_north_point | final day, night | accepted, final being traced |
| hk_sha_tin | final day, night | preview accepted, all three sheets done, scene being built |

## Optional, not an error
Finals traced before 27 December 11:04, when the rule for signs inside houses (`src/lumen/signs_inside.py`) and later the newer lamps came. They are delivered and stay valid; a new trace gives nearly the same picture with other vehicles, and in hk_mongkok_day without one sign (同一中醫診所).

| picture | traced |
|---|---|
| hk_mongkok day | 27 Dec 01:10 |
| hk_mongkok night | 27 Dec 01:51 |
| hk_tst_promenade day (quay wall repaired on 28 Dec) | 27 Dec 09:15 |
| hk_tst_promenade night | 27 Dec 09:22 |

To trace one again: `src/views/tools/scene.sh hk_mongkok 7680`, then `LT=3 KEEPTILES=1 src/views/run.sh -k -w 7680 -l day -d 12 -n 24 -o $PWD/data/tmp_views/fin hk_mongkok` (`-l night` or `-l both` for the others), then steps 5 to 7 below. First in line, if time is left: hk_mongkok day.

Not planned any more, cameras exist: hk_kwai_chung, sz_lianhuashan, sz_north_station, gz_pazhou, gz_tianhe, gz_shamian, fs_dongping, pr_shenzhong_bridge, zh_fishponds, pr_humen_bridge, sz_xiasha. They run with the same commands, but their pictures were never checked.

## Before the first run on another machine
- The project folder must be reachable as `/home/user/prd-atlas` (many scripts carry this path); a symbolic link is enough: `ln -s /where/it/is/prd-atlas /home/user/prd-atlas`.
- Python 3.11 or newer with numpy, scipy, pandas, pyarrow, shapely, rasterio, pillow, fonttools, mapbox-earcut, opencc-python-reimplemented (the last two also lie in `data/raw/lumen/py`); the Noto CJK fonts in `/usr/share/fonts/opentype/noto` (Debian/Ubuntu: `apt install fonts-noto-cjk`); Rust with cargo; bash, flock, awk.
- Renderer: `cd src/lumen/lumen && CARGO_TARGET_DIR=/home/user/prd-atlas/data/tmp_lumen/target cargo build --release` (about 2 min). Another place of the program: `export LUMEN=/path/to/lumen`.
- Inputs: `data/derived/**` (with `views_models/` and `index_views.json`), `data/models/**`, `data/tex/**`, `src/views/cams/*.json`, `src/views/default.json`, `src/views/skies/`. Nothing from `data/tmp_views` is needed; it holds scenes and tiles that can be made again.
- `src/common/slot.sh` lets two heavy jobs run at a time and stops a job that uses more than 1.3 times SLOT_MEM. Without it: `INSLOT=1` in front of `run.sh`. If `data/locks/prio` exists, delete it.
- `LT` is the number of threads. On this machine (4 cores) finals ran with 3. All steps up to the trace use one thread.

## One view from the camera to the JPG
All commands from `/home/user/prd-atlas`. NAME is the name of the view.

1. Building models (only hk_north_point and hk_sha_tin; all seven sheets are done, this is only for a new start; needs the network, hosts as in docs/landmarks_hk.md):
   `python3 src/views/view_tiles.py hk_north_point 11-SE-2C` and the same with `11-SE-7B`, `11-SE-7A`, `11-SE-7D`;
   `python3 src/views/view_tiles.py hk_sha_tin 7-SE-6D`, then `7-SE-6C`, `7-SE-11A`.
   2.7 GB memory, up to 350 MB of downloads per sheet (deleted afterwards), 10 to 20 min. Stops when less than 6 GB are free. The last line must begin with `VIEWTILE`. Afterwards `python3 src/views/tools/tiledup.py NAME -w` takes out the footprints that lie inside the models. A sheet that cannot be loaded may be left out: take it out of `viewtiles` in the camera file; its houses are then drawn from the footprints.
2. Preview, 5 to 8 min: `LT=3 src/views/run.sh -k -r -w 2000 -l both -d 8 -n 16 NAME` -> `out/views/preview/`.
3. Scene for the final and the checks of signs and boards: `src/views/tools/scene.sh NAME 7680`. 2.8 GB memory, 1.5 to 3 min, 0.25 to 0.8 GB on disk. It lists signs without a wall, boards without a hold, and all names that can be seen with their source.
4. Final: `LT=3 KEEPTILES=1 src/views/run.sh -k -w 7680 -l both -d 12 -n 24 -o $PWD/data/tmp_views/fin NAME`.
   One part first, at the scale of the final (its tiles are used by the final): `src/views/tools/crop.sh NAME 7680 day 12 EXPOSURE x,y,w,h` (exposure from the preview's log). What stands in a pixel: `python3 src/views/tools/whatis.py NAME 7680 x,y`.
   2.8 GB memory, 2.9 GB on disk for scene and tiles. With 3 threads: day 5 to 8 min, night 20 to 26 min. It can be stopped and started again; finished tiles are kept.
5. Look at it at 100 %: `python3 src/views/tools/strips.py data/tmp_views/fin/NAME_day.png 700 1200`, then 1200 1700 and so on down to 3840; the same for the night. The strips stand in `data/tmp_views/check/strips.png`.
6. In place with JPG and md5: `python3 src/views/tools/place.py NAME`.
7. Contact sheet: `python3 src/views/sheet.py OUT.jpg 3 1200 out/views/final/*_day.png` (columns, width of one picture). Then delete `data/tmp_views/NAME_7680*`.
8. The renderer keeps the skies it has computed in `/tmp/lumen_*.bin` (about 3 GB after ten views). Delete the old ones after every view: `find /tmp -maxdepth 1 -name 'lumen_*.bin' -mmin +60 -delete`. They are made again when needed.

Samples: 12 looks per pixel by day, 24 at night, at least 12 at edges and thin parts (`--extra 8`). The renderer stops earlier where the noise is low, so the real mean is about 5 to 10. Exposure is found by the renderer for each picture and printed in `data/tmp_views/NAME_7680.log` (line `exposure`); a camera key `ev_night` shifts it. The other settings stand in the camera file and in `src/views/mood.py`; they are explained in docs/views.md.

### Shore band of hk_tst_promenade (day): done on 28 December
How it was made, if it is ever needed again: scene as above; `src/views/tools/shore.py hk_tst_promenade 7680 day 12 - 1400,1985,6400,2040` through slot.sh (new pixels, `_p.png`); the same command with `MASK=1` in front (mask of the wall); `python3 src/views/tools/wall_only.py hk_tst_promenade day 5815 5873` (only the wall is taken over, `_w.png`), then rename and write the JPG. By night the gap cannot be seen, the night picture is unchanged.

### A repair after the trace
Build the scene again (`src/lumen/build_scene.py` into a new folder, then swap it, so that the tiles stay) and trace only the tiles around the repair: `src/views/tools/retrace.sh NAME 7680 night 24 EXPOSURE "3_11,3_12"`. `src/views/tools/at_pixel.py NAME_7680 x,y` tells what stands in a pixel.

## What to look for at 100 %
- Signs and names: only real ones, on the right house, not cut by the edge, not hanging in the air. Take one out with `nosign` in the camera file.
- Lamps, screens and light fronts without a source go; tower crowns without a source are white.
- Surfaces that cut each other (dark jagged patches), roofs that glow, bright spots without a lamp.
- Vehicles on roads and on the right side of the road (left in Hong Kong and Macau, right on the mainland), hulls in the water, people on pavements and paths.
- The horizon: no steps, no bright seams between hills and sky.

Per view
- hk_north_point: the new models stand flush with the neighbouring sheets; no double walls; vehicles and lane lines on the deck of the Island Eastern Corridor; water and sky as dark as in the Peak night picture.
- hk_sha_tin: the same, and the trains on the East Rail and Tuen Ma lines at the places in `train_at`.
