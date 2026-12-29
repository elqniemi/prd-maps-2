# Handover: working on the maps on another machine

**Download first.** Every stored file is deleted 7 days after its upload. The first ones go on 4 January 2027, from 12:00 UTC on. The table "What is stored" shows the packages; `fetch.sh LINKS.tsv list` shows everything that your link list holds.

This project draws maps of the Pearl River Delta (Hong Kong, Shenzhen, Guangzhou, Macau and the cities between) with every building, station cut-aways, day and night, and pictures of single places. This file says what is there, how to set it up on another machine and with which commands to make each part again. `RECONSTRUCT.md` explains the whole project and `docs/` every module. All products are for non-commercial use only, see `SOURCES.md`.

## 1. What you need

- Linux on x86-64, Ubuntu 24.04 or Debian 13. 16 GB memory is enough, 32 GB or more lets several jobs run at once. No graphics card.
- Disk: 60 GB for the project without finished PDFs, 90 GB with all map tiles in place, 200 GB with all PDFs.
- The link list `links.tsv`. Whoever has it can open every file, so do not pass it on and do not put it into git.

## 2. Start

```
git clone <the repository> prd-maps-2
bash prd-maps-2/atlas/src/handover/fetch.sh links.tsv --to /data/prd base      # packages and station plates, about 35 GB to load
cd /data/prd
./setup.sh                       # system packages, Rust, Python 3.13 in .venv, builds the three programs
. .venv/bin/activate             # again in every new shell
python3 src/handover/code.py ~/prd-maps-2        # shows programs that are newer in the repository; with --go it takes them over
./atlas.sh inputs                # prepares the inputs of the map renderer and compares them with the delivered state
./atlas.sh tile hk-harbour_base 268_182          # test: one map tile, about a minute
```

- Work in this folder, not in the clone: the programs in the clone carry neutral paths and do not run from there.
- The folder may have any name without spaces. The path is written into the scripts by `configure.py`; `fetch.sh` and `setup.sh` call it. After moving the folder run `python3 configure.py` again.
- `fetch.sh` can be stopped and started again. It checks size and SHA-256 of every file. More: `fetch.sh links.tsv tiles` (all map tiles), `tiles:guangzhou` (one group), `pdf`, `pictures`, `all`, `list`.
- `python3 configure.py verify` compares every unpacked file with the lists in the packages.
- `./setup.sh check` shows what is there and what is missing.

### Speed
- Heavy steps wait for a free place in `src/common/slot.sh`: one place for every 2 cores and 7 GB of memory. `SLOTS=6` sets another number.
- `atlas.sh` uses all cores. `THREADS=8` (map tiles, station plates) and `LT=8` (views) set another number; for the scripts called directly set them yourself. One big drawing job with all cores is faster than several small ones. The steps for names and PDFs use one core each; there several sheets at the same time help.
- The times below are for 4 shared cores. Drawing gets faster nearly in step with the number of cores (estimate, not measured on a larger machine).

## 3. What is stored

| file | content | needed for |
|---|---|---|
| `prd_atlas_assets.zip` | all data and models | everything |
| `prd_handover_1_code.zip` | programs, documents, the schematic rail map | everything |
| `prd_handover_2_tiles.zip` | map tiles that are not in the archives below | sheets, wall, overview |
| `prd_handover_3_state.zip` | prepared inputs of the renderer, final name lists, finished pictures, earlier states | sheets, wall, overview |
| `prd_handover_4_viewer.zip` | the offline viewer `out/viewer/index.html` | viewer |
| `prd_handover_5_update.zip` | what changed after the other packages were made | everything, unpacked last |
| `prd_atlas_complete.zip` | one ZIP with everything that belongs to the project, made after the last change (section 4 H); only there if the link list names it | instead of the packages 1, 4 and the plates: `fetch.sh links.tsv --to /data/prd complete` |
| `prd_station_plates_*.zip` | 330 finished station maps (PDF) | nothing, a product |
| `park_NAME_*.tar` | map tiles of one sheet or part of the wall | writing or changing this sheet |
| `*.pdf`, `*.jpg`, `*.png` | finished products | nothing, products |

Deleted on (UTC, 7 days after the upload):

| what | day |
|---|---|
| the first files of all (map tiles, finished PDFs) | from 4 January 2027, 12:00 |
| packages assets, 2 and 3 | 4 January 2027, from 21:40 |
| packages 1, 4 and 5, `prd_atlas_complete.zip`, wall, overview | 5 January 2027, at different hours |

The first column of the link list is the time of the upload; seven days later the file is gone.

