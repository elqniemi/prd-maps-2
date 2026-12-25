# PRD Atlas – ultra-detailed oblique 3D poster map of the Pearl River Delta
Goal: a printable wall map (ISO 4A0 landscape, 2378×1682 mm; also an A0 edition) of the whole delta seen from a
slightly isometric camera: true geography, EVERY building (6.8 M footprints) extruded, real terrain + bathymetry, trees, roads,
landmark towers modelled like the real ones, and the rail network as the hero: true track alignments, true stations, and 3D
cut-away stations with platforms at their right position and depth. Two versions: with planned lines / without.
The separate schematic metro map (/home/user/metro-map) must never be modified by atlas work.

## Ground rules
- Real data only. Never invent geometry, names, heights or levels and present them as real. Where something is estimated, keep a `q`
  quality field (0 surveyed/official, 1 OSM/mapped, 2 estimated by rule, 3 placeholder) and list it in your report.
- NO caveat notes on the artwork. Only a small attribution line. Caveats go in docs/<module>.md.
- Code: src/<module>/, no absolute machine-specific magic beyond A=/home/user/prd-atlas; short README in docs/<module>.md with sources + licences.

## Coordinates ("PRDTM")
+proj=tmerc +lat_0=22.9 +lon_0=113.7 +k=1 +x_0=0 +y_0=0 +datum=WGS84 +units=m    x=E, y=N, z=m above mean sea level (HKPD ≈ msl-1.23: convert).
Data extent (all layers): x −150000…135000, y −120000…120000 (≈ lon 112.25–115.02, lat 21.82–23.98).
src/common/proj.py is the only implementation: ll2xy, xy2ll, and the camera.
Camera (oblique parallel projection): heading h (deg clockwise from N, page-up direction), elevation φ (90 = plan).
  r = ( cos h, −sin h), f = (sin h, cos h);  u = p·r ;  v = (p·f)·sin φ + z·ve·cos φ ;  page_mm = ((u−u0)/S, (v−v0)/S)  (S = metres per mm).
Default region sheet: h=12, φ=55, S=100 (1:100 000 across), terrain ve=1.6, building ve=1.6. Sun azimuth 232°, altitude 42°. All must stay configurable.
A pixel sees the surface point nearest the camera; camera looks toward f (NNE), so SSW faces of buildings are visible.

## Derived data contract (data/derived/)
Rasters: tiled, compressed GeoTIFF in PRDTM (WKT in file), nodata documented:
- dem_30.tif  f32  bare-earth land + bathymetry seamless (sea negative)      - dem_hk5.tif etc. finer pieces when available
- landcover_10.tif u8: 0 nodata 1 water 2 tree 3 shrub/grass 4 crop/paddy 5 fishpond/aquaculture 6 built 7 bare/sand 8 mangrove/wetland 9 tidal flat
- canopy_4.tif u8 canopy height (m)            - albedo_10.tif u8 RGB cloud-free natural colour
Vectors, renderer-ready, little-endian .npy (np.save), memory-mappable:
- buildings: bld_items.npy structured [('x0','f4'),('y0','f4'),('x1','f4'),('y1','f4'),('ring0','u4'),('nring','u2'),('h','f4'),('h0','f4'),
   ('roof','u1'),('roofh','f4'),('cls','u1'),('fr','u1'),('fg','u1'),('fb','u1'),('rr','u1'),('rg','u1'),('rb','u1'),('seed','u4'),('lm','u2'),('q','u1')]
   bld_rings.npy u4 [M,2] (vert start, count; first ring outer, open rings), bld_verts.npy f4 [K,2] PRDTM. Items sorted by 2 km tile (row-major from SW),
   bld_tiles.npy i8 [NY,NX,2] (start,count). h = top above ground, h0 = underside above ground (parts/podiums), roof 0 flat 1 gable 2 hip 3 pyramid 4 dome,
   cls 0 generic 1 residential tower 2 slab/estate 3 village house 4 office 5 commercial 6 industrial 7 civic/edu 8 station 9 airport 10 stadium 11 temple;
   lm = landmark id (≠0 → skipped by the renderer when that landmark mesh is loaded). fr=fg=fb=0 → renderer picks procedural colour.
