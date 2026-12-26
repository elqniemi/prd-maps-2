# Sources

Date = state of the data; "loaded" = day of the download where the source gives no date.

| data | used for | date | licence | folder |
|---|---|---|---|---|
| OpenStreetMap, planet extract 111.9-115.6 E, 21.4-24.4 N | roads, rail, land use, water, names, points | 20 Dec 2026 | ODbL 1.0, "© OpenStreetMap contributors" | `data/raw/osm`, parts in `ground`, `rail`, `stations`, `landmarks_*`, `lumen` |
| Overture Maps, release 2026-12-16.0: buildings, parts, infrastructure, segments, water, divisions | footprints, tags, bridges, coast, districts | 16 Dec 2026 | ODbL 1.0; East Asian Buildings footprints in it CC BY 4.0 (doi:10.5281/zenodo.8174931) | `data/raw/buildings`, `buildings_edge`, `landmarks_gz`, `landmarks_sz`, `terrain` |
| Overture Maps places | shop names, signs | 16 Dec 2026 | CDLA-Permissive-2.0 | `data/raw/lumen`, `landmarks_gz` |
| GlobalBuildingAtlas LoD1, TU Munich (doi:10.14459/2025mp1782307) | building heights outside Hong Kong | 2025, loaded 25 Dec 2026 | **CC BY-NC 4.0, non-commercial** | in `data/raw/buildings/blk`, `buildings_edge` |
| Lands Department HKSAR: Building Outline (Public) | Hong Kong buildings | 21 Dec 2026 | DATA.GOV.HK / CSDI terms, attribution | `data/raw/landsd_building` |
| Lands Department: 3D Visualisation Map (models, facade photographs) | Hong Kong landmarks, city tiles, viaducts | loaded 25-26 Dec 2026 | as above, "Map data © Lands Department, HKSAR Government" | `data/raw/landmarks_hk/lsd3d`, `rail/lsd3d`, results in `data/models` |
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
| MTR open data, published heights of bridges and towers, line openings | checks, single values | as cited | facts, cited in `docs` | `docs/*.md`, model index |
| Fonts: Noto Sans CJK, Noto Serif CJK, Barlow and the fonts in `data/raw/stations/fonts` | lettering | - | SIL Open Font License 1.1 | `data/raw/stations/fonts`, `metro-map/v2/src/fonts` |
| OpenCC character tables | names | - | Apache 2.0 | `data/raw/lumen/py` |

Details, accuracy and known gaps: `docs/<module>.md`.
