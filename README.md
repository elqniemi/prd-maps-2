# Pearl River Delta maps

Code for two maps of the Pearl River Delta (Hong Kong, Macau, Shenzhen, Guangzhou, Foshan, Dongguan, Zhuhai and neighbours):

- **`metro-map/`**: a schematic A0 map of every metro, train and tram line, with and without planned lines, in a day and a night edition.
- **`atlas/`**: a true-scale 3D atlas of the whole region: terrain, seabed, buildings, landmarks, real track alignments and cut-open stations, by day and at night. It also makes single 3D station plates and city views.

Work in progress. Finished maps, renders, 3D models and downloaded data are not in this repository.

## Atlas

| folder in `atlas/src` | task |
|---|---|
| `terrain` | ground heights, seabed, land cover, tree heights, ground colours |
| `ground` | roads, bridges, parks, street furniture, station entrances |
| `buildings` | footprints, heights, roofs and colours of all buildings |
| `rail` | track alignments with heights, stations, line status |
| `landmarks_hk`, `landmarks_sz`, `landmarks_gz` | landmark models (Hong Kong and Macau; Shenzhen, Dongguan and Huizhou; Guangzhou and the west) |
| `stations` | station interiors, cut-aways and station plates; `stnrt` is their path tracer (Rust) |
| `renderer` | `atlasr`, the map renderer (Rust), day and night from one pass |
| `lumen` | `lumen`, the path tracer for city views (Rust): signs, lamps, glass, water |
| `views` | cameras and street-level detail for the city views |
| `carto` | labels, sheets, panels, web viewer |
| `common` | projection and camera, queue for heavy jobs |

`atlas/docs/design-spec.md` describes coordinates, camera, data formats and products. The other files in `atlas/docs` cover one module each: sources, method, accuracy and known weaknesses.

## Metro map

See `metro-map/README.md`. `network.json` is the cleaned network with lines, sections, status and stations. `v1/` holds the scripts that read OpenStreetMap and made the first version. These inputs are too large for the repository: `names.json`, `ext.json`, `points.json`, `ras.npz`, `cells.npz`, `backdrop.pkl` and the Overture `division_area` file, and also the Barlow Condensed and Barlow Semi Condensed fonts.

## Running it

- Python 3.13 with numpy, scipy, shapely, pyproj, rasterio, pyarrow, duckdb, osmium, numba, scikit-learn, pillow, skia-python, pymupdf; Rust (stable); Node with Playwright for the metro map PDFs.
- The scripts expect fixed folders: link `atlas` to `/home/user/prd-atlas` and `metro-map` to `/home/user/metro-map/v2/src`. Temporary files go to `/tmp/prd`.
- Raw data goes to `data/raw/<module>`, results to `data/derived` and `out`. The order is terrain, ground and buildings, rail, landmarks, stations, then rendering. A full build downloads many gigabytes and has not been tested from a fresh clone.
- `atlasr` and `lumen` use AVX2, parts also AVX-512.

## Data sources

- © OpenStreetMap contributors (ODbL); Overture Maps Foundation. `network.json` and the files in `metro-map/data` are derived from OpenStreetMap and are under the ODbL.
- Hong Kong map data from CSDI Portal (portal.csdi.gov.hk) and DATA.GOV.HK, © The Government of the HKSAR (Lands Department, Highways Department, Transport Department, LCSD, CEDD)
- Hong Kong ground, streets and wall colours: [generated-hk-twin-game](https://github.com/elqniemi/generated-hk-twin-game)
- Copernicus GLO-30 elevation; contains modified Copernicus Sentinel data 2023–2025
- GEBCO 2025 seabed
- ESA WorldCover 2021, Meta/WRI canopy height, Global Mangrove Watch, GWL_FCS30D (CC BY 4.0)
- GlobalBuildingAtlas building heights (CC BY-NC 4.0: non-commercial use only)