- areas: ar_items/ar_rings/ar_verts same idea: cls u1 (park, golf, pitch, track, pool, parking, plaza, pier, reclaimed/beach, runway, taxiway, apron, quarry, cemetery, container yard, solar, fishpond, river/lake, sea …) enumerated in docs/ground.md
- lines: ln_items (cls u1, width f4, layer i1, flags u1 [1 bridge, 2 tunnel], v0 u4, nv u4), ln_verts f4 [K,3] x,y,z (z = absolute deck height for bridges, NaN = drape)
Rail: rail.json (see docs/rail.md) – lines, true track polylines with z, structure (tunnel/viaduct/surface/bridge), status O/U/P, colours; stations.
Landmarks: data/models/<slug>.npz: v f4[N,3] local metres (x E, y N, z up from ground), f u4[M,3] CCW outward, c u1[M,3] rgb, m u1[M] material
  (0 matte 1 glass 2 metal 3 light/emissive 4 water 5 foliage) + entry in data/models/index.json {slug,id,zh,en,lon,lat,rot,height_m,replaces:[overture ids],q,sources}.
Stations: data/stations/<slug>.json + meshes, see docs/stations.md.


# SPEC v2 (2026-12-25) – new user direction. Where it differs from the text above, v2 wins.
## 1. One continuous picture at true scale, much larger
Same camera for the whole atlas: h=12, φ=55, sun as before. Vertical exaggeration is **1.0 for terrain, buildings and stations** in all v2 map
products (true proportions); only the small A0 overview may use 1.6. Pyramid of resolutions, each a 2× of the next, one common page origin:
| product | extent | print scale | m per px | print |
|---|---|---|---|---|
| Overview | whole region | 1:100 000 | 6.4 (and 12.8) | 4A0 / A0 |
| **Wall map** | whole region | **1:20 000** | **1.6** | ≈10.8 × 7.4 m at 317 dpi, delivered as numbered A0 panels that join exactly |
| **City sheets** | dense cores (HK harbour, HK new towns with stations, Shenzhen, Guangzhou, Foshan, Dongguan, Macau–Zhuhai) | **1:5 000** | **0.4** | single large sheets / A0 panels |
| Station plates | every station | 1:500–1:1 000 | own | one image + PDF per station |
| Views | neighbourhoods | perspective | – | ≥ 7680 px wide |
Stations are drawn at their TRUE size and position inside the map. Never enlarged, never moved to a side panel (the old side-panel idea is dropped).
Everything is also packed as a zoomable viewer with switchable layers. Extents may be cut if measured time or disk demands it; then report it, never silently.
## 2. Layers and modes (render base once, composite variants)
- `base`: terrain, water, buildings, trees, roads and the REAL above-ground railway as a built object (viaducts with piers, decks, ballast, rails, station
  roofs, trains in their livery colour). No map symbols.
- `cut`: cut-away openings with stations (RGBA + replaces base where opaque). `lines`: bold coloured network ribbons, true alignment, side by side in shared
  corridors, underground parts drawn as today (visible through the ground), station markers. `ghost`: only for the real mode: underground tunnels as subtle
  translucent tubes at true depth + direction arrows leaving stations with line badge and next terminus. `planned`: planned lines/stations. `labels_*` per mode.