Every package holds a list with the SHA-256 of its files (`MANIFEST*.tsv`). `fetch.sh` unpacks the packages in the order of the first table; a later one replaces files of an earlier one, but not files that you have changed since.

`prd_handover_5_update.zip` also brings `data/handover/old_scripts/`: the one-off scripts of the work, kept as a record. Nothing in this guide needs them.

Tile archives: `hk-harbour`, `hk-shatin`, `hk-tuenmun`, `shenzhen` and `shenzhen-xl`, `guangzhou`, `foshan`, `dongguan`, `macau` and `mac2`, `overview`; wall: `wall2`, `wall3`, `wall4`, `wall5`, `wallrest`. The extended sheet of Shenzhen needs `shenzhen` and `shenzhen-xl`. Neighbouring sheets share tiles; those lie in `prd_handover_2_tiles.zip`.

**Some tiles are stored twice, in an older and a newer version** (mostly in the wall archives, and in `macau` and `mac2`). `fetch.sh` and `park.py` follow one rule: the later time wins. The order of loading does not matter, and a tile that you have drawn yourself stays, because it is newer. If you unpack an archive by hand, use `tar --keep-newer-files -xf`.

## 4. State, and how to make each part again

**All planned products are finished and stored**: eight city sheets (128 PDFs, 64 pictures), the wall (140 PDFs), the overview (14 PDFs, 10 pictures), the metro maps (4 PDFs), 330 station plates, the views by day and by night, and the viewer. Nothing has to be run to complete the project. The sections A to G are for changes: they show how to draw each part again.

The exact state, written by those who did the work: `docs/open_renderer.md` (map tiles), `docs/open_carto.md` (sheets, wall, overview, viewer), `docs/open_views.md` (views).

Small known flaws, left as they are:

| where | what | how to change it |
|---|---|---|
| Guangzhou sheet, pier in a lake (tile 132_109) | only the sides of the pier can be seen, the deck lies under water | `docs/open_renderer.md`, height above the water around the pier in `src/renderer/decks.py` |
| `hk_tst_promenade` | the picture was made before some later rules for signs and lamps | section F, optional |
| `hk_north_point` by night | some lit windows on photographed walls have ragged edges | the glass is found from the photograph; no remedy known |
| tiles drawn again on another machine | single pixels can differ slightly from the stored ones (measured on one Shenzhen tile: less than 0.03 % of the pixels by more than 8 of 255) | nothing to do; draw all tiles of a sheet with the same program when it matters |
| buildings on the mainland | heights and outlines come from a worldwide data set, some are only estimates | better sources in `SOURCES.md`, then `docs/buildings.md` |

Order, if several parts change: tiles (A), then sheets (B), wall (C), overview (D), viewer (E). Views (F) do not depend on the others. The final archive (H) comes last.

### A. Draw map tiles again
12 to 14 seconds a tile with 2 threads for city sheets and wall, 30 seconds for the overview; 2 GB memory.
```
./atlas.sh tile hk-harbour_base 268_182                       # one tile, by day and by night
python3 src/renderer/retile.py state                          # the last round of corrections: 773 tiles, all drawn
```
The lists of that round are in `src/renderer/retile/`: `groups.json` (which tiles), `todo.txt` (jobs), `done.txt` (finished jobs). To draw a group again, take its line out of `done.txt` and call `python3 src/renderer/retile.py run --threads 16 --no-old`; then `python3 src/renderer/retile.py table NAME` writes the table for `take.py` (sections B to D). The finished tiles of the round lie in `data/tmp_renderer/newtiles/`.

### B. Write a city sheet anew
16 PDFs and 8 pictures. 15 to 35 min on one core, 3.5 GB memory, 5 to 9 GB disk for the PDFs, 1 to 3 GB for the tiles.
```
bash src/handover/fetch.sh links.tsv tiles:foshan             # its tiles, see the names in section 3
python3 src/carto/take.py foshan                              # puts the new tiles in
bash src/carto/city.sh foshan                                 # writes out/final/foshan; goes on where it was stopped
src/carto/run.sh check.py foshan                              # the last line must be: faults 0
src/carto/run.sh made.py foshan                               # no tile may be newer than the files made from it
bash src/handover/look.sh pages out/final/foshan/foshan_R_planned_day_panels.pdf 2       # all pages small; 2 = pages side by side
```
Do not place the names anew (`atlas.sh sheet`): the name lists are final.

One page only: `src/carto/run.sh sets.py foshan 1 "R 1" A1 panels` writes page A1 of the edition R by night, and `python3 src/handover/pgswap.py OLD.pdf N NEW.pdf OUT.pdf` puts it into a finished set as page N.

