# Single map tiles drawn again (false houses on roads, grass roofs)

Nothing is open any more. Two corrections of 28 December changed about 770 tiles; the others stayed as they were. All of them are drawn (29 December, 01:54 UTC) and written into the sheets by the carto module (wall 02:14, overview 02:53 UTC). The live inputs and the program hold both corrections since 02:55 UTC. This page keeps the lists and commands, in case a tile is needed again.
- 973 rows of the building table are really stretches of road or viaduct: `data/derived/bld_hide.npy` (rows), `bld_hide.parquet` (places).
- Eleven buildings get grass on the roof: `src/renderer/grassroof.json`, entered by `src/renderer/grassroof.py` (see docs/renderer.md).

The tool for everything here is `src/renderer/retile.py`. Its lists are in `src/renderer/retile/`: `groups.json` (which tiles belong together), `todo.txt` (the jobs in order), `done.txt` (finished jobs). `python3 src/renderer/retile.py state` always shows what is drawn and what is open.

## State

As of 29 December 2026, 01:55 UTC: 773 of 773 tiles drawn. `cut` = tiles with station openings; tiles of the city sheets without an opening leave no picture there.

| folder | kind | tiles | drawn | of these compared | open groups |
|---|---|---|---|---|---|
| macau | base | 6 | 6 | 6 | none |
| foshan | base | 23 | 23 | 23 | none |
| foshan | cut | 7 | 7 | 4 | none |
| dongguan | base | 5 | 5 | 5 | none |
| guangzhou | base | 17 | 17 | 0 | none |
| guangzhou | cut | 17 | 17 | 0 | none |
| shenzhen-xl | base | 9 | 9 | 9 | none |
| shenzhen-xl | cut | 9 | 9 | 4 | none |
| shenzhen | base | 53 | 53 | 12 | none |
| shenzhen | cut | 53 | 53 | 0 | none |
| wall_s4 | base | 105 | 105 | 0 | none |
| wall_s4 | cut | 51 | 51 | 0 | none |
| wall_s3 | base | 103 | 103 | 6 | none |
| wall_s3 | cut | 20 | 20 | 0 | none |
| wall_s2 | base | 123 | 123 | 0 | none |
| wall_s2 | cut | 35 | 35 | 0 | none |
| wall_s5 | base | 5 | 5 | 0 | none |
| wall_s1 | base | 30 | 30 | 0 | none |
| wall_far | base | 25 | 25 | 0 | none |
| overview | base | 77 | 77 | 0 | none |

Green roofs on the city sheets (Tuen Mun, Sha Tin, harbour, extension: 10 base tiles, 3 with openings) are drawn, compared and lie in `data/tmp_renderer/wetland/`, file list in `wetland/table_green_city.json`. The green roofs on the wall and the overview are part of the groups above.

`newtiles/table_all.tsv` lists all tiles in one table: sheets (by their real edges), tile, folder, building, files; `python3 src/renderer/retile/list.py` writes it again, `sound.py FOLDER` opens every file of a folder. The tiles were drawn into `data/tmp_renderer/newtiles/FOLDER/` and copied from there to `out/tiles/`; the folder is freed once they are packed. `newtiles/table_FOLDER.json` lists the files to take over and, per tile, the boxes in which something may change.

Three Guangzhou tiles without a false house were drawn again as well (`guangzhou_*.piers`: 128_113, 136_114, 146_117), because the stored ones were older than the layer of mapped piers.

Known, not changed: the pier in the lake near x -43556, y 27739 (Guangzhou, tile 132_109) shows only its sides. The layer puts deck heights 1.7 m above the sea; this lake lies at 15.5 m, so the water covers the deck. The remedy would be in `src/renderer/decks.py`: height above the water around the pier. Other lakes above sea level may have the same.

## What has to come along to another machine

- `data/tmp_renderer/newtiles/` without `newtiles/old/` and `data/tmp_renderer/wetland/` without `derived/` and `delivered/`. If the tiles are in `out/tiles/` already, neither folder is needed. To draw everything again, empty `src/renderer/retile/done.txt`.
- The usual inputs of the map renderer; `./atlas.sh inputs` builds `data/tmp_renderer/snap` from `data/derived`, `data/staging_edge`, `data/stations/mesh`, `data/models`, `data/models_map`, `data/tex`. That step already contains both corrections.
- The program is built from `src/renderer/src`; the source holds both corrections.
- `out/tiles/`, if only the changed tiles are to be replaced. Not needed for drawing.

## Commands, should a tile be needed again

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

Measured with 2 threads on 4 shared cores: about 12 seconds a tile, day and night together; all tiles about 2.5 hours. The overview takes 30 seconds a tile. A comparison drawing costs the same again. It scales with the threads. Memory about 2 GB with 2 threads; prepared models need up to 1.3 GB of disk in `snap/cache` (Hong Kong only) and are cleared by the tool above 3 GB. Results: about 1 MB a tile.

## Inputs and program: final state

Done on 29 December: `bld_hide.npy` is in `data/tmp_renderer/snap/derived`, the eleven grass roofs are in its `bld_attr.npy`, `data/tmp_renderer/atlasr_final` is the program that reads both. `python3 src/renderer/snapcheck.py`: 53 files compared, 120 looked for, 0 different.

Checked in the same hour:
- The input step as the package runs it (`snapshot.py` with the change of `src/pack/clean.py`, `SNAP_LINK=1`) into a fresh folder beside `snap/`, starting from the six prepared tables only: every file that the live folder has came out with the same content (79 tables and rasters, 1662 model files, 1492 station meshes), among them `bld_hide.npy` and `bld_attr.npy`, byte for byte. Four further tables come along that the renderer does not read (`lights_platform_dropped_rows`, `lights_rural_dropped_rows`, `lights_rural_tiles`, `signs_inside`). Not repeated: packing, unpacking in another folder and a new build of the program; the source has not changed since the program was built.
- Guangzhou tile 126_106 (a removed house) drawn with `atlasr_final` from the live inputs: all six pictures byte for byte as delivered.

On another machine `./atlas.sh build` and `./atlas.sh inputs` give this state by themselves.
