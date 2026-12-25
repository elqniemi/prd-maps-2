# Module lumen – perspective views by path tracing, and the night light data

Code `src/lumen`, working data `data/tmp_lumen` (scenes, tiles, build; can be deleted), raw data `data/raw/lumen`.

## Commands
| step | command |
|---|---|
| build the tracer | `cd src/lumen/lumen && cargo build --release` |
| scene | `python3 src/lumen/build_scene.py <views.json> <name> <out dir> [--w 1600] [--if-stale]` 1–3 min; about 1 GB private memory plus mapped files (2.3 GB resident at most); run it as `SLOT_MEM=2400 src/common/slot.sh python3 …` |
| preview | `src/lumen/view.sh <name> preview [day\|night\|both]` 960 px, denoised |
| image | `src/lumen/view.sh <name> day\|night\|both [spp day] [spp night] [output prefix]` resumable, through `src/common/slot.sh`; `LT` threads, `LW` width |
| light data | `night30.py`, `region30.py`, `fetch_places.py`, `osm_poi.py`, `lights.py`, `signs.py` (usage in the head of each file) |

Memory of the tracer: 0.15–0.6 GB (5.5 million triangles, 7680 px), `resolve` 0.5 GB at 7680 px. It stops itself above `LUMEN_MEM` MB of private memory (default 2900); finished tiles are kept.
Exposure is automatic from the logarithmic mean; `--ev` of `resolve` multiplies it.

The scene directory carries a stamp of the view, the builder, the DEM, land cover, buildings, lines, lights, signs and landmark indexes. `--if-stale` rebuilds only when one
of them changed; the tracer deletes old tiles by itself when the stamp of the scene differs.
`lights.py` and `signs.py` refer to the building items: run them again after a rebuild of the buildings.

### Keys of a view
`lon lat` camera, `h` above ground or `z` above sea level, `look` [lon, lat, z], `level` 1 = horizontal axis with `cy` as height of the horizon (fraction of the image),
`hfov` degrees, `aspect`, `range` m, `sun` [azimuth, elevation], `wet` 0–1, `wind` m/s (1.3; 3 gives a broken surface without long reflections), `vis_day` and `vis` (m, day and night), `clouds`, `clouds_night` 0–1, `signs` `lights` `traffic` `ac` `neartrees`
`clear` (radii in m), `ground` [[m per px, px, centre ahead in m]…], `terrain` [[half size, cell, canopy 0/1]…], `trees` [[from, to, spacing]…], `hide` [[lon, lat, radius]…], `boats`, `boats_at`
[[lon, lat, bearing, ferry|barge]…], `rail` 0/1, `people` (radius m), `crowd` (factor), `kerb` (radius m), `clutter` (radius of roof parts, m).

## Night light data (data/derived)
Unit of radiance: 1.0 = 60 cd/m², a normally lit office window. Lamp power in lumen; intensity = power/π/60 for a cut-off lamp.
- `night_30.tif` f4, nW cm⁻² sr⁻¹: mean of five cloud-free monthly composites (Oct 2024 – Feb 2025).
- `lights.npy` 4,464,579 lamps: x y z (lamp head, m above sea level), r g b (linear, luminance 1), power, kind, dirx diry, q. `lights_tiles.npy` = (start, count) per 2 km tile.
  kinds: 0 street, 2 pitch, 3 airport, 4 port, 6 beacon, 9 rail platform.
  q 0: 144,873 official lamp posts of Hong Kong. q 1: mapped lamps. q 2: spacing rule along real roads, calibrated on `night_30.tif`.
- `signs.npy` 132,807 signs with centre, normal, size, kind (0 fascia or light box, 1 vertical blade, 2 neon, 3 LED screen, 4 rooftop letters), colours, light, text id, building, q; text in `signs.parquet`.
  flags: 1 projecting and two-sided, 2 vertical text, 4 position from the official signboard database, 8 free letters, 16 LED.
- `region_30.tif` 0 mainland, 1 Hong Kong, 2 Macau.

