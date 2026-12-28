# Sources and licences

## Conditions
- **Non-commercial use only.** Building heights and some footprints outside Hong Kong come from GlobalBuildingAtlas (TU Munich), licence CC BY-NC 4.0. This holds for `data/raw/buildings/blk/gba_*`, `data/raw/buildings_edge`, the tables `data/derived/bld_*` and every map, view and station plate that shows buildings outside Hong Kong. For commercial use this source has to be taken out and the buildings made again (docs/buildings.md). The schematic rail map in `metro-map` does not use it.
- **OpenStreetMap and most of Overture Maps: ODbL 1.0.** Name the source "© OpenStreetMap contributors" on every product. Databases made from the data and passed on stay under the ODbL. The tables `data/derived/bld_*` join data under ODbL with data under CC BY-NC; clear the rights before publishing these tables.
- **Hong Kong government data: free use, also commercial, if the source is named:** "Hong Kong map data from CSDI Portal (portal.csdi.gov.hk), © The Government of the HKSAR, Lands Department", and the departments in the table.
- **CC BY 4.0 data:** name the makers in the table.
- All finished sheets carry the credit lines. Their text is `CREDIT` in `src/carto/sheet.py`; keep it on copies and extracts.
- Fonts and the two Python packages in the archive have their own licences (last rows). `stock-*.otf` in `data/raw/stations/fonts` are extracts of Noto Sans CJK under the same licence; text in `data/raw/hktwin/packs/licenses/Noto.txt`.
- Packages that the set-up fetches (Python, Rust, Node) are not in the archive and keep their own licences.
- The programs and drawings of this project itself carry no licence so far.

## Data
Date = state of the data; "loaded" = day of the download where the source gives no date.

| data | used for | date | licence | folder |
|---|---|---|---|---|
| OpenStreetMap, planet extract 111.9-115.6 E, 21.4-24.4 N | roads, rail, land use, water, names, points | 20 Dec 2026 | ODbL 1.0, "© OpenStreetMap contributors" | `data/raw/osm`, parts in `ground`, `rail`, `stations`, `landmarks_*`, `lumen` |
| Overture Maps, release 2026-12-16.0: buildings, parts, infrastructure, segments, water, divisions | footprints, tags, bridges, coast, districts | 16 Dec 2026 | ODbL 1.0; East Asian Buildings footprints in it CC BY 4.0 (doi:10.5281/zenodo.8174931) | `data/raw/buildings`, `buildings_edge`, `landmarks_gz`, `landmarks_sz`, `terrain` |
| OpenStreetMap sea marks (`seamark:*`), cut from the extract above | buoys, beacons, harbour lights | 20 Dec 2026 | ODbL 1.0 | `data/derived/seamarks.parquet`, made by `src/lumen/seamarks.py` |
| Overture Maps places | shop names, signs | 16 Dec 2026 | CDLA-Permissive-2.0 | `data/raw/lumen`, `landmarks_gz` |
| GlobalBuildingAtlas LoD1, TU Munich (doi:10.14459/2025mp1782307) | building heights outside Hong Kong | 2025, loaded 25 Dec 2026 | **CC BY-NC 4.0, non-commercial** | in `data/raw/buildings/blk`, `buildings_edge` |
| Lands Department HKSAR: Building Outline (Public) | Hong Kong buildings | 21 Dec 2026 | DATA.GOV.HK / CSDI terms, attribution | `data/raw/landsd_building` |
| Lands Department: 3D Visualisation Map (models, facade photographs) | Hong Kong landmarks, city tiles, viaducts | loaded 25-26 and 28 Dec 2026 | as above, "Map data © Lands Department, HKSAR Government" | `data/raw/landmarks_hk/lsd3d`, `rail/lsd3d`, results in `data/models`; further sheets for the perspective views only (North Point 11-SE-2C, 7A, 7B, 7D; Sha Tin 7-SE-6C, 6D, 11A), loaded 28 Dec 2026 with `src/views/view_tiles.py`, results in `data/derived/views_models/hk_tile_*` with `index_views.json`, raw files not kept |
| Lands Department: 3D Indoor Map (MTR stations), 3D pedestrian indoor network | station cut-aways | loaded 25 Dec 2026 | as above | `data/raw/stations` |
| Lands Department: 5 m terrain model | shore, gaps | 2022 | as above | `data/raw/terrain/hk5` |
| Highways, Transport, Leisure and Cultural Services Departments HKSAR | streets, lamps, trees, markings | through the packs in `data/raw/hktwin`, loaded 25 Dec 2026 | DATA.GOV.HK terms, attribution | `data/raw/hktwin/packs` |
| Buildings Department HKSAR: signboards; Highways Department: lamp posts | signs, lamps | loaded 25 Dec 2026 | CSDI terms, attribution | `data/raw/lumen` |
| Project generated-hk-twin-game, https://github.com/elqniemi/generated-hk-twin-game | Hong Kong ground, streets, rail heights, wall tints | commit d29b506 | own data of the owner; its sources in `data/raw/hktwin/packs/docs/sources.md` | `data/raw/hktwin` |
| Copernicus DEM GLO-30 | ground outside Hong Kong | 2011-2015 | free; "© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA" | `data/raw/terrain/cop30_dsm.tif` |
| GEBCO grids 2024, 2025, 2026 | seabed | 2024-2026 | public domain, attribution | `data/raw/terrain/gebco*.npy` |
| ESA WorldCover v200 | land cover | 2021 | CC BY 4.0 | `data/raw/terrain/wc2021_10.tif` |
| Sentinel-2 quarterly cloudless mosaics | colour of the ground | Q4 2023, 2024, 2025 | "contains modified Copernicus Sentinel data" | result `albedo_10.tif` |
| Meta / WRI canopy height v2 | trees | mostly 2018-2020 | CC BY 4.0 | result `canopy_4.tif`, index `data/work/chm_tiles.parquet` |
| Global Mangrove Watch v4; GWL_FCS30D | mangrove; tidal flats | 2025; 2022 | CC BY 4.0 | result `landcover_10.tif` |
| VIIRS day/night band, Earth Observation Group, bucket globalnightlight | brightness of districts at night | monthly, Oct 2024 on (docs/lumen.md) | CC BY 4.0 | result `night_30.tif` |
| Civil Engineering and Development Department HKSAR: 2020 terrain survey by laser, 9 sample tiles | check of heights | 2020 | DATA.GOV.HK terms, attribution | not included |
| MTR open data, published heights of bridges and towers, line openings, storeys of stations, wall colours of older MTR stations | checks, single values | as cited | facts, cited in `docs` | `docs/*.md`, model index |
| Fonts: Noto Sans CJK, Noto Serif CJK, Barlow and the fonts in `data/raw/stations/fonts` | lettering | - | SIL Open Font License 1.1 | `data/raw/stations/fonts`, `metro-map/v2/src/fonts` |
| Python packages opencc-python-reimplemented and mapbox_earcut | names; surfaces | 0.1.7; 2.1.0 | Apache 2.0; ISC | `data/raw/lumen/py` |

Details, accuracy and known gaps: `docs/<module>.md`.
