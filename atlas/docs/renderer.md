# Module renderer

`src/renderer` – crate `atlasr`, a CPU renderer in Rust for the map, the station cut-aways, the network layers and the night edition. No GPU, no external service.

## Method
- Oblique parallel projection of `src/common/proj.py` (heading 12°, elevation 55°, `ve` 1.0 by default). Page position does not depend on the window, so every window of the same camera fits every other one.
- One column-major rasteriser fills a visibility buffer (height + primitive id, `ss`×`ss` samples per pixel). The same rasteriser makes the sun shadow map and the plan buffer for sky visibility.
- Shading happens per sample afterwards. Day and night are shaded from the same visibility buffer, so both editions have identical geometry.
- The network layers (`lines`, `uc`, `planned`, `ghost`, `ghost_uc`, `ghost_planned`) are drawn against that buffer in the same pass and written as transparent PNG.
- Every random choice is hashed from positions or feature seeds, never from a tile or a row number. Tiles are independent and have no seams.

## Use
```
src/renderer/atlasr.sh render scene.json [--out file.png] [--threads 2] [--force] [--light day,night]
src/renderer/atlasr.sh project scene.json lon lat z      # page position in m, then PRDTM x y
python3 src/renderer/prep.py       # after every change of bld_*.npy: building ids for models and stations
python3 src/renderer/mkstyle.py    # after a palette change: writes style.json
python3 src/renderer/tests/test_renderer.py [map|wall|city|hills|inset]
```
Build: `cd src/renderer && cargo build --release -j2` (target directory `data/tmp_renderer/target`).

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
`python3 src/renderer/snapshot.py` copies all inputs to `data/tmp_renderer/snap` (about 3.7 GB; later runs copy only changed files). The proof scenes read from there. Do this before every render that takes longer than a few minutes: if another module writes a file during a run, neighbouring tiles see different data, or the run crashes on a half-written file. `bld_ids.npy` is refreshed in the same step.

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
| `look` | `light` ["day"], `night_exposure` 3.0, `exposure`, `contrast`, `saturation`, `ao`, `outline`, `haze`, `far_haze_m`, `facade`, `relief`, `water_relief`, `contour`, `tree_cell_px`, `albedo_mix`, `reflect`, `seed` |
| `cuts` | own openings: `poly` or `box`, bottom `z`; `keep` true makes a block diagram |
| `xray`, `meshes`, `background`, `transparent`, `near_m`, `far_m`, `studio` | transparency of buildings, extra meshes, sky colour, alpha output, clip distances for skylines, neutral floor for single models |
| `out` | `dir`, `prefix`, `grid`, `sparse`, `jpeg` quality (0 = PNG), `aux`, `aux_div`, `symbols`, `ribbon_mm` 2.4 |

## Heights
`dem_hk5.tif` first, `dem_30.tif` outside it with a blended edge. Models stand on `z0` where the index has it (`zref: "msl"` for bridges), otherwise on the ground below them. Station meshes stand on their `ground_ref`; a changed file time gives a warning.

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
| lit windows, street lamps, signs at night | share by class and seed around 20:30; lamps and signs from module lumen; lettering is shown as blocks |
| default heights of small mapped points | one value per class |

Ribbons in `lines`, `uc` and `planned` follow the mean of both tracks. Only where several lines share a corridor narrower than their ribbons are they set side by side, so there they are off the true track by up to some ribbon widths. `ghost` tubes always lie on the true track at true depth.

## Sources and licences
The renderer reads only files of the other modules; sources and attributions are listed in docs/buildings.md, ground.md, rail.md, stations.md, lumen.md, landmarks_gz.md, landmarks_hk.md and landmarks_sz.md. Rust crates: see `src/renderer/Cargo.toml`.
