# Open work: single map tiles drawn again (false houses on roads, grass roofs)

Two corrections of 28 December change 765 tiles; the other 6,000 or so stay as they are.
- 973 rows of the building table are really stretches of road or viaduct: `data/derived/bld_hide.npy` (rows), `bld_hide.parquet` (places).
- Eleven buildings get grass on the roof: `src/renderer/grassroof.json`, entered by `src/renderer/grassroof.py` (see docs/renderer.md).

The tool for everything here is `src/renderer/retile.py`. Its lists are in `src/renderer/retile/`: `groups.json` (which tiles belong together), `todo.txt` (the jobs in order), `done.txt` (finished jobs). `python3 src/renderer/retile.py state` always shows what is drawn and what is open.

## State

As of 28 December 2026, 22:34 UTC: 116 of 765 tiles drawn. `cut` = tiles with station openings; tiles of the city sheets without an opening leave no picture there.

| folder | kind | tiles | drawn | of these compared | open groups |
|---|---|---|---|---|---|
| macau | base | 6 | 6 | 6 | none |
| foshan | base | 23 | 23 | 23 | none |
| foshan | cut | 7 | 7 | 4 | none |
| dongguan | base | 5 | 5 | 5 | none |
| guangzhou | base | 14 | 0 | 0 | guangzhou_base.0, guangzhou_base.4, guangzhou_base.8, guangzhou_base.12 |
| guangzhou | cut | 14 | 0 | 0 | guangzhou_cut.0, guangzhou_cut.4, guangzhou_cut.8, guangzhou_cut.12 |
| shenzhen-xl | base | 9 | 9 | 9 | none |
| shenzhen-xl | cut | 9 | 9 | 4 | none |
| shenzhen | base | 53 | 53 | 12 | none |
| shenzhen | cut | 53 | 4 | 0 | shenzhen_cut.4 to shenzhen_cut.52 (13 groups) |
| wall_s4 | base | 105 | 0 | 0 | wall_s4_base.0 to wall_s4_base.102 (18 groups) |
| wall_s4 | cut | 51 | 0 | 0 | wall_s4_cut.0 to wall_s4_cut.48 (9 groups) |
| wall_s3 | base | 102 | 0 | 0 | wall_s3_base.0 to wall_s3_base.96 (17 groups) |
| wall_s3 | cut | 19 | 0 | 0 | wall_s3_cut.0, wall_s3_cut.6, wall_s3_cut.12, wall_s3_cut.18 |
| wall_s2 | base | 123 | 0 | 0 | wall_s2_base.0 to wall_s2_base.120 (21 groups) |
| wall_s2 | cut | 35 | 0 | 0 | wall_s2_cut.0 to wall_s2_cut.30 (6 groups) |
| wall_s5 | base | 5 | 0 | 0 | wall_s5_base.0 |
| wall_s1 | base | 30 | 0 | 0 | wall_s1_base.0 to wall_s1_base.24 (5 groups) |
| wall_far | base | 25 | 0 | 0 | wall_far_base.0 to wall_far_base.24 (5 groups) |
| overview | base | 77 | 0 | 0 | overview_base.0 to overview_base.72 (13 groups) |

Green roofs on the city sheets (Tuen Mun, Sha Tin, harbour, extension: 10 base tiles, 3 with openings) are drawn, compared and lie in `data/tmp_renderer/wetland/`, file list in `wetland/table_green_city.json`. The green roofs on the wall and the overview are part of the groups above.

Finished tiles lie in `data/tmp_renderer/newtiles/FOLDER/` until they are copied to `out/tiles/`. `newtiles/table_FOLDER.json` lists the files to take over and, per tile, the boxes in which something may change.

## What has to come along to another machine

- `data/tmp_renderer/newtiles/` without `newtiles/old/` and `data/tmp_renderer/wetland/` without `derived/` and `delivered/`. Without `newtiles/` empty `src/renderer/retile/done.txt`; then everything is drawn again.
- The usual inputs of the map renderer; `./atlas.sh inputs` builds `data/tmp_renderer/snap` from `data/derived`, `data/staging_edge`, `data/stations/mesh`, `data/models`, `data/models_map`, `data/tex`. That step already contains both corrections.
- The program is built from `src/renderer/src`; the source holds both corrections.
- `out/tiles/`, if only the changed tiles are to be replaced. Not needed for drawing.

## Commands for the rest

```
python3 configure.py && ./atlas.sh packages && ./atlas.sh build && ./atlas.sh inputs
python3 src/renderer/snapcheck.py                        # must end without a difference
python3 src/renderer/retile.py state
python3 src/renderer/retile.py run --threads 8           # all open jobs of todo.txt
python3 src/renderer/retile.py run --threads 8 --no-old  # without the few comparison drawings (`old`) that are in the list
python3 src/renderer/retile.py run --only wall_s3        # one folder; can be stopped at any time and started again
python3 src/renderer/retile.py check foshan dongguan     # needs the comparison drawings
python3 src/renderer/retile.py table foshan dongguan     # always, also without comparison
python3 src/renderer/retile.py place foshan dongguan --go
```

Comparison drawings were made for the first sheets only; there nothing changed away from the named buildings. For the other tiles the table says `"compared": false` and lists every file of the tile; the check is then old tile against new tile, with the boxes of the table. To compare a group that has no line `old GROUP` in `todo.txt`, add that line and run again. After `place` the picture blocks of the sheets are written again (docs/carto.md).

## Time and needs

Measured with 2 threads on 4 shared cores: about 12 seconds a tile, day and night together; all 765 tiles about 2.5 hours. A comparison drawing costs the same again. It scales with the threads. Memory about 2 GB with 2 threads; prepared models need up to 1.3 GB of disk in `snap/cache` (Hong Kong only) and are cleared by the tool above 3 GB. Results: about 1 MB a tile.

## To move into place at the end

On the machine where the work was done the live inputs are still without the two corrections, so that no half state is used by accident. When all tiles are in `out/tiles/`:

```
ln data/derived/bld_hide.npy data/tmp_renderer/snap/derived/bld_hide.npy
python3 src/renderer/grassroof.py data/tmp_renderer/snap/derived
mv data/tmp_renderer/atlasr_hide data/tmp_renderer/atlasr_final
python3 src/renderer/snapcheck.py
```

After `./atlas.sh build` and `./atlas.sh inputs` on another machine this is already so; nothing has to be moved there.
