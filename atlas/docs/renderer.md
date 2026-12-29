# Module renderer

`src/renderer` – crate `atlasr`, a CPU renderer in Rust for the map, the station cut-aways, the network layers and the night edition. No GPU, no external service.

## Method
- Oblique parallel projection of `src/common/proj.py` (heading 12°, elevation 55°, `ve` 1.0 by default). Page position does not depend on the window, so every window of the same camera fits every other one.
- One column-major rasteriser fills a visibility buffer (height + primitive id, `ss`×`ss` samples per pixel). The same rasteriser makes the sun shadow map and the plan buffer for sky visibility.
- Shading happens afterwards. Samples of one pixel that lie on the same surface are shaded once at their centre with a filter as wide as the area they cover; shadows, tree crowns, textures, lit windows, wave crests and contour lines are still averaged over the samples. A pixel with several surfaces is shaded several times. Usual cost: 1.0 to 1.6 shaded points per pixel instead of 4.
- Day and night are shaded from the same visibility buffer, so both editions have identical geometry.
- The network layers (`lines`, `uc`, `planned`, `ghost`, `ghost_uc`, `ghost_planned`) are drawn against that buffer in the same pass and written as transparent PNG.
- Every random choice is hashed from positions or feature seeds, never from a tile or a row number. Tiles are independent and have no seams.

## Use
```
THREADS=4 src/renderer/run.sh fresh proof_base proof_cut   # freeze the inputs, prepare them, render
src/renderer/run.sh prepare proof_base                     # freeze and prepare only
THREADS=4 src/renderer/run.sh proof_base proof_cut         # continue after a stop or a restart
src/renderer/atlasr.sh render scene.json [--out file.png] [--threads 2] [--force] [--light day,night]
src/renderer/atlasr.sh project scene.json lon lat z      # page position in m, then PRDTM x y
python3 src/renderer/prep.py       # after every change of bld_*.npy: building ids for models and stations
python3 src/renderer/mkstyle.py    # after a palette change: writes style.json
python3 src/renderer/tests/test_renderer.py [map|wall|city|hills|inset|cut|port|stack|bridge|stadium|wheel|harbour|portal|portal_wall|cutting|fill|depth|depth_step|solar|ponds|ponds_far|reservoir]
```
Build: `src/renderer/build_fast.sh /home/user/prd-atlas/data/tmp_renderer/atlasr_final` (link-time optimisation; the scripts use this file). For development: `cd src/renderer && cargo build --release -j2`, then start scripts with `BIN=` the new program. Both give the same pictures.

With `--out` one picture is written, plus `<name>_night.png` and `<name>_<layer>.png`. With `out.grid` the page grid is written:

| File | Content |
|---|---|
| `{prefix}_{col}_{row}.jpg` | day |
| `{prefix}n_{col}_{row}.jpg` | night; `out.jpeg_night` 95 with full colour resolution, because its dark parts are lifted later (day `out.jpeg` 90) |
| `{prefix}_{col}_{row}_w.png` | 8 bit, full size: share of open water in the pixel (piers, bridges, boats and trees count as not water); missing = no water |
| `{prefix}_{col}_{row}_z.png` | 16 bit, model height = value × 0.1 − 1000 m, 0 = empty, at 1/`aux_div` |
| `{prefix}_{col}_{row}_id.png` | RGBA read as big-endian u32: kind << 28 \| index; same size as `_z` |
| `{layer}_{col}_{row}.png` | network layer, straight alpha; missing = empty |
| `{prefix}_{col}_{row}.sig` | fingerprint, see below |
| `anchors.json` | pixel positions of station markers and direction arrows |
| `manifest.json` | camera, tile range, formats |

Column 0, row 0 starts at the page corner `camera.u0, camera.v0`; columns run right, rows run down. Kinds: 1 terrain, 2 wall, 3 roof, 4 tree, 5 mesh (index 0x0fffffff = sign), 6 deck, 7 deck side, 8 cut face.

### Fingerprints
Each finished tile stores three hashes: `code` (renderer sources, style, scene settings), `files` (size and time of all input files) and `content` (everything gathered for this tile, including shadow casters and light sources outside its edge).
- `code` differs: the tile is rendered again.
- Only `files` differs: the tile is gathered without shading and rendered again only if `content` changed.
- Interrupted runs continue where they stopped; `--force` renders everything.

After an exchange of input files do not start a finished product again as a whole: longer rasters begin at another corner, which changes the last digits of all heights and so every `content` hash. Render the tiles that show the change with their own tile list and `--force`, then mark the rest as current with `python3 src/renderer/stamp.py FRESH.sig DIR...` (`FRESH.sig` is the fingerprint of any tile rendered with the present inputs). `python3 src/renderer/affected.py ROWS PRODUCT OUT.json` writes that tile list for given rows of the building table, with their shadows.

The delivered tiles were drawn over three days with several states of the program and of the tile lists; every correction was drawn again only where it shows. Their fingerprints therefore carry different `code` values, and the times of input files change when the package is unpacked. A run over a whole product would draw all of it again. To change something, draw single tiles (see below); to keep all others, leave them as they are.

### Frozen inputs
`python3 src/renderer/snapshot.py` copies all inputs to `data/tmp_renderer/snap` (later runs copy only changed files; station meshes and the Hong Kong and Macau models are hard links). The proof scenes read from there. Do this before every render that takes longer than a few minutes: if another module writes a file during a run, neighbouring tiles see different data, or the run crashes on a half-written file. `bld_ids.npy` is refreshed in the same step.

### Long runs
`src/renderer/run.sh` is the one start command. With `fresh` it takes the snapshot, prepares it (`atlasr bake`: rasters and models in the form in which they are read, about 9 GB in `snap/cache/bake`; only changed files are prepared again, files no longer used are removed) and renders the scenes in order. Without `fresh` it goes on: the frozen inputs are not touched, finished tiles are skipped by their fingerprint. All state is on disk. `snap/COPIED` and `snap/READY` mark the finished steps, logs are `data/tmp_renderer/run_*.log`, the inputs of a run are listed in `run_inputs.txt` (also `snapshot.py --list`) and their checksums in `run_inputs.md5` (check: `cd data/tmp_renderer/snap; md5sum -c --quiet ../run_inputs.md5`). The renderer runs at the low priority of `slot.sh` (nice 10). A scene renders a rectangle of the page grid, or with `out.tiles` (a tiles.json) and `out.set` the listed tiles of named products. `grid.sh` starts a crashed render again, at most three times.

### Page corners beyond the data area
The pages are turned by 12 degrees, so two corners of the overview and the wall reach past x −150000 and y −120000 (overview 1.5 % of the picture, wall 0.9 %; the other sheets not at all). The modules supply longer files for x from −158520 and y from −135540 in `data/staging_edge`. They never replace `data/derived`, because other modules use fixed origins. The frozen inputs take them by themselves: `snapshot.py` prefers a file of the same name in `data/staging_edge`.
```
python3 src/renderer/edge.py tiles        # page tiles inside / touching the edge -> data/tmp_renderer/tiles_core.json, tiles_edge.json (scene overview_edge)
python3 src/renderer/edge.py update       # longer files delivered again: checks that old records and cells are unchanged, then exchanges them
src/renderer/run.sh bake overview_edge    # prepares what changed
```
26 of the 280 overview tiles, 9 of the 2,612 wall tiles and 23 of the 372 tiles of `wall_far` need them. Tiles rendered with the short and with the longer files are the same except for rounding: sea and city identical, in dense forest single JPEG blocks differ (mean 0.15 of 255 at most). What is still empty in the outermost tiles lies outside the printed page.

### Wall in sections
`python3 src/renderer/sections.py` writes the scenes `wall_s1` to `wall_s5` (`_base`, `_cut`): three panel columns each, from west to east. Order: 4 (Hong Kong, Shenzhen), 2 (Guangzhou), 3, 5, 1. Neighbours share three columns of tiles (two of `wall_far`); as long as these exist nothing is drawn twice, and both sections show the same files at their joint. When the editions of a section are composed, its pictures and ribbons can go; `base_*_z.png` and the anchor lists stay for the viewer.
```
THREADS=4 src/renderer/run.sh wall_s4_base wall_s4_cut
```
`wall_far` (3.2 m/px, open country and sea) is drawn section by section too, with the coarse columns that lie under the section. No metro or rail line passes through it, so it has no ribbon set.