### C. The wall, 1:20,000
Five sections, 140 PDFs. About 3 hours on one core for all files (estimate), 2.5 GB memory; disk for the tiles of a section 3 to 4 GB, plus its PDFs. Two ways:
- Exchange names and tiles in the stored files: `docs/open_carto.md`, section "The wall: names and pictures in one step". All 140 files were last written this way. The stored files are needed (`fetch.sh links.tsv pdf`).
- Write a section new. Simpler, but slower:
```
bash src/handover/fetch.sh links.tsv tiles:wall4 tiles:wallrest      # fetch all five wall groups when in doubt
python3 src/carto/take.py section4; python3 src/carto/take.py wall_far
./atlas.sh files wall 4                                       # 14 editions, 28 PDFs, in out/final/wall
```
Check: `look.sh pages` for each file, and the joint to the neighbouring section.

### D. The overview, 1:110,000
80 min on one core, 3.5 GB memory, 5 GB disk.
```
bash src/handover/fetch.sh links.tsv tiles:overview
python3 src/carto/take.py overview; bash src/carto/overview.sh
```

### E. The viewer
Up to 7 GB memory, 40 min for each city, 40 min for all names at the end; 6 GB disk. The tiles must be in `out/tiles`.
```
bash src/carto/viewer_sheet.sh C0,C1,R0,R1                    # one city; the four numbers: src/carto/products/layers.json, "final"
src/carto/run.sh viewer/build.py tiles wall wall_far          # the wall, the overview: tiles overview
for k in "labels all" coarse thin fonts app; do src/carto/run.sh viewer/build.py $k; done
```
Check: open `out/viewer/index.html` in a browser, by day and by night, at every zoom level.

### F. A view, by day and by night
Scene 2 to 3 min; 7680 x 3840 pixels with 3 threads: day 5 to 8 min, night 20 to 26 min; 2.8 GB memory, 3 GB disk.
```
./atlas.sh view hk_north_point 2000 both                      # preview -> out/views/preview
LT=16 KEEPTILES=1 src/views/run.sh -k -w 7680 -l both -d 12 -n 24 -o $PWD/data/tmp_views/fin hk_north_point
python3 src/views/tools/place.py hk_north_point               # -> out/views/final, PNG and JPG
```
What to look for, and the building models that two views still need: `docs/open_views.md`. Skip its part "Before the first run on another machine": `setup.sh` has done all of that, and no symbolic link is needed. Other names: `ls src/views/cams`.

### G. Station plates
All 330 are final. To draw one again: `./atlas.sh station admiralty` (1 to 3 min, day and night, `out/stations`). All: `./atlas.sh stations` (6 to 8 h).

### H. The final archive
One ZIP with programs, data, models, viewer, pictures and station plates, so that everything can be made again. The large PDFs are not in it: together they are about 100 GB. They stay separate files, and sections B to D make them again. About 28 GB of files give a ZIP of 23 to 25 GB (estimate).
```
python3 src/pack/pack.py plan                                 # what goes in, what stays out and why
python3 src/pack/pack.py index data/tmp_pack/final.json
python3 src/pack/pack.py send data/tmp_pack/final.json --to folder:/data/archive      # writes /data/archive/prd-atlas.zip
python3 src/pack/pack.py verify /data/archive/prd-atlas.zip   # compares every file; the last line must say: 0 wrong
```

## 5. Storing files again (optional)
`src/handover/store.py` sends files to the private storage and fetches them. It needs the address and the key of the service in `handover.conf` or in the environment (`python3 src/handover/store.py` shows how). `collect.sh FOLDER` stores finished PDFs under their old links and frees the disk, `park.py` does the same with map tiles, `links_page.py` writes the page with all links. `worker.js` is the program of the service. Nothing in sections 2 to 4 needs this.

## 6. If something goes wrong
| what you see | what to do |
|---|---|
| a command waits without end | another heavy job holds the place: `ls data/locks/queue_12`; if no job runs, delete the files in there. `data/locks/prio` and `data/locks/first` must not exist |
| `slot.sh: stopped, job uses ... MB` | the job needs more memory than declared: set `SLOT_MEM=6000` in front of the command |
| `slot.sh: short lane limit reached` | a short job took more than 15 min: `SLOT_LIMIT=7200` in front of the command |
| `inputs` reports different files | the data and the list `src/renderer/snap_sums.txt` belong to different states: unpack the packages again in order, then `./atlas.sh inputs` |
| `fetch.sh`: no success | the link is older than 7 days, or the list is not the newest one |
