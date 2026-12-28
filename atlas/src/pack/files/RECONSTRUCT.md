# Reconstruction

This archive holds code, documents, raw and processed data, 3D models, station meshes, the viewer, all finished pictures and the station maps. You can start at any stage: the processed data are included, so drawing a map does not need section 5.

**The large PDFs are not in the archive.** The sheets, the wall and the overview as PDF take about 100 GB together, more than one file of the storage may hold. They are separate downloads: `out/final/downloads.html` has a link for each of them, and the link list `links.tsv` for `fetch.sh` also has size and SHA-256. The files are deleted 7 days after their upload. All of them can be made again from this archive, with the commands in section 4. The PDFs of the station maps and of the schematic rail map are included.

To finish work that is still open, start with `HANDOVER.md`.

**Licences: non-commercial use only.** The building data outside Hong Kong (GlobalBuildingAtlas) are under CC BY-NC 4.0, and so every product that shows them is bound to it. All sources, licences and credit lines: `SOURCES.md`.

## 1. System
Used: Ubuntu 24.04, x86-64, 4 cores, 16 GB memory, no graphics card.
```
apt-get install build-essential curl python3 python3-pip python3-venv osmium-tool poppler-utils fonts-noto-cjk fonts-noto-cjk-extra fonts-wqy-zenhei fonts-dejavu-core
```
- Rust 1.100.1 (rustup), Python 3.13.18, gcc 13.3.0, osmium-tool 1.16.0. Rust packages: exact versions in the three `Cargo.lock` files, fetched from crates.io.
- Only for the schematic metro map: Node 22.24.0, playwright 1.63.0 with Chromium, and the fonts of `metro-map/v2/src/fonts` installed.
- Several scripts call `apt-get download` or fetch packages, so the first set-up needs a network connection.

## 2. Set-up
Unpack into a folder without spaces in its path, then
```
python3 configure.py verify     # optional: compares all files with MANIFEST.tsv
python3 configure.py            # writes the folder path into the scripts, once, and again after moving the folder (setup.sh does it too)
./setup.sh                      # system packages, Rust, Python in .venv, drawing library, the three programs; it can be run again
. .venv/bin/activate            # in every new shell
```
The folder path is the only setting. In the archive it stands as `/PRDROOT`. By hand instead of `setup.sh`: `./atlas.sh packages` and `./atlas.sh build`.

## 3. Folders
| folder | content |
|---|---|
| `src` | programs, one folder per module; `docs/<module>.md` explains each |
| `data/raw` | downloads; `data/raw/hktwin/packs` = files taken from another project (docs/hktwin.md) |
| `data/derived`, `data/staging_edge` | processed layers; the second one reaches over two page corners and is used where it exists |
| `data/models`, `data/stations` | landmark models and city tiles; station data and meshes |
| `data/work` | inputs made once, for which there is no script |
| `data/tex`, `data/models_map` | light wall of the M+ tower; the versions of three models that the maps show |
| `data/derived/views_models` | building models that only the views use |
| `out/final`, `out/stations`, `out/views/final`, `out/deliver` | finished products |
| `out/viewer` | the offline viewer, open `index.html` in a browser |
| `metro-map` | the schematic rail map, versions 1 and 2, on its own (`metro-map/v2/src/README.md`) |
| `data/tmp_carto/sheets` | the final name lists of all sheets; `./atlas.sh files` uses them, `./atlas.sh sheet` replaces them |
| other `data/tmp_*`, `out/tiles` | work folders, nearly empty at first |

## 4. Drawing
Times on 4 cores. Every step can be stopped and started again. `src/common/slot.sh` lets heavy steps wait for each other and for free memory (3 GB).