The border between 1.6 and 3.2 m/px must not show. Three things take care of it:
- `look.style_mpp` = 1.6 in `wall_far_base`: road colours, cars and headlights, slope of the crowns, containers, signs and soft edges follow the print scale and not the resolution. Without it motorways turn from grey to orange at the border and lose their traffic.
- `farseam.soften()`: the sharpness of a fine tile fades over 900 px (72 mm in print) towards a side with coarse tiles.
- `farseam.far()`: enlarges a coarse tile to the fine grid and takes back up to 2 % of brightness by day where there is fine detail (0.00105 per grey level of mean step between neighbouring pixels, measured on ten tiles drawn in both sizes; calm water needs none; by night the difference is 0.3 grey levels and stays).
Both functions are applied when the wall is put together, before the colour grading, and not to ribbons. Checked at borders with forest, motorway, town, open sea, a coast and depth lines.

### Drawing single tiles again
Never start a finished product as a whole after a change of the inputs: the file dates would redraw everything. Take a list of tiles instead.
```
python3 src/renderer/lit_tiles.py guangzhou,shenzhen SLUG ...      # tiles that show a landmark, its glow or its reflection
python3 src/renderer/affected.py ROWS.json shenzhen                # tiles that show buildings, also [row, greater height]
python3 src/renderer/cut_tiles.py shenzhen snap/mesh @SLUGS.txt --out LIST.json   # tiles touched by the openings of these stations
python3 src/renderer/part.py shenzhen_base PART.json 231_163 ...   # scene for these tiles; render it with --force
python3 src/renderer/stamp.py FRESH.sig out/tiles/city/base        # afterwards: brings the other signatures up to date
```
A whole city sheet is drawn beside the old one and exchanged when it is complete and checked:
```
python3 src/renderer/newsheet.py macau        # scenes for all tiles, day and night, middle of the sheet first, tone on
src/renderer/newsheet.sh macau                # draws base, then cut (STAGES=b only base, BIN=program); stops below 6.5 GB free disk
python3 src/renderer/swap.py macau --go
```
**Decks at openings.** A piece of a road, footbridge or railway deck that reaches into a station opening ends at the edge of the opening; a remainder under 2 m is left out. A piece that starts inside an opening and leaves it is drawn from the edge on. Pieces are tested every 0.5 m. `ATLASR_DECKLOG=1` lists these pieces (`DECK kind over|gap x y z inside m outside m`) and draws nothing; tiles without such a piece are the same as before.

`python3 src/renderer/cutborder.py SHEET` lists tiles that lack a cut picture although an opening reaches their border, and compares jumps along the borders between tiles with the same count inside the tiles. Run it before a sheet is reported complete.

`python3 src/renderer/swap.py SHEET` checks a sheet drawn into `out/tiles/city_new`; with `--go` it takes the place of the old tiles in `out/tiles/city`, including `cut`, `bare` and `bare_cut`.

`part.py` keeps all sheets of the folder in the tile table, so `anchors.json` and `manifest.json` stay complete. Run without `--force` on a finished tile it writes only these two files.

### Prepared lamps and signs
`python3 src/renderer/lightprep.py [lamps] [signs]` reads `lights.npy` and `signs.npy` of the frozen inputs and writes `lights_r.npy` and `signs_r.npy` beside them. The renderer takes the prepared file as long as it is not older than its source, so run it again when these tables change. `snapshot.py` leaves the prepared tables in place; for the delivered state they come with the package (see "Files a rebuild needs"). The tables of module lumen are not changed. The rules are in the table below.

`python3 src/renderer/decks.py` makes `dk_items`, `dk_rings` and `dk_verts` in the same place: decks of piers and crowns of breakwaters that the area table does not hold. It prints how many lie on each city sheet and writes the tiles to `data/tmp_renderer/deck_tiles.json`. Run it again after a change of `ar_*`, `ln_*`, `hks_ln_*` or the land masks.

`python3 src/renderer/portlight.py` (called at the end of `lightprep.py`) adds the working light of container terminals: `lights_r.npy` gets lamps of kind 10 (`power` as usual, `dirx` = height that sets the width of the pool in m, `diry` = strength of the visible lamp) in place of the old yard lamps, and `port_r.npy` is `port_items.npy` with the masts of these lamps. The renderer reads `port_r.npy` if it is there.

`python3 src/renderer/apronlight.py` (called at the end of `lightprep.py`) sets the masts of airport aprons. No mast positions are mapped at the airports of the region (one lighting mast near Foshan excepted), and the lamp table has them on a grid of 95 m, also in the middle of the stands. The script puts masts of 24 m along the apron edge, about 85 m apart and at least 62 m from the centre line of taxiways and runways, each with a visible lamp and four pools of light towards the stands (rule, q 2). Yard masts within 400 m of an apron keep their place and get a visible lamp. Added on 27 December 2026 for the wall and later sheets; the edges of aprons on the Macau, harbour, Guangzhou and Shenzhen sheets (11 tiles) still show the old lamps.

Sea marks: buoys, beacons and small harbour lights keep place, height (3.5 m) and strength (60 cd) of `lights.npy`, which are rules, and take the colour mapped in OpenStreetMap from `seamarks.parquet` (module lumen). A minor light without a colour takes that of its body, else white; other marks without a mapped light stay dark. `lightprep.py marks FILE` applies this to a finished `lights_r.npy`. By day no body is drawn. At 6.4 m per pixel these lamps do not show.

**Lamps taken out of the table.** `lightprep.py drop ROWS.npy OLD_TABLE.npy PREPARED.npy` removes exactly these lamps from the prepared table. A new run of `lamps` would also move the masts of yards and ports, because its random numbers shift with the number of rows. `nightset.py PRODUCT [MIN]` makes scenes for the night pictures of the tiles that lose more than MIN lamps (3), plus every neighbour into which the light of such a lamp reaches, so that no half pool of light stays at a border. Night drawn alone gives the same bytes as day and night together; it needs neither the day picture nor the depth files. `nightswap.py PRODUCT base|cut FOLDER [--go]` checks the pictures (none may be brighter than the one in place) and puts them in place.

### What stands over an opening
Nothing may float where a street, a deck or a building was taken away. `tile.rs`, `dress.rs`, `night.rs` and `support.rs` apply these rules when a tile with openings is gathered:

| Object | Rule |
|---|---|
| road and rail decks | cut sample by sample at the edge of the opening (`DeckCut`), the cut face is closed (`deck_ends`); a piece that lies nearly all in openings is left out; piers inside an opening are left out |
| raised tracks under a hall whose roof is opened | the window in the roof goes through them as well: what lies in the picture of the pit is left out (Foshan West, Guangzhou South) |
| railway viaducts over a pit in the open air | cut over the station floor; for the stations in `window` of the scene (Fuhai West, Tanwei) the deck ends at the edge of the pit in the picture. The viaduct at Laojie crosses the pit whole |
| cars, buses, trams | gone if the centre or a corner stands in the opening |
| trains | each car, tested along its middle line |
| masts, lamps, cranes | parts that touch each other are one object; it goes if its foot stands in the opening. What only leans over the edge stays |
| canopies | gone if fewer than half of the corners are held by the ground or by a building that is drawn |
| signs | gone if the wall behind them is not drawn |
| red lights on towers | stay only where a roof is really drawn at most 15 m below them (`support::roofs`, looks from above). In the harbour sheet 42 stay (roof 0 to 12 m below), 39 go (nothing for more than 140 m) |
| parts of detailed models | a part nearly all over the opening goes, also a part that stood on a building now taken away; terraces and bus decks on the ground are cut along the edge; whole buildings that reach a little over the edge stay |
| trees | none with the trunk in an opening; crowns may lean over the edge |
| figures in stations | those without a floor below are taken out of the station copy, see `fixpeople.py` |

Check: `ATLASR_DECKLOG=1 atlasr render SCENE --force` draws nothing and prints one line per loose object without support (`SUP kind none|part x y z gap inside|edge|out`), the deck samples that would lie in an opening (must be 0) and every part that a rule removed (`DECK ...`). `ATLASR_PICK="u,v u,v"` names the object drawn at a place of the page. The check runs over all openings of a sheet before its tiles count as finished.