### Street level (`street.py`, `hks.py`)
- Hong Kong, surveyed (layers `hks_*` and `pt_*`, docs/ground.md): shape and finish of pavements, lane paint with its dash rhythm, road symbols and lettering, kerb lines, railings, barriers, planters, walls,
  street-name plates with their names, street trees with measured height and crown, traffic signals, bus stops, station exits.
- Mainland and Macau, and Hong Kong roads without survey: mapped centre lines; kerbs, lane lines and railings by rule (q 3).
- Rule everywhere (q 3): people, vehicles, small roof parts.

### What is real and what is a rule
- Names, places and the walls they stand on are real. Position on the wall, size, colour and type of a sign are rules by trade and region (q 2); in Hong Kong 19,039 panels use the
  official position and size (q 1). Plain lettering, no logos. LED screens show abstract colour fields only.
- 15 rooftop and waterfront signs around Victoria Harbour (`src` harbour) come from the list of harbour signs in the user's own Hong Kong project (docs/hktwin.md): host building, side, size, name; plain lettering. q 2 documented, q 3 inferred.
- Colour temperature of mainland and Hong Kong street lamps is not published per lamp: rule by road class (q 2).
- Which window is lit, rooms, curtains, air conditioners, laundry, vehicles, positions of vessels and roof plant are generated (q 3).
- Façade lighting of landmarks belongs to the landmark modules (field `e` of the meshes, sources in their documents).

## Tracer
Rust, one binary. BVH8 with AVX2 for triangles, oriented boxes and instanced meshes. Paths of up to four segments.
- **Many lights**: light tree over lamps, signs and emissive triangles, importance with orientation and glossy lobe, resampling of four candidates per hit. Signs seen in glossy surfaces come from
  the reflected ray itself, so letters are readable in glass and wet asphalt.
- **Façades** are evaluated analytically at the hit: reveals, frames, balconies, shop fronts, curtain walls; behind each pane a room with walls, ceiling lamps, furniture and blinds in true
  perspective. Fresnel for a pane with two faces.
- **Water**: 36 wave trains, unresolved slopes go into roughness, Fresnel n = 1.333, absorption and scattering of turbid coastal water, bed in shallows from the DEM.
- **Sky**: single scattering of air, haze and ozone; marched cumulus by day; clear dusk at night with glow near the horizon.
- **Haze** along every camera and long reflected path (exponential in height); light of single lamps in the haze is not traced.
- **Denoiser** à-trous on light without albedo, separate for diffuse and glossy, guided by normal, depth, albedo and variance; emission (signs, windows, sky) is never filtered.
- Lamps smaller than a pixel are drawn from their own visibility test with the correct energy. Weak glare of four lobes, automatic exposure, tone curve half on luminance.

## Sources and licences
- VIIRS day/night band monthly composites, Earth Observation Group, public bucket `globalnightlight` (Light Every Night, World Bank): CC BY 4.0 according to the AWS open data registry.
- © OpenStreetMap contributors, ODbL 1.0: names, lit ways, pitches, ports, runways, lamps.
- Overture Maps places and divisions, release 2026-12-16: places CDLA-Permissive-2.0, divisions ODbL.
- Buildings Department HKSAR, signboard dataset, and Highways Department HKSAR, lamp post dataset, both through the CSDI portal: terms of data.gov.hk / CSDI, attribution required.
- Lettering: Noto Sans CJK and Noto Serif CJK, SIL OFL 1.1. Character conversion: OpenCC, Apache 2.0.
- Light levels: Highways Department says about 95 % of road lamps are LED (March 2025); Futian show on 43 buildings only on Friday, Saturday and holidays (sz.gov.cn, post_10423574), so views show steady lighting.

- Harbour signs, façade and weathering ideas: the user's own project `generated-hk-twin-game` (docs/hktwin.md); no artwork taken over.
- Hong Kong street survey: Highways Department, Transport Department, Lands Department, Leisure and Cultural Services Department (HKSAR), as processed in docs/ground.md.

## Hosts that were not reachable
`plis.hyd.gov.hk`, `www.hyd.gov.hk` (lamp post CSV; same official dataset taken from `portal.csdi.gov.hk`), `api.csdi.gov.hk`.