| step | command | time | disk |
|---|---|---|---|
| programs | `./atlas.sh build` | 5-15 min | 1 GB |
| freeze the inputs (lamps, signs and pier decks are packed ready) and check them | `SNAP_LINK=1 ./atlas.sh inputs` (without `SNAP_LINK=1`: copies) | under 1 min | 0.3 GB (copies 6 GB) |
| single map tile | `./atlas.sh tile hk-harbour_base 268_182` | 1 min | small |
| tiles of a city sheet | `./atlas.sh tiles hk-harbour` | 25-75 min | 9 GB prepared inputs, 0.3-1.5 GB tiles |
| tiles of the overview | `./atlas.sh tiles overview` | 1.5 h | 1 GB |
| pictures and PDFs with the names as they are | `./atlas.sh files hk-harbour` | 15-35 min | 5-9 GB |
| place the names anew, then pictures and PDFs | `./atlas.sh sheet hk-harbour` | 1-2 h | 5-9 GB |
| a section of the wall: tiles, then PDFs (needs the wall's name list) | `./atlas.sh tiles wall 4`, `./atlas.sh files wall 4` | several hours | 3-4 GB tiles, more for the PDFs |
| one station plate, day and night | `./atlas.sh station admiralty` | 1-3 min | small |
| all station plates | `./atlas.sh stations` | 6-8 h | 1.5 GB |
| one view | `./atlas.sh view hk_mongkok 1000 both` | 5-15 min, most of it for the scene; 7680 px: 1 h and more | 0.5 GB |
| schematic map | `./atlas.sh metro` | 6-10 min | 0.3 GB |

Sheets: `hk-harbour shenzhen shenzhen-xl guangzhou macau foshan dongguan hk-shatin hk-tuenmun overview`; `shenzhen-xl` is the delivered sheet of Shenzhen, `shenzhen` its first, smaller version. The wall map is drawn in five sections (docs/renderer.md, Wall in sections). Tile numbers: `src/carto/products/tiles.json`. Editions (L, R, R0, RX) are explained in `docs/carto.md`.

The finished sheets were drawn over three days while the data were still being corrected, so new tiles can differ slightly from the finished pictures where a layer was changed later.

After a change of the data run `SNAP_LINK=1 ./atlas.sh inputs new` before new tiles. It prepares lamps, signs and pier decks again; some lamps then stand in other places than in the delivered maps.

Rail heights were corrected twice while the sheets were being drawn. `data/derived` holds the final state of 27 December 2026, 02:51 UTC.

- Railways at grade outside Hong Kong follow the repaired ground, at most 2.3 m in the drawn level. The overview and the sheets of Hong Kong harbour, Guangzhou, Macau and the first Shenzhen sheet were drawn before; by calculation the difference stays under half a pixel on the overview and touches no tile of a city sheet. All points with old and new height: `data/raw/rail/reground_main_points.tsv`.
- The order of levels at Gongyuanqian, Cultural Park, Caihong Bridge and Jiahewanggang follows the mapped platforms. The Guangzhou sheet and the wall map use the new heights. The overview was drawn before, its lines are off by about one pixel there. No other sheet shows these places. All points: `data/raw/rail/levelfix_points.tsv`.

The sky colours in `src/views/skies`, the light fronts in `src/views/front_table.py` and `src/lumen/fronts.json`, the brightness curve in `src/lumen/lumen/src/post.rs` and the cameras `sz_st_regis`, `hk_braemar_hill`, `hk_braemar_hill_night` and `hk_braemar_wide` were set after the owner's own photographs; the photographs are not included.

## 5. Remaking the data
Only needed after a change of the sources. Allow about one day, 16 GB memory and 40 GB disk. The order matters: later layers read earlier ones. The commands stand in the documents; run each through `src/common/slot.sh`.

| order | layer | commands |
|---|---|---|
| 1 | terrain, land cover, colour | `docs/terrain.md`, section Rebuild (`src/terrain/s1_...` to `s11...`) |
| 2 | buildings | `docs/buildings.md`: `fetch.py`, `prep.py`, `hk.py`, `join.py`, `model.py`, `build.py`; then `edge.py` |
| 3 | rail network | `./atlas.sh data rail` |
| 4 | roads, areas, points, ports | `./atlas.sh data ground`, then `harbours.py`, `portboxes.py`, `ports.py write` (docs/ground.md); `pond_tiles.py` lists the map tiles with changed ponds |
| 5 | landmark models | `docs/landmarks_hk.md`, `docs/landmarks_gz.md`, `docs/landmarks_sz.md` |
| 6 | station meshes | `python3 src/stations/make.py --set hk --stage map`, the same with `--set osm` and `--set rule` |
| 7 | light | `src/lumen/night30.py`, `region30.py`, `lights.py`, `signs.py`, `sign_walls.py`, `beacon_tops.py`, `dark.py`, `seamarks.py` (docs/lumen.md) |
| 8 | names | `src/carto/gather.py`, `islands.py` (docs/carto.md) |

Some layers were corrected step by step on 26 December 2026 (terrain repairs, building heights in Macau, rail heights after them). The documents list these steps; a new build that follows the order above contains the same rules but will not be the same byte for byte. To get exactly the published state, use the included `data/derived`. After a new build of the rail network, run `src/rail/levelfix.py` once (docs/rail.md, Limits); it sets the order of levels at four interchanges and is not part of the build.

### Files not included
| file | how to get it | needed |
|---|---|---|
| `data/raw/ov_building.parquet` (Overture buildings, release 2026-12-16.0) | `python3 src/buildings/fetch_main.py`. Overture removes old releases after some time; set a newer one in `src/buildings/fetch.py` then, the result will differ | only for `prep.py`, `s4_buildings.py` and new Guangzhou landmarks; its result `data/raw/buildings/blk` is included, so a rebuild starts at `join.py` |
| `data/raw/buildings/gba.parquet` | `python3 src/buildings/fetch.py gba` | as above |
| terrain work rasters (`chm30`, `bias30`, `cop30`, `vol30`, `near30`, `osm_river_depth`, `s2_balance`, 40 m satellite mosaics, `hk5_twin.tif` ...) | the scripts named in `docs/terrain.md`, section Deleted raw and intermediate files | only for a new terrain build |
| Hong Kong facade photographs and tile archives | `src/landmarks_hk/tilefetch.py`, `photofetch.py` (8 GB) | only for new city tiles; the finished ones are in `data/models` |
| `data/raw/landmarks_hk/lsd3d/index_ind.geojson`, `index_nt.geojson` | included, but without the access key in the links: load both index files of the 3D Visualisation Map again from portal.csdi.gov.hk | only for new downloads |
| inputs of the edge strips (`bld_w`, `bld_s`, `riv`, `bridge`, `lc`) | `python3 src/terrain/edge_inputs.py WORKDIR` | only for `s11_edge.py` |

## 6. The archive
One ZIP file in ZIP64 format (any unpacker that knows ZIP64: `unzip` 6, 7-Zip, Windows Explorer, macOS Finder or `ditto -xk`). `MANIFEST.tsv` holds SHA-256, size and time of every file. `src/pack/pack.py` made it (`src/pack/rules.py`: what goes in and why); it needs a private settings file that is not included, so it is here for reference.