### Corrections made in the frozen inputs
They are not in `data/derived`; `snapshot.py` applies them at its end, so a rebuild gives the same tiles.
- `oldroad.py DERIVED_DIR --go`: the old patrol road (class 101 of the Hong Kong road areas) crosses open water at the straightened border river. The wet parts of 42 pieces, 2,824 m2, are cut off. 51 places in Hong Kong were looked at; only these cross open water.
- `fixpeople.py --apply MESH_DIR` with `figures.json`: figures whose feet have no floor below them, by station and place. `--find LOG` adds those that the check above reports.
- `grassroof.py DERIVED_DIR` with `grassroof.json` (28 December): grass on roofs. Eleven buildings, found again by the number of the footprint (`csuid`) or by the id in the building data (`oid`).
  - Roof material 13, the whole roof a lawn with the colour and texture of mapped grass on the ground, without roof boxes, paths or shrubs: the visitor centre of the Hong Kong Wetland Park (footprint 1857936580T20050818, 14,953 m2; source: Architectural Services Department, paper CIB3806, and the park's own pages, read as search extracts), Link CentralWalk in Shenzhen, the covered reservoirs Tuen Mun North, Sha Tin North (all three from `src/buildings/planted.json`), Tseung Kwan O Primary, Au Tau No. 2, Tseung Kwan O West Low Level, Junk Bay High Level and Pai Tau Hang (OpenStreetMap: `roof:surface=grass`). CentralWalk stands in `planted.json` with paths and shrubs; it is drawn as a plain lawn like the others, because paths and shrubs there would be made up.
  - Roof material 14 (`"roof": "park"`): a park mapped in OpenStreetMap lies on the roof. Inside its outline (area class 1 in `ar_items`) the ground of a park at street level, no roof boxes and no roof lamps there; the rest of the roof stays. Yan Cheung Road Park (21,246 of 22,048 m2 lie on the building) and South Horizons Phase IV Park.
  - Left out: Activity Green in Tseung Kwan O. The depot below it is not drawn as a building, its deck is shown as ground, and the park is there already. Other covered reservoirs have no source for a grass roof and keep their roofs.
  - Known limits: roofs are flat at one height (the Wetland Park roof really rises as a slope from the entrance, drawn at 7.6 m). Au Tau No. 2 lies on no city sheet, only on the wall and the overview.
- `bld_hide.npy` (28 December, from the buildings module): 973 rows of the building table that are really stretches of road or viaduct in the satellite data. The renderer reads the file itself (one column of whole numbers = rows of `bld_items.npy`; no file = nothing hidden; a row that does not exist stops the run). These rows get no walls, roof, roof parts, shadow, window light or signs, and no longer hide street lamps below them; containers may stand there. Three things still use their footprints, so that nothing changes beside them: the shape of the ground next to roads in cuttings, the places of the direction arrows, and the choice of buildings that hide a station opening. `bld_hide.parquet` holds place and area for finding the rows again after a rebuild of the table.
- `drivesides.py DERIVED_DIR`: 17 short stretches (3.8 km) of mainland road along the Macau border had the driving side of Macau: the coast road at Gongbei, a ring road in the Zhuhai port of the bridge, the road beside the campus in Hengqin. A stretch that goes on straight into right-driving road at both ends is mainland.

- River levels and forest gaps: `dem_10.tif` and `canopy_4.tif` in `data/derived` are the corrected files (straight level step in rivers, filled holes in the tree heights). The tiles concerned are listed per sheet in `data/derived/tiles_rivers_forest.json`.
- Older versions of two models: `data/models_map/` holds `hk_hsbc.npz`, `hk_sogo.npz` and `index_hk.json` of 26 December 2026. All map tiles are drawn with them; the newer versions in `data/models` have finer signs, screens and façade parts for the close views. `snapshot.py` takes a file from `data/models_map/` instead of the one with the same name in `data/models`. All 1,661 files were compared by content on 27 December: no other differs.
- Second forest patch (27 December, 18:24 UTC): `data/derived/canopy_patch_2.pkl`, ten holes, 430 ha, written into `canopy_4.tif` in `data/derived` and `data/staging_edge` with `python3 src/ground/canopy_gaps.py write NEW OLD PATCH` at the same moment as into the frozen inputs. The cells before it are in `canopy_patch_2_undo.npz` (`at_N` column and row on the 4 m grid from x -158520, y 120000; `old_N` heights). Tiles with patched ground are in `canopy_patch_2_tiles.json`: the 10 overview tiles were drawn again after it, the 14 wall tiles and `wall_far` 4_27 are drawn after it for the first time. All city sheets and wall section 4 hold no patched cell, so it does not matter that most of them were drawn before.
- Platforms of underground stations (27 December, 21:07 UTC): 1,143 rows of `ar_items.npy` have class 0 instead of 51 and are not drawn, 13,304 platform lamps are out of `lights.npy` (module ground, `platforms.py`). The prepared lamps follow with `python3 src/renderer/lightprep.py drop data/derived/lights_platform_dropped_rows.npy OLD_lights.npy lights_r.npy`; the command takes out exactly the listed lamps, for street lamps by place, for others also by height and kind. Tiles concerned: `data/derived/platform_tiles.json`. The overview (47 tiles, a platform is about 2 pixels wide) and five wall tiles with railway slopes that change by fewer than about 100 pixels were not drawn again.
- Prepared tables: `lights_r.npy` and `port_r.npy` of the final maps were made in two steps, a full run of `lightprep.py` and later an exact removal of single lamps with `lightprep.py drop`. A fresh run of `lightprep.py lamps` gives the same rules but other random places for yard masts, so for an exact rebuild these two files are taken from the package, not made again.

Checked on 28 December, all 3,233 files by content: the frozen inputs differ from `data/derived`, `data/staging_edge`, `data/stations/mesh` and `data/models` in 50 files. 41 come out of these scripts: `hks_ar_items`, `_rings`, `_verts`, `_seam` (old road), `ln_attr` (driving side) and 36 station meshes (figures). Three are the older models from `data/models_map/`. Six are the prepared tables `lights_r`, `port_r`, `signs_r`, `dk_items`, `dk_rings`, `dk_verts`. Two more, the light wall of the M+ tower, are copies from `data/tex`. Since the grass roofs (28 December) `bld_attr` is one more corrected file; `bld_hide.npy` came in as a plain copy. In place in the live folder since 29 December, 02:55 UTC.
`data/staging_edge/bld_attr.npy` is older than `data/derived/bld_attr.npy` and lacks the four planted roofs of `src/buildings/planted.json`; because the longer file is the one that is read, tiles drawn after 26 December, 18:18 UTC, showed Link CentralWalk and the reservoirs Tuen Mun North and Sha Tin North with plain roofs until these were drawn again with `grassroof.py`. All other tables and rasters of the two folders were compared on 28 December: apart from the area tables, which are numbered anew when they are joined, they have the same content where they overlap.

- Gaps in viaducts beside stations: above-ground Hong Kong stations with their own model bring a piece of their track; until 27 December, 09:16 to 16:42 UTC, the drawn viaduct could end some metres before it. Tiles drawn earlier were compared with new drawings; where a gap showed at 100 % they were exchanged (harbour 4 tiles, Sha Tin 6, Tuen Mun 8 with neighbours, Lok Ma Chau in Shenzhen). At 1.6 m/px no gap is visible.
- Corrected landmark models taken over after the first snapshot: sports centre and culture halls at Shenzhen Bay (27 December, 22:43 UTC), seven stadiums and gymnasiums in Guangzhou, Zhaoqing, Jiangmen, Qingyuan and Zhongshan (22:55 UTC). All tiles that show them are drawn with the new ones.

### Checks of exchanged tiles
A tile drawn again must meet its neighbours. `src/renderer/checks/` holds the small programs used: `edge3.py NEW OLD` lists neighbours that see a change in their edge strip, `seamcheck.py NEW OLD` measures the step across every border and reports places where it grew against the old pictures, `edgelay.py DIR TILE...` follows lines and arrows across borders. No border got worse in the harbour, Sha Tin, Tuen Mun, Shenzhen extension, Guangzhou, Foshan and Dongguan sheets; Guangzhou has 600 compared borders, one report there (127_111) was looked at and is no fault. Where the exchange ends, at Dongguan 201_112 / 202_112, about 25 pixels of the border differ by at most 8 of 255. `nontint.py` lists all changes larger than 14 of 255, `mplace.py` and `dkplace.py` compare and put the new files in place.

**Arrow layers of the base.** `ghost_`, `ghost_uc_`, `ghost_planned_` and the files in `bare/` are dimmed where something stands on the ground above the tunnel, so they depend on the picture below. When the false platforms were taken out, these layers had to follow: `ghostrun.py KEY SHEET TILE...` draws only the layers, `ghostcmp.py NEW OLD [--go]` lists the changed files, `ghostput.py KEY` puts them in place. Done for Shenzhen, wall section 4, harbour, extension, Guangzhou, Foshan and Dongguan.

`cutview.py` and `cutspot.py` make contact sheets of the station openings, by day and by night; every opening is looked at before a sheet or section counts as complete. `chain.sh SCENE...` draws scenes one after the other, waits while the disk is too full and goes on by itself.

**What covers an opening.** `ATLASR_HOLELOG=1 atlasr render SCENE --force` counts for each station the pixels of its opening and what hides them, by kind (tracks under a hall, tracks over the pit, tracks in front, road decks, models, buildings, other). The tiles it writes are empty, so the scene must point to a folder of its own (`holescan.py`, `holesum.py`). Run over all sheets and wall sections on 28 December: only Foshan West (25 % covered) and Guangzhou South (0.7 %) had tracks under an opened hall; both are corrected. `ATLASR_NOWINDOW=1` switches the correction off for comparison.

### Files of rules
- `night.json`: own light of single models. `edge` colour of lit roof edges, `slot` of dark openings in a roof photo, `wash` even light on the roof, `face` even light on the walls, `low` height above the base in m where these start (14), `zone` outline in model metres to which they are limited, `gain` more light from the windows (split evenly into more lit rooms and brighter rooms).
  `own` multiplies the light a model brings itself; `led` a second colour that plays over the skin up to `led_to` metres above the base.
- Light walls: `data/tex/<slug>_wall.png` with `<slug>_wall.json` beside it gives one facade of a model an emissive picture, at present the M+ tower (`hk_m_plus`, file made by `src/views/mplus_wall.py`, the same for maps and close views). The picture holds only what shines, black is off. The json has the lower corners `p0` and `p1` and the upper edge `top` in model metres; optional `night` (strength by night, default 0.5) and `day` (default 0.11, so that it just reads in sunlight). Each map pixel takes the exact mean of the picture over its own footprint. `snapshot.py` puts the two files beside the model in the frozen copy. A model with a light wall gets no drawn windows and no other glow of its own: its walls stay as in its texture. The code is `ledwall.rs`.
- `glass.json`: models in front of an opened station of which only parts become glass, see the head of the file. Outlines are in map metres.

### Numbers of models and stations
The pattern of lit windows on a landmark and the tint of its glass start from the number of the model. The number is its position in the lists `index_gz.json`, `index_hk.json`, `index_sz.json` of the frozen inputs, then the stations by name. Adding a model in the middle of a list therefore changes the night pattern of the models after it.
`src/renderer/model_numbers.json` holds the numbers used up to 26 December 2026, 11:31 UTC (1,569 entries). Copied by hand to `snap/models/order.json` it replaces the running number. **Leave it out to draw tiles that match the delivered wall.** The list was in use only on 26 December from 12:21 to 18:18 UTC; the snapshot of 18:18 took it out, and all later tiles have the running number. Checked with wall tile 49_53 by night (Cotai): without the list 83 pixels differ from the delivered tile by more than 14 of 255, with it 24,645. The first 297 numbers (Guangzhou) are the same both ways.

### Files a rebuild needs
From an unpacked package, after `python3 configure.py` and `./atlas.sh build`, one command makes the input folder `data/tmp_renderer/snap` as it was for the delivered tiles:
```
SNAP_LINK=1 bash src/renderer/unpacked.sh     # about 20 s and 0.3 GB; without SNAP_LINK=1 copies, about 6 GB
./atlas.sh tile wall_s3_base 48_28            # a wall tile, by day and by night, into out/tiles/city/base; other folder: OUT=...
./atlas.sh tile hk-shatin_base 268_171        # a tile of a city sheet
```
The package brings the six prepared tables in their place, `snapshot.py` adds everything else and applies the corrections, `snapcheck.py` compares the 53 files that are not plain copies with `src/renderer/snap_sums.txt` and stops with a message if one is missing or different. Keep the file times (`configure.py` sets them): a prepared table older than its source is not used. **Do not run `lightprep.py` or `decks.py` for the delivered state**, they write new tables over the ones of the package. They are needed after a change of the data: `snapshot.py`, then `lightprep.py`, then `decks.py`.

| File | Why |
|---|---|
| `data/derived`, `data/staging_edge`, `data/stations/mesh`, `data/models` | the plain inputs; a file in `data/staging_edge` is taken instead of the one with the same name in `data/derived` |
| `data/tmp_renderer/snap/derived/lights_r.npy` (163.4 MB), `port_r.npy` (21.7 MB) | prepared lamps and port masts; a new run would place yard masts elsewhere |
| `data/tmp_renderer/snap/derived/signs_r.npy` (8.3 MB) | prepared signs |
| `data/tmp_renderer/snap/derived/dk_items.npy`, `dk_rings.npy`, `dk_verts.npy` (0.3 MB) | piers and breakwaters |
| `data/models_map/` | older HSBC and SOGO models of the maps with their index |
| `data/tex/hk_m_plus_wall.png`, `.json` | light wall of the M+ tower |
| `src/renderer/figures.json`, `grassroof.json`, `oldroad.py`, `fixpeople.py`, `drivesides.py`, `grassroof.py` | the corrections that `snapshot.py` applies |
| `src/renderer/retile.py`, `retile/` | draws single tiles again after a change of the building data, compares, lists the files to take over (state and commands: docs/open_renderer.md) |
| `src/renderer/scenes/`, `src/carto/products/tiles.json`, `tiles_core.json` and `tiles_edge.json` in `data/tmp_renderer` | scenes with the switches used for each sheet, tile lists |

Only records, not read by a rebuild: `data/derived/canopy_patch_2*`, `lights_platform_dropped_rows.npy`, `platform_tiles.json`, `tiles_rivers_forest.json`. Not needed: the rest of `data/tmp_renderer`, also `snap/cache`, which fills itself.

Tested on 28 December with a ZIP made by `src/pack/pack.py` (programs, documents, `data/tex`, `data/models_map`, the six tables), unpacked in an empty folder; the four folders of plain inputs were linked in, and the finished renderer was used instead of a new build. All files of the new input folder have the same content as the original one. The wall tiles 48_28 (Dongguan) and 49_53 (Cotai) and the Sha Tin tile 268_171, day and night, are the same byte for byte as drawn from the original folder with the same program. Against the delivered tiles 31 to 311 of 4.2 million pixels per picture differ by more than 14 of 255, on average less than 0.12. The delivered ones were drawn earlier; the reason for the small rest was not looked for. Not tested: the way without `SNAP_LINK=1`, and tiles with openings.
The input step was tested again on 29 December after the grass roofs and `bld_hide.npy`: a fresh folder has the same content as the live one, and one tile drawn from the live inputs is byte for byte the delivered one (docs/open_renderer.md).

The wall was finished section by section (4, 2, 3, 5, 1). After that 144 day tiles with depth lines on flat seabed (98 near, 43 far, 3 openings) were drawn again with `look.soft_depth`; the other tiles do not change with it by more than 3 grey levels.

Four tiles were drawn with the newer slope rule (`slope_cls` 8) although their sheet has 5: 266_180 and 264_176 (harbour), 235_150 and 236_150 (northern Shenzhen).

### Unpacked rasters
Terrain, canopy and colour rasters are unpacked once into `snap/cache/bake/*.ras`. `grid.sh` does this at the start (`atlasr bake SCENE --rasters`) and removes the unpacked files of older versions. Without them a tile reads the packed files, which halves the speed.

### Memory
`grid.sh` runs one scene and resumes after a stop. `THREADS=auto` takes 4 threads and holds them on two cores while a view final is being rendered, without a restart. It passes the memory declared for the slot minus 700 MB as `ATLASR_MAXMB`. Above it only one thread starts new pieces; the log ends with the time this cost. The three `MALLOC_*` settings in `grid.sh` give freed memory back at once and belong to every long run, otherwise the limit is reached early. `cache_limit.py [MB]` keeps the prepared models below a size (`CACHE_MB`, default 1,000); they are made again on demand. During a run the program closes prepared models that no tile uses any more, longest unused first, once the open files pass `ATLASR_MAPMB` (default 1,500 MB); a file that is still open keeps its disk space even after `cache_limit.py` has removed it. Below 3 GB of free disk a long run should be stopped and continued later.

### Earth walls of openings
`openwalls.py test [SLUG...]` measures which share of a station the earth walls of its own opening hide in the view of the map (`MESH=folder` for other meshes). `openwalls.py trim FOLDER [SLUG...]` lowers walls that stand between the camera and a storey behind them: such a wall ends at the sight line to the lowest storey behind it. Of 740 stations 83 lost more than 2 % before, 4 after it (at most 2.7 %). `src/stations/ground.py` builds new meshes with the same rule; older ones need `trim`. The earth walls the renderer itself adds have the same light at night as those of the models.

### Ribbons alone
`src/renderer/lines.sh PRODUCT WIDTH_MM OUTDIR [TILES] [real|dark|slim]` draws only network layers, without pictures. It uses `atlasr_final`; another program can be given with `BIN=`. 280 overview tiles take about 110 s with 2 threads.
```
src/renderer/lines.sh overview 1.6 out/tiles/overview/lines2            # editions with lines
src/renderer/lines.sh overview 0.8 out/tiles/overview/real "" real      # editions without lines
src/renderer/lines.sh overview 0.483 out/tiles/overview/real2 "" slim   # the same, narrow set
src/renderer/lines.sh overview 1.6 out/tiles/overview/lines2d "" dark   # editions with lines, by day
EDGE_MM="0.3,0.2" src/renderer/lines.sh hk-harbour,shenzhen,guangzhou 4.4 out/tiles/city/net "" dark   # wide set of the city sheets, all in one run: one anchors.json
CUT=1 EDGE_MM="0.3,0.2" src/renderer/lines.sh hk-harbour,shenzhen,guangzhou 4.4 out/tiles/city/net_cut "" dark   # the same for tiles with openings
```
- Bold style (`out.bold`), layers from below: `rail` (open high-speed and mainline rail), `planned`, `uc`, `lines`. Opaque line colour with a thin light edge. Metro and light rail full width, all rail and other systems 0.56 of it. Two lines side by side get 7/8 of the width, three and more 0.72. High-speed rail is one mid grey; other lines keep their own colour.
- Order of parallel lines: the bold style decides it once per shared stretch (mean side of the true tracks), so ribbons keep their side. The ribbons inside the base tiles (`lines`, `uc`, `planned`) decide it point by point and can look braided where two tracks lie above each other; products use the separate sets instead: `out/tiles/wall/net_day` (dark edge), `net_night` (light edge), `net_cut_*` for tiles with openings, `out/tiles/wall_far/net_*`. `ATLASR_SWAPS=1` prints every change of sides as `SWAP ribbon line line distance gap u v`. The wall has 58 entries. The eight places where two lines change back within 2 km were looked at: one real double crossing (Shenzhen lines 1 and 11 at Chegongmiao), one false alarm, the others a terminus, a flat crossing or two tracks that run around another line.
- `real` (`out.plain`): colour only, nothing hides it. `ghost*` holds the stretches below ground, `track*` the others; each pixel belongs to one of them. Width for tram and rail 0.69 of the metro.
- `slim` (`out.slim`, with `plain`): below ground and planned plain colour without edge; the others a light deck (#e9e6df) with dark edges (#2e3438) and a coloured core of 0.8 of the width. A bundle shares its deck.
- `dark` (`out.dark`): the edge is the darkened colour of the line. The coloured band is as wide as with the light edge, the dark edge lies outside it (0.18 mm of 1.6, main line 0.1). With `out.edge_mm` = [metro, main line] the edges have that width and lie inside `ribbon_mm`; the main line then gets 0.61 of the metro. Surface lines crossing an opening are drawn at 34 %.
- `CUT=1` takes the cut scene of the product, so ribbons end at the openings. `IN_SLOT=1` is for callers that already hold a slot, `BIN` names another program.
- `ALL=1` draws also the tiles that hold no ribbon changed by an opening. Every tile with a cut picture needs its ribbon layers in `net_cut`; `swap.py` refuses a sheet where one is missing.
- The order in a bundle is decided once per common stretch, so lines do not swap sides in a bend.
- Ribbons are cleaned after they have been set side by side: joints of one line are closed again, a second track closer than 1.5 widths to the first is left out, a ribbon ends at its terminus and not in the tail tracks behind it, pieces shorter than 1.2 widths that do not touch the rest of their line on the page are left out. `ATLASR_ENDS=FILE.json` writes every ribbon end with its distance to the nearest station and to the nearest other ribbon.
- Beside an opening the rest of a dash is left out if less than a third of the dash would remain.
- Dashes of lines that are not open run along the whole line, not per piece of track: one dash lies centred on every station, at least one gap between two stations, a full dash at the ends of a line. Dash and gap are stretched alike to fit (planned 3.1 and 1.9 widths, under construction 2.3 and 0.9). Stations closer than 0.45 of a period share a dash. Loose pieces shorter than a dash are left out.

### Compositing
Base tiles are rendered once with `layers.stations=false`. Cut tiles come from a second scene with `layers.stations=true` and `out.sparse=true`, which writes only tiles touched by an opened station. Take the picture **and** its network layers from the cut folder where the tile exists there: ribbons and tunnels leave out the inside of an opening.

| Edition | Stack |
|---|---|
| L | base or cut, `lines`, `uc`, labels |
| L with planned lines | the same with `planned` under `lines` |
| R | base or cut, `ghost`, `ghost_uc`, labels |
| R0 | base, `ghost`, `ghost_uc`, labels |
| quiet editions | as R or R0, with the pictures of the folder `bare` (from base) or `bare_cut` (from cut) in place of `ghost`, `ghost_uc`, `ghost_planned`: same names, no direction arrows |

Text, line badges, termini and station markers are not drawn here (`out.markers` true draws markers for tests). A ribbon ends at the wall of an opening and does not come back on an island of ground inside it or on the strip between its two tunnels. `python3 src/renderer/stack.py DIR OUT [reduction]` makes reduced pictures of L, R and R0, day and night, from `DIR/base` and `DIR/cut`. `anchors.json` gives for each arrow the pixel position on the page grid, height, direction, line, status, next station and terminus. To test whether a label anchor is hidden, compare its height with `_z`.

## Scene file
JSON; every field is optional, unknown fields are an error.

| Field | Meaning (default) |
|---|---|
| `camera` | `heading` 12, `phi` 55, `S` metres of page per mm (100), `ve` 1.0, `ve_b` own factor for buildings, `u0`, `v0` |
| `window_mm` | `[x0, y0, x1, y1]` in page mm, y up; or `center` {lon, lat \| x, y; z; w_mm, h_mm} |
| `m_per_px` / `dpi` | resolution (400 dpi at `S`) |
| `ss`, `tile` | samples per pixel side (3), size of one parallel unit in px (512) |
| `sun` | `az` 232, `alt` 42, `soft_deg` 1.3, `strength`, `sky`, `warm`, `cool`, `bounce` |
| `layers` | switches: terrain, water, buildings, trees, areas, lines, decks, meshes, rooftop, facades, outline, contours, shadows, ao, points, containers, rail, vehicles, signs (all on); `stations` (off) opens the ground |
| `data` | `dir`, `dem` list (first has priority), rasters, `models`, `stations`, `rail_status` "O", `style`, cache sizes |
| `look` | `light` ["day"], `night_exposure` 3.0, `exposure`, `contrast`, `saturation`, `ao`, `outline`, `haze`, `far_haze_m`, `facade`, `relief`, `water_relief`, `contour`, `tree_cell_px`, `albedo_mix`, `pitch` false: masts of running tracks light the whole pitch evenly, three aims per mast (true in wall sections 3, 5 and 1; the other sheets show a darker stripe between the masts), `slope_cls` 8: a railway slope ends at roads up to this class (5 in the city sheets and wall section 4, see below), `soft_depth` true: thin depth lines on almost flat seabed (false on the overview), `untint` true: takes the tint of roofs that the building data do not have out of the satellite colour of ground and trees (false on the overview), `reflect`, `seed`; `city` 0: brighter signs and shop fronts at night, 1 on the city sheets and the wall (full strength in Hong Kong, half on the mainland, none in Macau); `style_mpp` 0: road colours, traffic and similar switches as on a sheet of this many m/px, 0 = its own; `adapt` 0 shades every sample, `ao_block` 0 looks for the horizon at every sample instead of every pixel, `geo_ss` decides sizes of drawn objects as if `ss` had that value (all three only for reference pictures) |
| `window` | names of station meshes over which a viaduct ends at the edge of the pit as seen in the picture (none; `fuhai-west`, `tanwei` in the wall, `tanwei` in Guangzhou) |
| `closed` | names of station meshes whose opening stays closed (none) |
| `cuts` | own openings: `poly` or `box`, bottom `z`; `keep` true makes a block diagram |
| `xray`, `meshes`, `background`, `transparent`, `near_m`, `far_m`, `studio` | transparency of buildings, extra meshes, sky colour, alpha output, clip distances for skylines, neutral floor for single models |
| `out` | `dir`, `prefix`, `grid`, `sparse`, `jpeg` quality (0 = PNG), `jpeg_night` 95, `aux`, `aux_div`, `id`, `symbols`, `ribbon_mm` 2.4, `bold` and `plain` (false, see Ribbons alone), `tiles` and `set`: tile list and the grids of it to render |

## Heights
`dem_hk5.tif` first, `dem_10.tif` outside it with a blended edge (`data.dem`, missing files are skipped). Models stand on `z0` where the index has it (`zref: "msl"` for bridges), otherwise on the ground below them. Station meshes are fitted from the ground file named in their `ground_ref` to the ground that is drawn; a changed file time gives a warning. Depth contours are drawn only where `dem_q_30.tif` says 4 (seabed detail there is about 460 m) and at intervals of 5 m or more. A line fades out with the share of surveyed cells within 80 and 150 m, so no short pieces are left between other sources.

## Speed and quality checks
- `python3 src/renderer/bench.py only BIN NAME [city|wall|cut]` renders the reference tiles, `bench.py gate TRUTH OLD NEW` compares two versions with converged pictures (6x6 or 8x8 samples, `adapt` 0, `ao_block` 0, `geo_ss` 2).
- Rule: in each class (whole tile, edges, smooth areas) the RMSE of the new version must not be larger. The 99.9th percentile must not be larger either; one grey level more is accepted only if the RMSE of that class is not larger and the percentile pooled over all tiles of the same scale is not larger. The mean colour of any 256 px region may move by at most 0.1 more than in the old version. No 2x2 pattern.
- If a version also changes what is drawn, each version is measured against its own converged pictures: `bench.py gate TRUTH OLD NEW TRUTH_NEW`.
- The converged pictures were checked against the old renderer with sky visibility for every sample (city and hills, 0.4 and 1.6 m/px, day and night): mean colour equal within 0.1 grey level.
- `python3 src/renderer/scale.py BIN 1 4` measures threads, `python3 src/renderer/budget.py BIN` samples tiles over every page grid and prints CPU hours per product.

- `python3 src/renderer/tests/test_renderer.py [window ...]` renders 22 windows with tiles of 700 and 190 px and compares day, night, height, ids and (for windows with stations and earthworks) the network layers. At most 1 in 10,000 pixels may differ by more than 2 grey levels. `cargo test` checks that a pool on a podium mirrors nothing below its own level.
- Last run with the delivered program, 28 December 2026: 21 of the 22 windows pass. By day at most 3 pixels of a window differ by more than 2 grey levels (largest difference 6, in `wall`), by night 4 pixels (largest difference 8, in `ponds`); heights, ids and network layers are identical, and so are both windows with depth lines. The window `map` (6.4 m/px over Hong Kong) was not run to the end: it prepares almost all Hong Kong models, and the test was stopped at 3 GB of them to protect the disk. Leave 8 GB free for it.
- Feature `nstat` (`cargo build --features nstat`) with `ATLASR_NSTAT=FILE` writes the night light per building, model and roof as JSON lines at the end of a run. It is for measuring only and changes no picture.
- Anything that reaches over a tile border must be gathered with a margin at least as wide as its reach: street lamps 60 m, signs 112 m, headlights 28 m (32 m gathered), glare 24 px, seabed line fade 160 m, mean depth beside a line 96 m. A tile with water at night renders 298 m of page above it and 16 m below it and cuts them off.

### Measured on this machine
4 cores without GPU, 4 threads, other jobs running beside it. One tile is 2048 x 2048 px, day and night together, with water mask, height and network layers.

| Run | Tiles | Time | Per tile | Files | Peak memory |
|---|---|---|---|---|---|
| overview base (6.4 m/px), first 254 tiles | 254 | 3,660 s | 14.4 s | 890 MB with all 280 | 3.1 GB |
| Hong Kong harbour base (0.4 m/px) | 352 | 2,629 s | 7.5 s | 905 MB | 2.2 GB |
| Hong Kong harbour cut | 92 | 750 s | 8.2 s | 321 MB | 2.4 GB |
| Hong Kong harbour base, final program with all lamps | 339 | 3,356 s | 9.9 s | - | 2.3 GB |
| Hong Kong harbour cut, final program and trimmed walls | 70 | 1,094 s | 15.6 s | - | 2.4 GB |
| Guangzhou base | 330 | 1,919 s | 5.8 s | 1,117 MB | 2.2 GB |
| Guangzhou cut | 95 | 503 s | 5.3 s | 354 MB | 2.2 GB |
| Shenzhen base | 465 | 3,860 s | 8.3 s | 1,229 MB | 2.1 GB |
| Shenzhen cut | 35 | 306 s | 8.7 s | 140 MB | 2.0 GB |
| Macau base (no opened stations) | 165 | 1,250 s | 7.6 s | 371 MB | 1.8 GB |
| Guangzhou, tiles with new trees | 28 | 323 s | 11.5 s | - | - |
| Macau, tiles with new trees and turbines | 33 | 334 s | 10.1 s | - | - |
| overview tiles with little city | 18 | 131 s | 7.3 s | - | 2.7 GB |
| Foshan base | 165 | 1,168 s | 7.1 s | 558 MB with cut | 2.0 GB |
| Foshan cut | 14 | 147 s | 10.5 s | - | 2.0 GB |
| preparing all inputs | - | 143 s | - | 8.9 GB | - |
| overview, partial redraw with 2 threads | 119 | 1,837 s | 15.4 s | - | - |
| Shenzhen base and cut, last program | 465 + 156 | 2,529 s | 4.1 s | - | - |
| wall_far, sample of 12 tiles, 1 thread (processor time) | 12 | 113 s | 9.4 s | 2.5 MB per tile | - |
| Foshan base and cut, last program | 165 + 49 | 1,978 s | 9.2 s | - | 2.1 GB |
| Sha Tin base | 120 | 1,597 s | 13.3 s | - | - |
| Tuen Mun base | 110 | 1,285 s | 11.7 s | - | - |
| wall section 4, tiles with openings | 126 | 1,598 s | 12.7 s | - | - |
| wall_far of section 4, 1 thread | 90 | 795 s | 8.8 s | 2.5 MB per tile | - |
| Dongguan base and cut | 165 + 10 | 1,309 s | 7.5 s | - | - |
| northern Shenzhen base and cut | 217 + 38 | 2,185 s | 8.6 s | - | - |
| wall section 4, night alone | 201 | 2,359 s | 11.7 s | - | 2.0 GB |
| wall section 4, night of tiles with openings alone | 60 | 680 s | 11.3 s | - | 1.8 GB |
| Hong Kong harbour, openings, 2 threads | 52 | 920 s | 17.7 s | - | 1.4 GB |
| overview, river and forest tiles, 2 threads | 135 | 3,300 s | 24.4 s | - | 1.9 GB |
| wall section 4, openings with the final rules, 2 threads | 126 | 1,640 s | 13 s | - | - |
| Shenzhen, openings with the final rules, 2 threads | 46 | 537 s | 11.7 s | - | 1.3 GB |
| Guangzhou, openings with the final rules, 2 threads | 179 | 1,940 s | 10.8 s | 640 MB | 1.3 GB |
| Guangzhou, base tiles with rivers and new models, 2 threads | 21 | 169 s | 8.0 s | 76 MB | - |
| Macau base with the final rules (single-deck buses, black taxis), 2 threads | 165 | 1,440 s | 8.7 s | 300 MB | 1.0 GB |
| Macau, openings with the final rules, 2 threads | 8 | 81 s | 10.1 s | 37 MB | 1.2 GB |
| Shenzhen extension, openings, 2 threads | 38 | 524 s | 13.8 s | - | 1.3 GB |
| Shenzhen extension, base tiles with rivers, 2 threads | 5 | 72 s | 14.4 s | - | - |
| Sha Tin, openings with slopes, 2 threads | 5 | 71 s | 14.2 s | - | 1.2 GB |
| Sha Tin, base tiles with slopes, 2 threads | 5 | 98 s | 19.6 s | - | 1.1 GB |
| Dongguan, base tiles with rivers, 2 threads | 11 | 115 s | 10.5 s | - | 1.0 GB |
| Foshan, openings with the final rules, 2 threads | 49 | 617 s | 12.6 s | - | 1.3 GB |
| wall section 4, base tiles with slopes, 2 threads | 12 | 191 s | 15.9 s | - | 1.1 GB |
| Guangzhou, base tiles without false platforms, limited tint, day and night, 2 threads | 193 | 2,385 s | 12.4 s | - | 1.2 GB |
| harbour, the same, 2 threads | 21 | 284 s | 13.5 s | - | 1.1 GB |
| Shenzhen extension, the same, 2 threads | 14 | 215 s | 15.4 s | - | 1.1 GB |
| Guangzhou, openings, the same, 2 threads | 163 | 2,262 s | 13.9 s | - | 1.4 GB |
| Foshan, base tiles, the same, 2 threads | 76 | 585 s | 7.7 s | - | 1.1 GB |
| Foshan, openings, the same, 2 threads | 44 | 625 s | 14.2 s | - | 1.3 GB |
| Dongguan, base tiles, the same, 2 threads | 23 | 197 s | 8.6 s | - | 1.1 GB |
| wall section 2, base, northern part, 2 threads | 330 | 2,987 s | 9.1 s | - | - |
| wall section 2, base, southern part, 2 threads | 349 | 2,574 s | 7.4 s | - | - |
| wall section 3, last run, base, 2 threads | 36 | 286 s | 7.9 s | - | 1.1 GB |
| wall section 3, last run, openings, 2 threads | 36 | 310 s | 8.6 s | - | 1.1 GB |
| wall section 3, far, 2 threads | 5 | 46 s | 9.2 s | - | 1.0 GB |
| wall section 5, base, 2 threads | 186 | 1,549 s | 8.3 s | - | 1.2 GB |
| wall section 5, far, 2 threads | 104 | 708 s | 6.8 s | - | 1.2 GB |
| wall section 1, base, 2 threads | 381 | 3,352 s | 8.8 s | - | 1.4 GB |
| wall section 1, far, last run, 2 threads | 55 | 638 s | 11.6 s | - | 1.2 GB |
| arrow layers of the base, Guangzhou, 2 threads | 153 | 400 s | 2.6 s | - | 0.6 GB |
| arrow layers of the base, wall section 4, 2 threads | 39 | 184 s | 4.7 s | - | 0.8 GB |
| ribbon set of the overview, layers only | 280 | 75 s | 0.3 s | - | - |
| arrow-free layers of five city sheets, layers only | 1,477 | 302 s | 0.2 s | - | - |

The overview takes longest per tile because one tile covers 13 x 16 km with every building in it.

Areas with soft borders (grass, soil, water edges) are filled only in a window of their outline plus 24 cells of 2 m; before, each area went over the whole tile. This made wall tiles of Hong Kong and Shenzhen about 1.9 times faster (122 to 64 processor seconds for three tiles) and Guangzhou 1.25 times; 37 files compared are byte-identical.

### Limits
- Only a parallel projection; no perspective. Pictures from eye level come from module views.
- Light is direct sun or lamps, sky visibility and one mirror at the water level. There is no light bounced between buildings, and glass façades do not mirror their real surroundings.
- Reflections at night leave out lights more than 195 m above the water and shores that lie outside the gathered strip of 298 m of page.
- Names on small signs are too small to read below 3 px of letter height; those boards stay plain.
- Rows of the building table with `h` and `h0` = 0 are left out: no walls, roof, shadow or id. Do not set `nring` to 0 for that.
- Buildings without a model are extruded outlines with a flat or simple roof; their windows are drawn in (see below).

## What is measured and what is drawn in
Positions, outlines, heights, tracks, station levels and named landmarks come from the other modules and keep their `q` there. The following is added by this renderer to make mapped things look built. None of it is survey data:

| Drawn in | Rule |
|---|---|
| windows, balconies, air conditioners, façade rhythm, shop fronts | from building class, material tag, height and seed |
| window grid on measured Hong Kong models | runs along the common direction of each flat wall (2.5 degrees), not along single triangles. `ATLASR_OLD_WALLS=1` draws the former grids, for a comparison with older tiles |
| ground around fish ponds (classes 60 dike, 62 verges) | outlines from the pond and road data of module ground. Grass and bare soil on it are drawn in patches, not surveyed. This ground, and paved yards (class 61), cover water: `"dry"` in `style.json`. Real ponds (class 22) are `"wet"` and stay open water |
| sunken floors of dry docks | `docks.json` of module ground: axis and width are mapped, the depth is a rule by width (6, 10 or 12.5 m below the rim; q 2), not a measured level |
| planted roofs (roof material 12) | that a roof is planted comes from the building table; lawn, paths, beds and shrubs on it are drawn in, not surveyed. Hong Kong harbour and Guangzhou were drawn before this surface existed |
| rooftop plant, water tanks, stair heads | from class and roof size; helipads only where mapped |
| building sites | shell up to min(35 % of the final height, 42 m), hoarding and crane; only for buildings tagged as under construction |
| road vehicles, lane marks, crossings | on mapped roads; crossings only where mapped. The driving side is an attribute of each road (left in Hong Kong and Macau). Kinds by region: Hong Kong double-deck buses and red taxis; Macau single-deck buses and black taxis with a cream roof; mainland single-deck buses, no taxis marked. Their number and place are invented, not counted |
| trains and trams | on mapped tracks; car numbers and sizes from general knowledge, not from a timetable |
| viaduct piers, masts, parapets | fixed spacing along mapped viaducts (piers 32 m, masts 50 m) |
| containers, ship positions, wakes, crane direction | inside mapped yards, along mapped ferry routes, at mapped berths and cranes |
| containers, berthed ships, moored boats up to 2.5 m/px | solids of `port_items.npy` (module ground: mapped places, content by rule). On coarser pictures the renderer fills mapped yards with its own simple stacks. No tree stands within 3 m of a solid on land |
| light of container terminals | masts of 32 m in the lanes, about 85 m apart and 4 m clear of buildings; lamps under boom, girder and portal of the quay cranes; lamps every 34 m along both sides of ships of 90 m and more. All by rule |
| light on moored boats | one in ten small boats has a weak cabin light, about 45 % of the larger ones; a third of the windows of a ship's house are lit; anchor lights where the port table has one |
| small wind turbines (class 42) | vertical axis, on the roof or on the ground, height and rotor from the table |
| large wind turbines (class 9) | mapped place; height and rotor from the table where they are given, else 80 m and a blade of 37 m. Tower and blade width and the position of the three blades, which face the camera, are a rule |
| light of well-known models | the mean wall light of every model was measured against ordinary buildings of the same sheet (`nstat`, see below). Models clearly darker than their neighbours have a `gain` in `night.json`: 29 in Hong Kong up to 2.6, 545 in Shenzhen up to 2.4, 130 in Guangzhou, Foshan and Dongguan up to 2.2, none in Macau. Rim and roof light of Hong Kong Stadium, the Coliseum, the cruise terminal and the Kai Tak venues is an assumption |
| casino hotels of Macau | own light 1.4 to 1.9 times that of the models, faint warm light on their roofs, and warm lamps along the foot of each house (`houselight.py`: 7 m in front of the wall, about 15 m apart). Strength, number and place of these lamps are assumptions, also the orange pattern on the dome of the Grand Lisboa. Lisboeta, Broadway, Andaz and Raffles have no own model and get only the forecourt lamps |
| tone beside photographic models (`look.tone`) | generic walls 10 to 34 % and roofs 12 to 38 % darker up to 50 m from a model with photographs, fading to nothing at 150 m, so that both kinds stand side by side quietly. On for all city sheets from 26 December 2026, off on overview and wall |
| tint of missing roofs (`look.untint`) | where the satellite picture shows blue, violet or clearly pink cells on dry ground or in trees, the colour turns grey and keeps its brightness. These cells are roofs that the building data do not have; without the rule open ground looked violet. Laterite and dry soil keep their red (20,100 cells on building sites and quarries checked, none changes). On for all city sheets and the wall from 27 December 2026, 21:45 UTC. The overview, at 6.4 m/px, was drawn before it; the night tiles of the Shenzhen sheet too, where the difference is at most 16 of 255 on 0.2 % of the pixels |
| borders of natural ground on detailed pictures (below 3 m/px) | between grass, scrub, wood and the like bent and softened, following the 10 m land cover; built and sports areas keep their sharp outline |
| depth lines | only on pictures coarser than 1 m/px. Depths are stored in steps of 1/64 m, so on an almost flat seabed a whole terrace, 40 to 80 m wide, has exactly the depth of a line. `look.soft_depth` (on by default): within 0.08 m of a line and where the bed is a plane apart from these steps, the line follows the mean depth over about 200 m and fades out where even that is flat (slope below 1:10,000). The overview was drawn before this rule (`soft_depth` false in its scene). `src/renderer/checks/depthflat.py` lists the tiles where it can matter |
| pitch and court lines | regulation size, placed by mapped sport, surface and shape |
| solar farms | mapped areas; rows of panels 6.5 m apart facing south, in blocks of 96 x 65 m with service lanes, are a drawn texture |
| tubes of `ghost` on the overview | above 2.4 m/px they get wider (about 0.3 mm in print at 1:110,000) and firmer than their true width, otherwise they cannot be followed |
| street trees | mapped trees and tree rows, otherwise tree cover raster |
| lit windows, street lamps, signs at night | share by class and seed around 20:30; lamps and signs from module lumen. Of the lamps under roofs and platform canopies (kind 8 and 9) one in six is drawn |
| street lamps, thinned out | lamps of 3,000 lm and more closer than 18 m on one side of a road are left out (official posts of Hong Kong; two posts facing each other across a road stay), also all lamps of tunnel sections. A lamp that stands more than 2 m inside the outline of a building over 500 m2 and below its roof is not drawn and sends no light through the roof |
| masts on car parks and small yards | areas over 7,000 m2: masts about 55 m apart and moved by up to 9 m, instead of a grid of 25 to 28 m; same light per area |
| decks of small piers | outline from the surveyed sea wall of Hong Kong harbour (its land side where that is narrower than 14 m or lies in water), from closed pier lines, or mapped pier line with a width by rule: 4 m, marina fingers under 26 m 2.4 m. Height: top of the sea wall, elsewhere 1.7 to 1.8 m above the sea |
| breakwaters | mapped outline, or mapped line 7 m wide; three steps of rock and a flat crown just above the terrain model (2.6 to 7.5 m) are a rule. Terrain within 6 m of them is left out |
| harbour beacons | mapped position; without a mapped height 6 m tall and 1.9 m thick, with a round base in the water |
| floodlights of sports grounds | at the edge of a pitch; on a stadium with a track six masts outside the track, none on the lawn. That a ground is lit at 20:30 is a rule |
| signs | only those within 3 m of a wall or roof edge of the drawn building (3.8 m on models whose surface was sampled). Boards that stand free without a building or a brightness of their own are dark at night |
| shop fronts at night | a lit strip at street level only where several signs hang within 26 m of each other. Schools, parks and housing without signs stay dark |
| large station halls outside Hong Kong | `src/renderer/halls.py` picks railway stations over 8,000 m2 without an own model (45 halls, `halls.json`). By rule: bays of 12 to 18 m across the tracks with ribs 0.75 m high, skylights along the platforms where tracks are mapped inside (24 halls), gutter at the edge, weak light in the skylights at night. The real roofs differ |
| strong colours in the building table | mapped colours with a channel spread of 120 and more (about 320 buildings) are reduced to a spread of 84, so that lines stay the only saturated colour |
| areas for jumps and throws | mapped areas inside a stadium are lawn unless a hard surface or sand is mapped |
| colour of lit windows | per flat: about 62 % warm, 24 % neutral, 9 % cool, 5 % blue from a screen; per office tenant 24 % warm, 46 % neutral, 30 % cool; brightness varies too. The shares are assumptions. Models with a photo texture take the use from the building at the same place in the building table; where that has no use, a rule by height and seed decides |
| light from signs and shop fronts | from the position, size and mean colour of each sign on the pavement, for signs above 1.5 m2 also on the wall around it and, on the city sheets, on the opposite side of the street. The light starts from up to 14 points along the sign. The sum of all signs stays at the level of a street lamp (26 lux on the ground, 20 on walls) and its saturation is limited |
| unlit bright ground at night | bare light soil is darkened by up to 40 % so that it stays behind lit streets |
| lit roofs at night | pools of light around one to three points on part of the roofs above 15 m, by seed and brightness of the district |
| own lighting of landmarks | colour and level from the models (`e`); floor joints, fins, a gradient from the foot and the texture of the photo give them structure. Untextured parts, such as the crowns of CTF Finance Centre in Guangzhou and Ping An in Shenzhen, get only the joints, so their tops and set-backs stay visible as lit lines. Guia, Kun Iam and Penha in Macau (and models with `"storeys": false` in the index) have no floors and get an even light instead. `src/renderer/night.json` adds edge lines, lit openings and a weak wash for models without light of their own (Convention Centre, West Kowloon station); colours and levels there are estimates |
| water at night | no bed and no depth lines. Lights mirror at the water level along the line of sight and are drawn out over about 10, 32 and 88 m by waves, stronger than in nature at this angle. Seen from the south, water north of a shore shows no reflection of that shore. Mirrored are lights up to 195 m high (fading from 95 m). Every pond mirrors at its own level, in steps of 2 m, and only things above that level |
| lettering of signs | names from `signs.parquet` in plain Noto Sans CJK (`python3 src/renderer/signtext.py`, again after every run of signs.py); from 3 px of letter height on (they can be read from about 6 px), smaller signs and names over 14 characters are plain boards. LED screens show abstract colour |
| tunnel mouths | headwall, opening and wing walls where a mapped road or track changes from open to tunnel. Tracks use the level in the data. A road uses the level of the way outside if it has one; otherwise in a hillside (ground rises 5 m or more within 60 m) the lowest ground of the last 50 m, and in flat ground a ramp of 8 % down to 6 m. No mouth where less than 55 m of ramp lies before the first junction, where the tunnel is tagged at street level (`layer` 0 or more) or inside a building |
| slopes of embankments and cuttings | line flag 64: ground rises to the road, sides 1:1.2; flag 128 on motorways, trunk and primary roads: ground falls to the road, sides 1:1.5, upright in front of buildings and other roads. No cutting is deeper than 20 m: where the table goes further down, the road is drawn 20 m below the terrain model. Other road decks may lie up to 3 m below it (hillside roads) |
| slopes of railway embankments | on fill of 2 m and more the ground falls from the track bed at 1:1.5. Where a surface road (no bridge, no tunnel) lies inside the slope, the slope ends upright at the road edge (never less than 0.3 m wide); each cross-section also looks 3.75 and 7.5 m along the track, so that no green wedge remains where a road comes near. 14 places in the region are longer than 25 m, the longest at Tai Shui Hang and Shek Mun in Sha Tin. That a wall stands there is an assumption. This holds for roads of class 1 to 8. Until 27 December 2026, 23:27 UTC, it held only for class 1 to 5, so that a slope could cover side and service roads, nearly all of them inside track yards or under depot roofs. Drawn with the wider rule: harbour 264_176 and 266_180, Shenzhen extension 235_150 and 236_150, and the wall sections 2, 3, 5 and 1. All other tiles keep the narrower one: Shenzhen 1,792 m2 of covered road in 10 tiles, wall section 4 12,651 m2 in 37 tiles, Guangzhou 346 m2, Sha Tin 54 m2, Tuen Mun 58 m2, by calculation and before subtracting what roofs hide |
| width of a road deck at a join | runs over within 30 m to the edges of a bridge model if they differ by less than 4 m, and to the width of a narrower road that follows |
| trees beside roads | no trunk within the carriageway and 2 m beside it; crowns overhang motorways and trunk roads by 2 m at most; single mapped trees are removed only from motorway and trunk carriageways |
| trees beside long thin models | bridges, cable cars and quay cranes keep trees off only where a part of them is less than 15 m above the ground; around other models an oval of their extent stays free |
| default heights of small mapped points | one value per class |
| open ground | class and colour from the 10 m land cover and the satellite mosaic. Their borders are bent by up to about 12 m and frayed so that no cells show; greens are calmed and grass and soil get a texture with cells of at least 4 px. A border between grass and soil is therefore no closer than about 15 m to its true place |
| Hong Kong street layer (`hks_*`) | kerbs, pavements, lane marks, crossings, piers, railings and footbridges from the official sheets replace the generic roads below 2 m/px; elsewhere roads have the width of their class |
| colour of roads | asphalt grey below 0.7 m/px, changing to the class colour of the wall map above 2.4 m/px |
| buildings in front of an opened station | drawn as glass (outline, faint façade and roof) and cast no shadow; those under about 15 m are left out. The ground below them is plain paving. Large low buildings (footprint over 2,500 m2, lower than 25 m, or a hall lower than a fifth of its shorter side) stay as they are and only the opening is cut out of them |

Lines under construction and planned have their thin dashed trace (`ghost_uc`, `ghost_planned`) above ground too, at the height of the track; whatever lies lower does not hide it. It is left out where the line runs within 4 m and 3 m of height of an open track that is drawn in the picture. Open lines above ground have no trace: their real track is in the picture.

Ribbons in `lines`, `uc` and `planned` follow the mean of both tracks. Only where several lines share a corridor narrower than their ribbons are they set side by side, so there they are off the true track by up to some ribbon widths. `ghost` tubes always lie on the true track at true depth.

## Sources and licences
The renderer reads only files of the other modules; sources and attributions are listed in docs/buildings.md, ground.md, rail.md, stations.md, lumen.md, landmarks_gz.md, landmarks_hk.md and landmarks_sz.md. Rust crates: see `src/renderer/Cargo.toml`.
