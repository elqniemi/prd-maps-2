# Pearl River Delta rail map, version 2

Outputs (not in this repository)

- `prd-rail-map-with-planned-A0.pdf`: open, under construction and planned lines
- `prd-rail-map-open-and-construction-A0.pdf`: same layout without planned lines
- `prd-rail-map-with-planned-night-A0.pdf`, `prd-rail-map-open-and-construction-night-A0.pdf`: night palette
- `*-preview.png`: 150 dpi previews
- `network.json`: cleaned network (lines, sections with status, ordered stations, coordinates, position quality)

Rebuild, from `src/`. Python 3 with numpy, scipy, shapely, numba, highspy, rasterio, pyarrow, pillow, pypinyin; Node with playwright and Chromium; fonts Barlow Semi Condensed and Noto Sans CJK installed.

| step | command | result in `data/` |
|---|---|---|
| 1. corrections, first round | `python3 edit.py` | `lay_v1.json` + `edit_sz.py`, `edit_rest.py` -> `lay_e.json` |
| 2. spacing | `python3 solve_e.py` | `lay_s.json` |
| 3. corrections, second round | `python3 edit.py lay_s.json lay_e2.json edit_fix.py` | `lay_e2.json` |
| 4. exact directions | `python3 solve2.py lay_e2.json lay_s.json lay_f.json`, copy to `lay.json` | `lay.json` |
| 5. land, water, town cells | `python3 backdrop.py 3 .8 F`, copy `backdropF.pkl` to `backdrop.pkl` | `backdrop.pkl` |
| 6. drawing | `bash go.sh` and `OPENONLY=1 bash go.sh` | `map*.svg`, `map*.pdf` (day and night) |
| 7. network file | `python3 netjson.py` | `../network.json` |

`label_pins.json` holds the label positions of the last run and keeps them stable; delete it for a fresh placement.

Steps 1 to 5 are only needed after a change to the network; `lay.json` and `backdrop.pkl` are included.

- `net.py`: line list with names, colours, badges
- `palette.py`: day and night palettes; the drawing is the same for both
- `labels.py`: label and badge placement; `panels.py`: title, line index, legend
- `check.py`: structural checks of the layout; `netcheck.py`, `osmpos.py`: checks of the station data; `diffv1.py`: list of differences from version 1
- `crop.sh`, `tiles.sh`: enlarged views for inspection

Data: OpenStreetMap contributors (ODbL), Overture Maps Foundation.
