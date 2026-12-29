# Maps and viewer: state, and how to make them again

State 29 December, 03:35 UTC. Nothing is open: every map PDF, every picture of 8000 px and the viewer are final. The rest of this page says how each product is made again after a change. Commands run from the project folder. `docs/carto.md` explains the tools; the scripts named here print their usage without arguments (`overview.sh help`).

The last round put corrected second names (`src/carto/names.json`, `clean.py`) and exchanged tiles (road pieces drawn as houses, green roofs) into every product. The name lists in `data/tmp_carto/sheets/NAME` are final. Do not place them anew.

## State

| Product | Files | State |
|---|---|---|
| Macau | 16 PDF, 8 pictures | final |
| Tuen Mun | 16 PDF, 8 pictures | final |
| Sha Tin | 16 PDF, 8 pictures | final |
| Foshan | 16 PDF, 8 pictures | final |
| Dongguan | 16 PDF, 8 pictures | final |
| Extension (`shenzhen-xl`) | 16 PDF, 8 pictures | final |
| Guangzhou | 16 PDF, 8 pictures | final |
| Harbour (`hk-harbour`) | 16 PDF, 8 pictures | final |
| Wall | 140 PDF, 8 pictures | final; the pictures are from before the last round, its changes are too small to be seen in them |
| Overview | 14 PDF, 10 pictures | final |
| Viewer | | final: all city sheets, the wall and the overview, names of today on all levels |

## A city sheet, new

1. The tiles of the sheet must be in `out/tiles/city` (parked archives `park_NAME_*.tar`). Columns and rows: `src/carto/products/layers.json`, "final".
2. `python3 src/carto/take.py NAME` puts the new tiles in. For green roofs: `python3 src/carto/take.py roof TILES`, harbour `275_178,276_178,276_179,265_181,265_189`; extension `241_168,245_159`, Tuen Mun `238_176,241_168` and Sha Tin `265_172,265_173` are done.
3. `bash src/carto/city.sh NAME` writes 16 PDFs and 8 pictures to `out/final/NAME`. 3.5 GB memory; 15 min (Foshan, Dongguan, Tuen Mun, Sha Tin) to 35 min (extension, Guangzhou, harbour) on one core. It goes on where it was stopped.
4. `bash src/carto/viewer_sheet.sh C0,C1,R0,R1` brings the sheet into the viewer.

## The wall: names and pictures in one step

Done for all 140 files. This is the way for a later change of names or tiles: one section after the other, about 40 minutes and 2.5 GB memory each, 2 to 3 GB of disk for the blocks of a section. The blocks are working files; `data/tmp_carto/joint` is empty between runs and is made again by step 2. What must be kept for it: `data/tmp_carto/sheets/wall` (names of today), `data/tmp_carto/oldlists` (names the stored files were made with), `data/tmp_carto/need` and the tables beside the new tiles.

`oldlists/wall.now.jsonl` is the list all 140 stored files were made with. After a change of names it must still hold that older list; when the new files are written, copy `sheets/wall/labels.jsonl` over it.

1. Old tiles of the section: `python3 src/carto/need.py` writes `data/tmp_carto/need/wall.json`, the tiles that must be in `out/tiles/wall` and `out/tiles/wall_far`: of the changed tiles every file, of the night neighbours `basen_C_R.jpg` and the pictures in `net_night` and `net_day` (the light of the ribbons reaches into the next tile). Do not run `take.py` for the wall before its files are swapped: the old tiles are needed for the comparison.
2. `bash src/carto/joint.sh blocks SECTION 0` (day) and `… 1` (night); with `ABC` or `DEFG` at the end only the blocks of the first or the second file.
3. For every stored file: `bash src/carto/joint.sh file STORED.pdf OUT.pdf`. Before step 2, `python3 src/carto/madecmp.py SECTION` must end with "absent 0" and "differ 0": the old tiles are complete and are those the stored files were drawn from. "FILE" means written, "NO CHANGE" means the stored file is right as it is, "STOP" means that the stored file did not match; then nothing is written and the line above says on which page. A night block that is not found byte for byte is found by its look (rule at the top of `repic.py`); the line "found by its look" gives the largest difference.
4. `bash src/carto/joint.sh drop SECTION 0` and `… 1`.

With all tiles of a section at hand the panels can also be drawn new: `python3 src/carto/take.py wall_sN`, `python3 src/carto/take.py wall_far`, then `bash src/carto/wall.sh SECTION set MODE NIGHT PLANNED`.

## Overview

All tiles of `park_overview_*.tar` in `out/tiles/overview`, then `python3 src/carto/take.py overview` and `bash src/carto/overview.sh`. 3.5 GB memory, 80 min.

## Viewer

1. Wall: `python3 src/carto/overlay.py data/tmp_carto/joint/overlayV wall_s1 wall_s2 wall_s3 wall_s4 wall_s5 wall_far`, then `CARTO_LAYERS=data/tmp_carto/joint/overlayV/layers.json src/carto/run.sh viewer/build.py tiles wall wall_far` (full path for the file). It uses the new tiles while the old ones are still in place. Overview, after `take.py overview`: `src/carto/run.sh viewer/build.py tiles overview`.
2. Then, in this order: `src/carto/run.sh viewer/build.py coarse`, `labels all`, `thin`, `stations`, `fonts`, `app`. Up to 7 GB memory, 40 minutes. A call that was stopped goes on where it was.
3. Placed names are kept in `data/tmp_carto/viewer/blocks` and are used again unless a height map (`_z.png` in `out/tiles`) is newer than the block. `setup.sh` marks them as new once after unpacking (by hand: `find data/tmp_carto/viewer/blocks -name '*.jsonl' -exec touch {} +`); otherwise all names are placed again, and that needs the height maps of every sheet.

## Working files

`data/tmp_carto` holds, and the tools need: `sheets` (name lists), `oldlists`, `need`, `made` (what each file was made from), `viewer` (placed names, record of the pictures), `py` and `lib` (drawing library, `setup.sh` makes them again). `nb`, `graded`, `joint`, `oldtiles` and `small` appear during work and may be deleted at any time between runs.

## Checks

- `src/carto/run.sh check.py NAME`: names twice, contrast, overlaps; the last line must be `faults 0`.
- `src/carto/run.sh made.py NAME`: no tile newer than the files made from it.
- `src/carto/run.sh rename.py NAME`: must print `labels changed 0`.
- Look at one page by day and one by night of each sheet, and at the viewer in a browser (`out/viewer/index.html`).
