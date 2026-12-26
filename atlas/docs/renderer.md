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
THREADS=4 src/renderer/run.sh proof_base proof_cut         # continue after a stop or a restart
src/renderer/atlasr.sh render scene.json [--out file.png] [--threads 2] [--force] [--light day,night]
src/renderer/atlasr.sh project scene.json lon lat z      # page position in m, then PRDTM x y
python3 src/renderer/prep.py       # after every change of bld_*.npy: building ids for models and stations
python3 src/renderer/mkstyle.py    # after a palette change: writes style.json
python3 src/renderer/tests/test_renderer.py [map|wall|city|hills|inset|cut|port|stack|bridge|stadium|wheel|harbour|portal|portal_wall|cutting|fill]
```
Build: `cd src/renderer && cargo build --release -j2` (target directory `data/tmp_renderer/target`). For long runs: `src/renderer/build_fast.sh OUT` (link-time optimisation, same pictures).

With `--out` one picture is written, plus `<name>_night.png` and `<name>_<layer>.png`. With `out.grid` the page grid is written:

| File | Content |
|---|---|
| `{prefix}_{col}_{row}.jpg` | day |
| `{prefix}n_{col}_{row}.jpg` | night |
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

### Frozen inputs
`python3 src/renderer/snapshot.py` copies all inputs to `data/tmp_renderer/snap` (later runs copy only changed files; station meshes and the Hong Kong and Macau models are hard links). The proof scenes read from there. Do this before every render that takes longer than a few minutes: if another module writes a file during a run, neighbouring tiles see different data, or the run crashes on a half-written file. `bld_ids.npy` is refreshed in the same step.

### Long runs
`src/renderer/run.sh` is the one start command. With `fresh` it takes the snapshot, prepares it (`atlasr bake`: rasters and models in the form in which they are read, about 5 GB in `snap/cache/bake`, the old one is removed first) and renders the scenes in order. Without `fresh` it goes on: the frozen inputs are not touched, finished tiles are skipped by their fingerprint. All state is on disk. `snap/COPIED` and `snap/READY` mark the finished steps, logs are `data/tmp_renderer/run_*.log`, the inputs of a run are listed in `run_inputs.txt` (also `snapshot.py --list`). A scene renders a rectangle of the page grid, or with `out.tiles` (a tiles.json) and `out.set` the listed tiles of named products. `grid.sh` starts a crashed render again, at most three times.

### Compositing
Base tiles are rendered once with `layers.stations=false`. Cut tiles come from a second scene with `layers.stations=true` and `out.sparse=true`, which writes only tiles touched by an opened station. Take the picture **and** its network layers from the cut folder where the tile exists there: ribbons and tunnels leave out the inside of an opening.

| Edition | Stack |
|---|---|
| L | base or cut, `lines`, `uc`, labels |
| L with planned lines | the same with `planned` under `lines` |
| R | base or cut, `ghost`, `ghost_uc`, labels |
| R0 | base, `ghost`, `ghost_uc`, labels |

Text, line badges and termini are not drawn here. `anchors.json` gives for each arrow the pixel position on the page grid, height, direction, line, status, next station and terminus. To test whether a label anchor is hidden, compare its height with `_z`.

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
| `look` | `light` ["day"], `night_exposure` 3.0, `exposure`, `contrast`, `saturation`, `ao`, `outline`, `haze`, `far_haze_m`, `facade`, `relief`, `water_relief`, `contour`, `tree_cell_px`, `albedo_mix`, `reflect`, `seed`; `adapt` 0 shades every sample, `ao_block` 0 looks for the horizon at every sample instead of every pixel, `geo_ss` decides sizes of drawn objects as if `ss` had that value (all three only for reference pictures) |
| `closed` | names of station meshes whose opening stays closed (none) |
| `cuts` | own openings: `poly` or `box`, bottom `z`; `keep` true makes a block diagram |
| `xray`, `meshes`, `background`, `transparent`, `near_m`, `far_m`, `studio` | transparency of buildings, extra meshes, sky colour, alpha output, clip distances for skylines, neutral floor for single models |
| `out` | `dir`, `prefix`, `grid`, `sparse`, `jpeg` quality (0 = PNG), `aux`, `aux_div`, `symbols`, `ribbon_mm` 2.4 |

## Heights
`dem_hk5.tif` first, `dem_10.tif` outside it with a blended edge (`data.dem`, missing files are skipped). Models stand on `z0` where the index has it (`zref: "msl"` for bridges), otherwise on the ground below them. Station meshes are fitted from the ground file named in their `ground_ref` to the ground that is drawn; a changed file time gives a warning. Depth contours are drawn only where `dem_q_30.tif` says 4 (seabed detail there is about 460 m) and at intervals of 5 m or more.

## Speed and quality checks
- `python3 src/renderer/bench.py only BIN NAME [city|wall|cut]` renders the reference tiles, `bench.py gate TRUTH OLD NEW` compares two versions with converged pictures (6x6 or 8x8 samples, `adapt` 0, `ao_block` 0, `geo_ss` 2).
- Rule: in each class (whole tile, edges, smooth areas) the RMSE of the new version must not be larger. The 99.9th percentile must not be larger either; one grey level more is accepted only if the RMSE of that class is not larger and the percentile pooled over all tiles of the same scale is not larger. The mean colour of any 256 px region may move by at most 0.1 more than in the old version. No 2x2 pattern.
- If a version also changes what is drawn, each version is measured against its own converged pictures: `bench.py gate TRUTH OLD NEW TRUTH_NEW`.
- The converged pictures were checked against the old renderer with sky visibility for every sample (city and hills, 0.4 and 1.6 m/px, day and night): mean colour equal within 0.1 grey level.
- `python3 src/renderer/scale.py BIN 1 4` measures threads, `python3 src/renderer/budget.py BIN` samples tiles over every page grid and prints CPU hours per product.

## What is measured and what is drawn in
Positions, outlines, heights, tracks, station levels and named landmarks come from the other modules and keep their `q` there. The following is added by this renderer to make mapped things look built. None of it is survey data:

| Drawn in | Rule |
|---|---|
| windows, balconies, air conditioners, façade rhythm, shop fronts | from building class, material tag, height and seed |
| rooftop plant, water tanks, stair heads | from class and roof size; helipads only where mapped |
| building sites | shell up to min(35 % of the final height, 42 m), hoarding and crane; only for buildings tagged as under construction |
| road vehicles, lane marks, crossings | on mapped roads; crossings only where mapped |
| trains and trams | on mapped tracks; car numbers and sizes from general knowledge, not from a timetable |
| viaduct piers, masts, parapets | fixed spacing along mapped viaducts (piers 32 m, masts 50 m) |
| containers, ship positions, wakes, crane direction | inside mapped yards, along mapped ferry routes, at mapped berths and cranes |
| pitch and court lines | regulation size, placed by mapped sport, surface and shape |
| street trees | mapped trees and tree rows, otherwise tree cover raster |
| lit windows, street lamps, signs at night | share by class and seed around 20:30; lamps and signs from module lumen |
| lettering of signs | names from `signs.parquet` in plain Noto Sans CJK (`python3 src/renderer/signtext.py`, again after every run of signs.py); from 6 px of letter height on, smaller signs and names over 14 characters are plain boards. LED screens show abstract colour |
| tunnel mouths | headwall, opening and wing walls where a mapped road or track changes from open to tunnel. Tracks use the level in the data. A road uses the level of the way outside if it has one; otherwise in a hillside (ground rises 5 m or more within 60 m) the lowest ground of the last 50 m, and in flat ground a ramp of 8 % down to 6 m. No mouth where less than 55 m of ramp lies before the first junction, where the tunnel is tagged at street level (`layer` 0 or more) or inside a building |
| slopes of embankments and cuttings | line flag 64: ground rises to the road, sides 1:1.2; flag 128 on motorways, trunk and primary roads: ground falls to the road, sides 1:1.5, upright in front of buildings and other roads. No cutting is deeper than 20 m: where the table goes further down, the road is drawn 20 m below the terrain model. Other road decks may lie up to 3 m below it (hillside roads) |
| width of a road deck at a join | runs over within 30 m to the edges of a bridge model if they differ by less than 4 m, and to the width of a narrower road that follows |
| trees beside roads | no trunk within the carriageway and 2 m beside it; crowns overhang motorways and trunk roads by 2 m at most; single mapped trees are removed only from motorway and trunk carriageways |
| default heights of small mapped points | one value per class |

Ribbons in `lines`, `uc` and `planned` follow the mean of both tracks. Only where several lines share a corridor narrower than their ribbons are they set side by side, so there they are off the true track by up to some ribbon widths. `ghost` tubes always lie on the true track at true depth.

## Sources and licences
The renderer reads only files of the other modules; sources and attributions are listed in docs/buildings.md, ground.md, rail.md, stations.md, lumen.md, landmarks_gz.md, landmarks_hk.md and landmarks_sz.md. Rust crates: see `src/renderer/Cargo.toml`.
