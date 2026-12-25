# Module carto

Names, sheets, frames, A0 panels and the offline viewer. Code: `src/carto`. Finished products: `out/final`, `out/viewer`. Working files: `data/tmp_carto`.

## Steps
```
src/carto/setup.sh                                   # drawing library into data/tmp_carto, once
SLOT_SHORT=1 SLOT_MEM=1500 src/common/slot.sh python3 src/carto/gather.py      # all names → data/derived/carto_*; after a change of OSM extract, rail.json or models
src/carto/run.sh sheet.py info                       # sheets, windows, sizes
src/carto/run.sh sheet.py tiles                      # tile lists for the renderer → src/carto/products/tiles.json
src/carto/run.sh sheet.py place NAME                 # labels of a sheet → data/tmp_carto/sheets/NAME/labels.jsonl
src/carto/run.sh sheet.py panel NAME MODE NIGHT PLANNED B3|all
src/carto/run.sh sheet.py whole|overlay|png NAME MODE NIGHT PLANNED ;  sheet.py jpg NAME MODE NIGHT PLANNED WIDTH
src/carto/make.sh sheet NAME [panels] | make.sh viewer
```
NIGHT and PLANNED are 0 or 1.

| MODE | picture | network |
|---|---|---|
| L | cut-aways | ribbons |
| L0 | without cut-aways | ribbons |
| R | cut-aways | no ribbons, tunnels as faint tubes, direction tags |
| R0 | without cut-aways | like R |

## Files
| file | content |
|---|---|
| `products/sheets.json` | sheets: title, scale, paper, number of panels, centre of the window (page km), margins |
| `products/layers.json` | folders of the rendered grids; `far` = coarser grid used where a tile is missing |
| `products/tiles.json` | tiles to render, one common origin u0 −157286.4, v0 104857.6 |
| `gather.py` | collects names from OSM, Overture, rail.json, landmark models and the metro map |
| `place.py` | placement; writes the display list |
| `draw.py`, `text.py` | draws the display list with skia; fonts, colours for day and night |
| `tiles.py` | reads the page grid, stacks network layers, fades the 1.6 m/px grid into the 3.2 m/px grid over 160 px |
| `sheet.py` | frame, title, scale bar, north arrow, attribution, panels |
| `viewer/` | pyramid builder and viewer (plain JavaScript, no libraries) |

## Placement
One placement serves all modes and both lights; every label carries the modes it belongs to. Labels are placed one after the other by priority on an occupancy grid (0.3 mm): cut-aways and markers block, ribbons cost,
other labels block. Order: large landmarks' roofs, exits and platforms (to 1:10,000), cities, stations, direction tags (to 1:50,000), then all other names by rank. A name whose place is hidden by a building or hill (height map `_z` of
the renderer) is left out; exits behind buildings are drawn dimmed. A building drawn as glass while stations are open has a lighter name at its foot in L and R and its usual name at the roof in L0 and R0; names of removed buildings are left out in L and R. Labels that exist only with or only without openings do not block each other. Sizes in mm and lowest rank per scale are in table `KIND`.
Exits: street-level exits of `data/stations/<slug>.json`, otherwise the mapped entrance. Platform numbers lie on the platform edges of the same file, up to two per edge. In R the tags follow the arrows of the cut picture, in R0 those of the
uncut picture. After placement the program counts names, boxes and lines that lie over a shown opening (`over openings`, should be empty; numbers and tag lines are exempt).
The result does not depend on chance: same input, same labels.

Display list: one JSON object per line, `{k kind, m modes (L 1, L0 2, R 4, R0 8), pl (1 only with planned lines, 2 only without), id, r rank, b box, p primitives}`, unit mm on the page, y down.
Primitives: `t` text, `g` text along a line, `r` rectangle, `c` circle, `l` line, `p` polygon. Colours are names from `text.py` or hex values.

## Names
Traditional characters in Hong Kong and Macau, simplified on the mainland, as mapped. English only where a source has it; nothing is translated or transcribed here, so many mainland streets and buildings carry Chinese only.

## Sheets
Sheet picture = whole pixels of the grid. Panels: A0 trim, 10 mm paper around it, 3 mm bleed, crop marks and panel number (row letter, column number) outside the trim. Neighbouring panels are cut from the same pixels and vectors.
Wall map: tiles more than 11 km from every line and station are rendered at 3.2 instead of 1.6 m/px. Overview is 1:110,000 because the network does not fit on 4A0 at 1:100,000.
Missing tiles are filled with a flat colour. `shenzhen-xl` (6×3) is `shenzhen` (6×2) with one more row in the north; both use the same tiles.

## Viewer
Open `out/viewer/index.html`, no server and no network needed. Tiles 512 px webp, level 0 = 0.4 m/px, each level twice as coarse; coarser levels come from the finer one where nothing was rendered. Names are placed separately for each level and
drawn as text at screen size; levels 2 and 3 are placed in blocks of 40 and 80 km, only where there are pictures, coarse levels carry fewer kinds of names (table `SCR` in `place.py`). Switches: day/night, lines/real city, cut-aways, planned, labels. Click on a station: its plate from `out/stations`, or its lines and termini if there is no plate. Search: stations, places, landmarks.
Keys: arrows, + and −, / for search, Esc. The address keeps position and switches. `VIEWER_Q` sets picture quality, `VIEWER_OUT` another folder.

## Sources
Listed on every sheet and in the viewer (`CREDIT` in `sheet.py`); details in the docs of the modules. GlobalBuildingAtlas is CC BY-NC 4.0: products that show it are for non-commercial use.
Fonts: Noto Sans CJK (SIL Open Font License 1.1). Drawing library: skia-python (BSD).