- **Mode L "lines"** = base+cut+lines+labels, with planned / without planned. Also without cut.
- **Mode R "real city"** = base+cut+ghost+labels: stations drawn, line directions at stations, above-ground lines as their real stylised structures, no ribbons.
- **Mode R0** = mode R without cut-aways.
Planned lines appear only in the "with planned" editions, clearly dashed/ghosted; under construction differs from open.
## 3. Cut-aways integrated in the map
Ground is opened over the station footprint + ~15 m; the side towards the camera (SSW) is cut down along the view ray so that every platform is visible; back and side
walls show soil/rock strata and the retaining wall; tunnels leave through the walls and fade out. The road, pavement and terrain edge has a clean cut lip with thickness.
Buildings that would hide the opening: foundation-cut and drawn as clear glass with crisp edges, never deleted. Neighbouring openings merge. Upper slabs are peeled back
(cut edge drawn) so lower levels are visible. Mesh interface: `data/stations/mesh/<slug>.npz` (v PRDTM offset + msl z, f, c, m, part id), `<slug>_cut.json`
Detail wanted: slabs, columns, platform screen doors with real door count, tactile strips, platform signs in line colour, benches, escalators with steps, lifts, stairs, gates,
service counters, shops, plant rooms, exits with canopies and exit letters, trains with real car count, doors, windows and pantographs, rails, sleepers, third rail/catenary,
tunnel lining rings, light fixtures and people for scale. Positions/levels from data; furnishing is schematic dressing that follows the real footprint.
Stations without surveyed interiors (outside Hong Kong): real footprint/entrances/platforms where mapped, depth from sources or rule, q recorded, and
deliberately plainer drawing. Never invent halls or passages.
## 4. Look
No notes, captions explaining the map, slogans, decorative eyebrow text, tracked capitals, monospace, 01/02 numbering, fake stamps, generic gradients or cream-serif-rust
"vintage" styling. Text on artwork = title, names, exits, platforms, depths (m), scale bar, attribution line. Type: one humanist sans family for Latin + matching Noto Sans/Serif CJK HK/SC
(traditional in HK/Macau, simplified on the mainland). Colour comes from the subject: line colours are the only saturated colours.
## 5. Machine
Final renders need the machine: heavy jobs go through `src/common/slot.sh <cmd>` (max 2 at once, waits for a free slot). Disk target: whole project ≤ 45 GB; raw downloads that are fully

# SPEC v3 – night editions (2026-12-25)
Every map mode (L with/without planned, L without cut, R, R0), the station plates and the perspective views also get a NIGHT edition. Day stays first in the render queue.
## Two renderers
- **atlasr** (map, parallel camera, billions of px): day and night shaded from the SAME visibility pass in one run (`--light day,night`), so pixels match exactly between editions
  and labels/lines can be reused. Night here = analytic/baked light (light grid or tiled light lists), no per-pixel path tracing.
- **lumen** (src/lumen, new; path tracer for perspective views day+night and hero crops): true light transport: emissive surfaces with light sampling, GGX glass/metal/wet asphalt,
  dielectric refraction through glass façades and water (Fresnel, absorption, wave normals), long broken reflections in the harbour, haze scattering/glow, tone mapping, denoiser.
- stnrt (stations) shares light definitions; stations glow from inside.
## Light data contract (data/derived/)
- Mesh npz, optional: `e` f2[M,3] = linear night emission rgb (relative radiance, 1 = office window at night) per face; index entry may add "night": {mode:"static"|"show", palette, description, sources, q}.
- `lights.npy` structured [x,y,z f4, r,g,b f4 (linear), power f4, kind u1, dirx,diry f4, q u1]: kind 0 street lamp 1 floodlight 2 pitch 3 airport 4 port 5 bridge 6 aviation beacon 7 vehicle 8 vessel 9 rail signal/station
- `signs.npy`+`signs.parquet`: signboards as quads: anchor xyz, normal, width, height, kind (0 shopfront lightbox 1 vertical blade 2 neon 3 LED screen 4 rooftop letters 5 metro/exit), text zh/en, colour, q.
  Text comes from real mapped names at that place (OSM/Overture/official); q=2 for design and exact size. NO copied brand logos or trade dress: plain lettering only. LED screens show abstract colour content, no real adverts.
- `night_30.tif` f32: observed night radiance (e.g. VIIRS; open data) used to calibrate how bright each district is, so dark hills stay dark and Mong Kok is brighter than a village.
- Windows: procedural per building seed; lit share and colour temperature by class (residential warm mixed, office neutral regular floors, industrial cold sparse, hotel warm), time ≈ 20:30.
## Look of night
Real night, not neon cliché: deep blue-grey ambient after dusk, visible terrain shape, warm sodium/neutral LED streets as mapped classes, darkness where there is nothing. No purple/teal wash, no
fog tricks to hide missing detail. Known façade lighting follows documented reality (ICC, HSBC, Bank of China, Canton Tower, Ping An, Civic Center axis, Grand Lisboa …), source noted. Labels stay readable.
