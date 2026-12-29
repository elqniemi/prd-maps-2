# Maps and viewer: what is open

State 28 December, 23:12 UTC. Commands run from the project folder. `docs/carto.md` explains the tools; the scripts named here print their usage without arguments (`overview.sh help`).

## Why files are written once more

1. Corrected second names (`src/carto/names.json`, `clean.py`). The name lists in `data/tmp_carto/sheets/NAME` are final for every sheet. Do not place them anew.
2. Pictures of about 110 city tiles, 350 wall tiles, 25 tiles of the outer wall and 72 of the overview change: pieces of road are no longer drawn as houses (`data/derived/bld_hide.npy`), and some roofs are green. The renderer puts the new tiles into `data/tmp_renderer/newtiles`, with a table for each sheet.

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
| Wall | 140 PDF | being written: section 4, then 3, 2, 5, 1; its 8000 px pictures stay as they are |
| Overview | 14 PDF, 10 pictures | open, needs its stored tiles (`park_overview_*.tar`) and the new ones |
| Viewer | | all city sheets in it with their new tiles; the wall is running (29 December 01:00); then the overview and the closing steps |

The files that are not final are complete and usable. They only show the older names and the road pieces.

## A city sheet, new

1. The tiles of the sheet must be in `out/tiles/city` (parked archives `park_NAME_*.tar`). Columns and rows: `src/carto/products/layers.json`, "final".
2. `python3 src/carto/take.py NAME` puts the new tiles in. For green roofs: `python3 src/carto/take.py roof TILES`, harbour `275_178,276_178,276_179,265_181,265_189`; extension `241_168,245_159`, Tuen Mun `238_176,241_168` and Sha Tin `265_172,265_173` are done.
3. `bash src/carto/city.sh NAME` writes 16 PDFs and 8 pictures to `out/final/NAME`. 3.5 GB memory; 15 min (Foshan, Dongguan, Tuen Mun, Sha Tin) to 35 min (extension, Guangzhou, harbour) on one core. It goes on where it was stopped.
4. `bash src/carto/viewer_sheet.sh C0,C1,R0,R1` brings the sheet into the viewer.

## The wall: names and pictures in one step

One section after the other, in the order 4, 3, 2, 5, 1. Three hours for all 140 files on one core (estimate), 2.5 GB memory, about 2 GB of disk for the blocks of a section.

1. Old tiles of the section: `python3 src/carto/need.py` writes `data/tmp_carto/need/wall.json`, the tiles that must be in `out/tiles/wall` and `out/tiles/wall_far`: of the changed tiles every file, of the night neighbours `basen_C_R.jpg` and the pictures in `net_night` and `net_day` (the light of the ribbons reaches into the next tile). Do not run `take.py` for the wall before its files are swapped: the old tiles are needed for the comparison.
2. `bash src/carto/joint.sh blocks SECTION 0` (day) and `… 1` (night); with `ABC` or `DEFG` at the end only the blocks of the first or the second file.
3. For every stored file: `bash src/carto/joint.sh file STORED.pdf OUT.pdf`. Before step 2, `python3 src/carto/madecmp.py SECTION` must end with "absent 0" and "differ 0": the old tiles are complete and are those the stored files were drawn from. "FILE" means written, "NO CHANGE" means the stored file is right as it is, "STOP" means that the stored file did not match exactly; then nothing is written.
4. `bash src/carto/joint.sh drop SECTION 0` and `… 1`.

With all tiles of a section at hand the panels can also be drawn new: `python3 src/carto/take.py wall_sN`, `python3 src/carto/take.py wall_far`, then `bash src/carto/wall.sh SECTION set MODE NIGHT PLANNED`.

## Overview

All tiles of `park_overview_*.tar` in `out/tiles/overview`, then `python3 src/carto/take.py overview` and `bash src/carto/overview.sh`. 3.5 GB memory, 80 min.

## Viewer, at the end

1. Wall: `python3 src/carto/overlay.py data/tmp_carto/joint/overlayV wall_s1 wall_s2 wall_s3 wall_s4 wall_s5 wall_far`, then `CARTO_LAYERS=data/tmp_carto/joint/overlayV/layers.json src/carto/run.sh viewer/build.py tiles wall wall_far` (full path for the file). It uses the new tiles while the old ones are still in place. Overview, after `take.py overview`: `src/carto/run.sh viewer/build.py tiles overview`.
2. The names have changed on all levels, so all label levels are written again: `src/carto/run.sh viewer/build.py labels all`, then `coarse`, `thin`, `fonts`, `app` in this order. Up to 7 GB memory, about 40 min.

## Checks

- `src/carto/run.sh check.py NAME`: names twice, contrast, overlaps; the last line must be `faults 0`.
- `src/carto/run.sh made.py NAME`: no tile newer than the files made from it.
- `src/carto/run.sh rename.py NAME`: must print `labels changed 0`.
- Look at one page by day and one by night of each sheet, and at the viewer in a browser (`out/viewer/index.html`).
