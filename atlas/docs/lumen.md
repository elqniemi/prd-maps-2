# Module lumen – perspective views by path tracing, and the night light data

Code `src/lumen`, working data `data/tmp_lumen` (scenes, tiles, build; can be deleted), raw data `data/raw/lumen`.

## Commands
| step | command |
|---|---|
| build the tracer | `cd src/lumen/lumen && cargo build --release` |
| scene | `python3 src/lumen/build_scene.py <views.json> <name> <out dir> [--w 1600] [--if-stale]` 1–3 min, up to 2.75 GB resident (dense Hong Kong views); run it as `SLOT_MEM=2900 src/common/slot.sh python3 …` |
| preview | `src/lumen/view.sh <name> preview [day\|night\|both]` 960 px, denoised |
| image | `src/lumen/view.sh <name> day\|night\|both [spp day] [spp night] [output prefix]` resumable, through `src/common/slot.sh`; `LT` threads, `LW` width |
| light data | `night30.py`, `region30.py`, `fetch_places.py`, `osm_poi.py`, `lights.py`, `signs.py` (usage in the head of each file) |

Memory of the tracer: 0.15–0.6 GB (5.5 million triangles, 7680 px), `resolve` 0.5 GB at 7680 px. It stops itself above `LUMEN_MEM` MB of private memory (default 2900); finished tiles are kept.
Scene and tracer carry a format number (`format` in scene.json, now 2): install builder and tracer together; a tracer that is too old stops with a message.

### Options of the tracer
`--spp` is a quality level (12 = final): it sets the permitted error, the samples per pixel follow from it. `--err` permitted error at level 12 (0.020), `--min` first samples (4 day, 8 night), `--max` most samples,
`--fd --fs --fw` how much of the noise the filter is trusted to remove (diffuse 0.03 day, 0.05 night; glossy 0.06; water 0.25), `--rr` start of the roulette for weak paths (8 day, 3 night), `--split` reflected rays per water hit (6),
`--tiles y_x,…` single tiles of 256 px, `--sub n` only the middle n px of each tile (for measurements), `--clouds` 0–1, `--threads`. Tiles that exist are kept, tiles of an older scene or tile version are removed.
`resolve` also knows `--crops x,y,w,h;…` (parts at full size, only their tiles are needed), `--near m --soft px` (leaves right in front of the camera out of focus, worked in blocks with little memory) and `--city 0-1` (contrast of the city alone).
Exposure is automatic from the logarithmic mean; `--ev` of `resolve` multiplies it.

The scene directory carries a stamp of the view, the builder, the DEM, land cover, buildings, lines, lights, signs and landmark indexes. `--if-stale` rebuilds only when one
of them changed; the tracer deletes old tiles by itself when the stamp of the scene differs.
`lights.py` and `signs.py` refer to the building items: run them again after a rebuild of the buildings.

### Keys of a view
`lon lat` camera, `h` above ground or `z` above sea level, `look` [lon, lat, z], `level` 1 = horizontal axis with `cy` as height of the horizon (fraction of the image),
`hfov` degrees, `aspect`, `range` m, `sun` [azimuth, elevation], `wet` 0–1, `wind` strength of the waves (rule: 0.22 on mainland rivers, 1.3 in Hong Kong, Macau and at the coast; 3 gives a broken surface without long reflections), `body` colour of the water, `vis_day` and `vis` (m, day and night), `clouds`, `clouds_night` 0–1, `signs` `lights` `traffic` `ac` `neartrees`
`clear` (radii in m), `ground` [[m per px, px, centre ahead in m]…], `terrain` [[half size, cell, canopy 0/1]…], `trees` [[from, to, spacing]…], `hide` [[lon, lat, radius]…], `boats`, `boats_at`
[[lon, lat, bearing, ferry|barge]…], `carsfrom` (no vehicle nearer than this, m), `decklines` (radius of lane paint on bridges, 2500 m), `neartrees` (radius of trees with branches, m), `shore` 0 switches the vector shoreline off, `dusk` 0–1 (0 late evening, 1 blue hour: bright blue sky, weak glow; city lights unchanged),
`rail` 0/1, `people` (radius m), `crowd` (factor), `kerb` (radius m), `clutter` (radius of roof parts, m).

## Night light data (data/derived)
Unit of radiance: 1.0 = 60 cd/m², a normally lit office window. Lamp power in lumen; intensity = power/π/60 for a cut-off lamp.
- `night_30.tif` f4, nW cm⁻² sr⁻¹: mean of five cloud-free monthly composites (Oct 2024 – Feb 2025).
- `lights.npy` 4,412,797 lamps: x y z (lamp head, m above sea level), r g b (linear, luminance 1), power, kind, dirx diry, q. `lights_tiles.npy` = (start, count) per 2 km tile.
  kinds: 0 street, 2 pitch, 3 airport, 4 port, 6 beacon, 9 rail platform.
  q 0: 144,792 official lamp posts of Hong Kong. q 1: 1,317 mapped lamps. q 2: 4,313,363 by a spacing rule along real roads, runways, ports and platforms, calibrated on `night_30.tif`.
  Roads without a `lit` tag burn in sections of about 300 m (200–425 m, cut at crossings where there is one), and only where the mean radiance of the section reaches 1.0 to 1.3 nW; `lit=yes` always, `lit=no` never.
- Wider extent for the page corners (x from −158,520, y from −135,540) in `data/staging_edge`: `night30.py --edge <months>` copies the old cells unchanged; `lights.py --edge` keeps the old records first and appends the lamps of the strips (needs the lines, areas, buildings and terrain of the strips there).
- `signs.npy` 128,384 signs with centre, normal, size, kind (0 fascia or light box, 1 vertical blade, 2 neon, 3 LED screen, 4 rooftop letters), colours, light, text id, building, q; text in `signs.parquet`.
  flags: 1 projecting and two-sided, 2 vertical text, 4 position from the official signboard database, 8 free letters, 16 LED.
- `region_30.tif` 0 mainland, 1 Hong Kong, 2 Macau.

### Street level (`street.py`, `hks.py`)
- Hong Kong, surveyed (layers `hks_*` and `pt_*`, docs/ground.md): shape and finish of pavements, lane paint with its dash rhythm, road symbols and lettering, kerb lines, railings, barriers, planters, walls,
  street-name plates with their names, street trees with measured height and crown, traffic signals, bus stops, station exits.
- Shore: the water outlines of `water_poly.parquet` cut the terrain in the tracer, quay walls stand on them (not where two water polygons meet). Roads on embankments (flag 64) lie on grass slopes, roads in cuttings (128) on the terrain.
- Bridges with a landmark model replace the generated deck; lamps are lifted to the modelled deck.
- Quay walls follow the height of the drawn land at both ends of every piece and reach as far as a wall of 3.5 m is one pixel high (at most 12 km). Above 14 m the drawn land meets the water as a steep rock face, in plain rock tone (until 28 December 2026 nothing was drawn there, which left dark gaps). Land over water never stands higher than 5.5 m, because the tracer opens it only up to 6 m. Before 27 December they ended at 2,500 m and could be lower than the land; pictures finished before then may show dark slivers there.
- A river or basin (water kind 3) that meets the sea and is mostly water in the 10 m raster lies at sea level, with open water and a bank wall. In reality such a bank may be sloped or planted (q 3).
- The outline area of a bridge (class 44) and painted ends of roads and paths are not land over water. The deck is a body of its own.
- Quay strip: within 24 m of open water in built-up places (built cell within 45 m) the land cover cells other than wood are paved in one tone. Rule, the land cover has no paving class. No wall where the drawn land lies under water
- Low land at the shore takes the height of the ground just behind it, because the terrain models slope down to the sea bed over the last metres of a quay.
- Port, park and building land that reaches into the water in OSM ends at the vector shoreline; only decks, piers and dams stand in the water. People and trees stand on the drawn triangles.
- Footprints of bridge towers are not drawn as houses where a bridge model stands.
- Undergrowth and scrub fill mapped woodland between the trees near the camera (generated, q 3).
- People and close-range vehicles come from `src/views/people.py` and `vehicles.py`; people within 95 m stand at least 0.9 m apart, no figure twice among the five nearest neighbours, children about one in fourteen; no vehicle on tram lanes within 60 m, no person within 2.6 m of tram rails, no lorry within 120 m of a street-level camera.
- Mainland and Macau, and Hong Kong roads without survey: mapped centre lines; kerbs, lane lines and railings by rule (q 3).
- Crossings (`crossings()` in `build_scene.py`): yellow bars of the survey, elsewhere the box of the mapped crossing. People walk across there, no vehicle stands there. Between two opposing carriageways nobody walks, except a few on a refuge island at a crossing.
- Curved walls (`walldir.py bays`): a chain of narrow facets that turns step by step is cut into bays of about 3 m, one window each. The division is a rule (q 3), the wall itself is from the official model. The wall is shaded as a true curve, not facet by facet; small round corners without windows as well.
- Near official walls carry fine detail by rule (q 3): mosaic joints, floor lines, stains, drain pipes, window cages, laundry racks.
- Solid relief on near official walls (`relief.py`, camera key `relief` = range in metres, rule q 3): concrete hoods, floor ledges, window frames and cages, balconies with parapets, drain pipes, metal awnings, on the
  windows that the tracer draws. A part stands only where the wall is really there and never in front of a sign. The walls are from the official model, these parts are not measured.
- Storeys of flat official walls start at the foot of the wall or above its shop storeys and end below its top (`relief.anchor`), so that no window is cut. Storey height 2.85 m by rule (q 3).
- Mosaic joints (45 mm) are uneven in tone and fade out where a tile covers less than about 3 pixels.
- Name plates that the survey places in a railing stand 0.32 m clear of it, on their own side or on the side of the camera.
- Names that the picture edge, a neighbouring house or a larger board would cut are left out as a whole. Names that consist only of "Branch", "Shop", "Store" or "Office" are not lettered.
- Port (`portitems.py`): containers, ships, cargo and craft of `port_items.npy`. Cabin lights are a rule (q 3): about one craft in three, uneven in strength.
- Rule everywhere (q 3): people, vehicles, small roof parts.

### What is real and what is a rule
- Names, places and the walls they stand on are real. Position on the wall, size, colour and type of a sign are rules by trade and region (q 2); in Hong Kong 19,031 panels use the
  official position and size (q 1). Plain lettering, no logos. LED screens show abstract colour fields only.
- Rule boards are at most 8 × 5 m (stores and hotels excepted) and never above the roof of their building, never hang above 6 m on photographed walls, where the real lettering is in the photograph. Signs that would cut a wall are moved out of it. Official panels wider than
  8 m or higher than 5.5 m carry no name, because the shop inside is not known to own them. Names of practices under a private person's name are left out. The builder stops if any lettering would read mirrored. Boards that would be hidden, cross each other or hang close behind another one are dropped; hanging boards are cut to the free height above the ground.
- Goods and fittings in lit shop windows, and passengers in buses, are generated (q 3).
- Lamps: Hong Kong rule lamps are 95 % LED (Highways Department); posts of the rule stand at irregular distances; lamps over open water without bridge, pier or breakwater are dropped. On mainland river fronts in bright, paved districts a row of low
  promenade lamps is added by rule (q 3).
- Photographed walls of the Hong Kong models: `curtain.py` decides per facade strip whether it is curtain glass (lit floors in whole bays) or a wall with single windows (the photograph shows where they are). Which rooms are lit is generated. On photographed walls that are not curtain glass, only what looks like a window lights up.
- 15 rooftop and waterfront signs around Victoria Harbour (`src` harbour) come from the list of harbour signs in the Hong Kong project (docs/hktwin.md): host building, side, size, name; plain lettering. q 2 documented, q 3 inferred.
- Colour temperature of mainland and Hong Kong street lamps is not published per lamp: rule by road class (q 2).
- Which window is lit, rooms, curtains, air conditioners, laundry, vehicles, positions of vessels and roof plant are generated (q 3).
- Façade lighting of landmarks belongs to the landmark modules (field `e` of the meshes, sources in their documents).

### Flags of signs, light on water
- Flags: 1 two-sided, 2 upright lettering, 8 free letters, 16 own light front, 32 advertising panel, 64 wall pattern whose cells are drawn only where a building stands within 45 m behind, 128 pure light pattern (invisible by day).
- `fronts_rule.json`: light walls that really exist but whose picture is by rule; empty now.
- Light wall in a facade (`lwall` in scene.json, `LWall` in scene.rs): a picture that shines on the faces of a model, rows of tubes near by, an even picture from afar; 18 area lights stand for it in the light tree. Used for M+ (docs/views.md).
- Neon boards: tubes on a dark, evenly weak ground; compact boards set an English name of two words in two lines. Official panel models that carry no text are toned and dimmed, so that no white sheets appear.
- Street name plates that the rule for their place put inside a railing or post are moved by the shortest step that frees them.
- Light fronts of `fronts.json` stand in front of the walls. On stepped towers they follow one flat plane.
- Shadow rays from water end at a random point up to 14 m beside the lamp and ignore everything within the last 6 m. A real lamp group is wider than the point that stands for it; without this rule one mast draws a hard dark wedge over the glitter. Buildings, piers and ships still shade.
- Wall region 3 is the Hong Kong home with drawn air conditioners and their shadow, region 4 the first storeys above shops (offices, clinics, schools; which rooms are lit is by rule).

- Water takes no light from floodlights that shine at a wall and none from train head lamps; the lamp chains on bridge cables count 0.4 of their light there (chosen by eye). Road lamps higher than 30 m get a true shadow ray, so that a bridge deck hides them from the water below (28 December).

### Building sites, small glass faces (`works.py`, `slivers.py`)
- `works.py`: outline of the site from OpenStreetMap (landuse construction or brownfield, q 1). Hoarding, trenches, pipes, diggers, heaps, site offices, lighting mast and lamps inside are set by rule (q 3), without names. Road markings, crossings and paint inside the outline are dropped, because the maps still show the state before the works.
- `slivers.py`: glass faces of the official meshes within 600 m that are narrower than 1.7 m, or lower than 3.4 m, shorter than 8 m and more than 6 m above the ground, get a plain dark panel instead of lit rooms. Shape unchanged, surface by rule (q 3).
- Air conditioners drawn on the wall have a wire grille with the fan 7 cm behind it; from further away the grille fades to its mean tone.
- Paint of the road ends at the kerb of the surveyed pavement within 260 m; tactile paving there is drawn with its domes (shape of the area from the survey, domes by rule). Traffic lights have round lenses with hoods; which lens is lit is by rule.
- Shop windows: figures of customers and dummies are solid bodies; goods, figures and their colours are by rule.

### Vehicles by place
Rule (q 3), generic shapes, no operators' colours. Hong Kong: red double-deckers, red taxis with a silver roof. Mainland: green single-deckers, no taxis, because no source for their colours was used. Macau: white single-deckers, black taxis
with a cream roof. The kinds follow the place that the camera looks at; every road drives on the side of its own place (left in Hong Kong and Macau, right on the mainland, from `region_30.tif`). In a part of the picture that belongs to the other
traffic area there are no taxis and no large buses. `traffic` m = how far vehicles go; without the key 2200 m, from cameras above 90 m as far as a car is about four pixels long, at most 5500 m.

Distances (`carpack.py`): 3 m between two vehicles in a lane, 0.35 m beside each other, no footprint touches another at crossings; the longer vehicle gives way.

### Roads on bridges with a model (`deckroad.py`)
The mainland bridge models have one plain slab. Every mapped road on it is laid on the slab: asphalt of the mapped width moved between the railings, kerbs, lane lines. Place and width from OpenStreetMap, height from the
model; number of lanes (3.4 m), kerbs and paint are rule. The rest of the slab is plain concrete. Hong Kong bridges keep the official surface. The two mapped masts beside the Haixinsha sails stand without boxes.

### Bulk cargo on barges (`portitems.py`)
Stacks of boxes stepped to a pyramid become rows of poured cones with the same footprint and height (rule). The hoists and deckhouses of the lighters are drawn up to 6.5 km and 5.4 km from the camera.

### Hotel towers
`HOTELS` in `build_scene.py`: glass towers of hotels in Macau. Each bay between two fins of the model and each storey is one guest room (`hotel()` in `facade.rs`). Which room is lit is a rule: about a third with the dim ones, in groups of neighbouring
rooms, warm light, a few cold ones, curtains. The Eiffel Tower replica is lit from inside by rule: inner faces bright, outer faces dark, fading above each platform.

### Buoys and harbour lights (`seamarks.py`)
`data/derived/seamarks.parquet`: 2723 marks from the seamark tags of OpenStreetMap with place, kind, body and top mark, colours and light colour (`python3 src/lumen/seamarks.py` writes it again). Place, shape and colour are q 1; the sizes of the bodies are by rule (q 3), and marks without a light in the map stay dark. All lights stand still at their full level, because a picture cannot blink.
Bodies of the buoys, ferries, barge and junk come from `vessels.py` (built by rule after the usual types, q 3), all with their waterline on the water level of the scene. Lamps on decks are lights of their own and turn with the vessel.

### Convention and Exhibition Centre
The glass front of the official model has no light of its own. Rooms behind it are drawn by rule: storeys of 9 m, columns, rows of lamps, upright fins every 1.5 m, crossbars every 2.25 m, warmer below. The shells have only a weak light along their rim. Outline and shape are the official model; light level q 3.

### Glass, sea walls and light by day
- Curtain walls on the official photographs (faces that `curtain.py` marks as glass, landmarks and tiles) mirror the scene by day: Fresnel reflection of sky, clouds and neighbours over the darkened photograph; panes of 1.5 x 4 m stand up to 0.3 degrees out of plane (rule). Which walls are glass is a test on the photograph, not a survey.
- Quay walls: outline from the shoreline polygons, top from the terrain. Blocks of 1.5 x 0.6 m, coping, stains and a dark foot up to about 1.25 m above the water are by rule (q 3). Green or wooded shores get a plain rock tone. Railings stand only where the survey has them (class 128, Kowloon side of the harbour).
- `air_day` (m): sight through the haze, apart from `vis_day`, which sets the colour of the sky. Clouds by day have a shaded underside.
- Footpaths on bridges in woods (Lugard Road) are at most 3.4 m wide, because the table gives every pedestrian way 6 m.

### Palms
A palm takes its place and size from a tree of the survey or of the canopy model, and those crowns are often those of broadleaf trees (up to 21 m wide). Since 29 December a palm crown is at most 7 m wide and the palm at most 18 m high (rule, q 3). Pictures finished before keep the wider palms, except hk_sha_tin.

### Wood on hillsides
Land cover (ESA, 10 m) and the satellite image show closed green on the hills of Hong Kong Island and Kowloon; the canopy raster gives only 2 to 5 m there in places. Tree cells steeper than about 10 degrees therefore stay wood even inside mapped parks. Trees stand 5.5 m apart up to 1.5 km, 7 m up to 4 km, 10 m up to 9 km. Beyond 1.5 km, wood with less than 5.5 m measured canopy is drawn as low forest of 5 to 8.5 m, and crowns reach the ground, with their tops at that height (rule, q 3). Seen from more than about 1 km, the ground between the crowns has the colour of leaves, not of soil.

### Water surface
190 waves of 0.1 to 32 m with random length, direction and phase around the wind direction, about a quarter of those from 1.5 to 14 m as crossing ship wakes; the sum has no period inside a picture. Every wave is filtered by the footprint of the pixel in its own direction (long along the view, narrow across); what is too short becomes roughness. `src/views/water_check.py` measures repetition by autocorrelation: side peaks of 0.1 to 0.2 without multiples are normal for random streaks.
At night `post.rs` looks for hot pixels on water (more than 4 times the median of the 5 x 5 surroundings, fewer than three bright partners) and spreads their light along the wave.

### Grass and cut slopes
Grassland of the land cover on hillsides is rough grass (class 12: tufts, dry stalks, scrub up to the edge of the wood). Where it is steeper than about 23 degrees, grey in the satellite image and within about 150 m of buildings, a cut slope is drawn (class 13) in the colour of that image; terraces of 7.5 m, drains, streaks and weeds are by rule (q 3).

### Ground classes
Areas are painted by their priority `pr`; rows added later stand at the end of the table. Classes 60 and 62 (dike ground, verges between ponds) are grass with bare soil, 61 (yards) worn concrete slabs. Classes 13, 27, 34-38, 40, 42, 43, 45, 47, 49, 50, 52 and 54 keep the colour of the land-cover map. Any other class without a material is named in the log ("GROUND CLASSES WITHOUT A MATERIAL").
Water cells of the 10 m land cover outside the water polygons are errors (shade, dark roofs). Within 24 m of real water they are paved, further inland they take the ground beside them; before 28 December they left a grey patch with a bluish seam.

### Large signs seen straight on
Camera key `signcap`: upper limit of the light of large letters and boards seen directly from the camera, so that colour and text stay readable; mirrors in water, glass and asphalt keep the full strength.
Camera key `boardmax` (m2, together with `boardnear`, normally 400 m): panels of the building register larger than this, and panels above 6 m2 without a proven name, are left out near the camera.
Wet asphalt has puddles and drying strips (rule q 3). Camera key `wallfall` [height, rest]: the light of a shopping street on the walls falls off above the shop floors.

### Far boards
Key `farboards` (m): beyond this distance names of shops and offices are at most 2.6 m high (free letters 1.8 m, upright boards 7 m), and boards whose text is unknown are left out. Signs on roofs and towers from own observation or from the harbour list keep their size.

### Bridges at night (`bridge_light.py`)

The models of 25 suspension and cable-stayed bridges carry an even glow on towers and cables, made for the map. In the views it is removed and real lamps are placed by rule:

- a floodlight at deck level in front of each side of each tower leg and between the legs, a second, weaker group at the foot. The beam is shaped for its wall (light kind 1 with distance, height and width in the last field of `lights.bin`: 10, 12 and 10 bits in steps of 0.25, 0.25 and 0.5 m) and falls to 10 % at the top;
- a warm-white lamp every 18 m exactly on the main cables;
- stays and hangers keep a weak glow that fades upwards from the deck.

Positions, colour and strength are assumptions, not surveyed. Arch bridges keep their baked light. `python3 src/lumen/bridge_light.py` lists the lamps of every bridge.

Photographed surfaces: glass reflection and lit floors are only used where the photograph shows windows, so concrete stays matt and even.

### Roads on survey viaducts (`tiledeck.py`)
Only in scenes with their own survey sheets (camera key `viewtiles`). The sheets hold the real decks of flyovers and elevated highways. Where a mapped road lies on such a deck, the rule-made deck, parapets and piers are left out; lane lines, lamps and vehicles stand on the top of the model. Undersides are level too and were once taken for the carriageway (vehicles half sunk, lines in zigzag), so the module looks at the upper faces only. Height from the model (q 1), lanes and paint by rule (q 3). A vehicle without a carriageway on the model is dropped.

### Courts, lawns, floodlight masts

- `courts.py`: courts and pitches of `ar_items` (class 5, 6). Outline and sport are mapped (OpenStreetMap). Lines follow the rules of the sport, fitted to the mapped size. Rule only: colours, surround, fence, hoops, nets, goals.
- Tree cells of the 10 m land cover inside parks and pitches count as woodland only where the canopy raster shows crowns (over 3 m, smoothed); elsewhere they are lawn.
- Floodlights of pitches, aprons and the port stand on masts (up to 2.5 km from the camera); mast and lamp frame are rule.

### Windows at night on photographed walls

- Curtain glass (from `curtain.py`): panes of 1.5 m, floors of 4 m, light zones of 8 to 18 m, 9 % of the floors fully lit, 27 % dark.
- Other walls count as homes: windows of 1.6 m, floors of 2.95 m, rooms of two windows, 40 % lit, faint stairwells.
- These are rules; which window is lit is not surveyed. Homes at Union Square that the building data class as commercial are listed in `curtain.py`.

### Ordinary glass offices

Five kinds of glass (blue-grey, green-grey, bronze, light, dark), floor heights of 3.8 to 4.5 m, spandrels of glass or panel, plain or ribbed: chosen by the seed of the building, not surveyed.

Curtain walls of ordinary offices by day (rule, no survey): 8.5 cm mullions every 1.35 to 3 m, a frame line at every floor, single panes with slightly different tone. From about 1 km (pixel over 5 to 16 cm at the wall) blinds are only faint and the reflection is weak (7 to 13 % straight on) and soft; before, rooms of 6 m with blinds at random heights and a sharp mirror image read as a mosaic of bricks. Close by, the panes stay clear and mirror the street.

### Single models (`model_light.py`)

- Futian towers: four keep their vertical light strips, about a third keep the lit crown (rule).
- Civic Center: floodlights at the foot of the red and the yellow tower, lamps along the roof edge (rule).
- Convention and Exhibition Center Shenzhen: hall light through glass front and skylights (rule).
- Ping An Finance Centre: ribs as matt light stone in the views, because bare metal only mirrored the sky.
- Hong Kong Convention and Exhibition Centre: light line along the open edge of the shell roof (rule).

## Tracer
Rust, one binary. BVH8 with AVX2 for triangles, oriented boxes and instanced meshes. Paths of up to four segments.
- **Many lights**: 8-wide light tree over lamps, signs and emissive triangles, importance with orientation and glossy lobe; four stratified candidates and one resampled shadow ray per hit; reflected rays that meet a sign or lit wall are
  weighted against it (multiple importance sampling). Letters are readable in glass and wet asphalt.
- **Samples go where they are needed**: every pixel starts with a few paths; more follow until the error that the filter leaves is below the limit. Extra samples of directly seen light only (cheap) smooth edges and signs. Water sends six
  reflected rays per hit, weak paths end by roulette, camera rays travel in bundles of 16 through the BVH.
- **Façades** are evaluated analytically at the hit: reveals, frames, balconies, shop fronts, curtain walls; behind each pane a room with walls, ceiling lamps, furniture and blinds in true
  perspective. Fresnel for a pane with two faces.
- **Water**: 36 wave trains, unresolved slopes go into roughness, Fresnel n = 1.333, absorption and scattering of turbid coastal water, bed in shallows from the DEM.
- **Sky**: single scattering of air, haze and ozone; marched cumulus by day, computed for the camera's own field of view up to 2560 px across; haze and low sky are neutral grey up to `vis_day` 62,000 m and turn blue, with a deeper zenith, towards 118,000 m; land runs on to the edge of the data, so that ground and sky meet without a band; clear dusk at night with glow near the horizon.
- **Night haze at the horizon**: night haze is darker than the low sky, so the end of the terrain data showed as a straight dark edge at the level of the horizon. Rays below the horizon that hit nothing now run into the colour of the low sky (from 8 to 22 km). Over plains and sea the haze takes that colour too (from 26 km, almost wholly at 78 km), on ridges only a tenth of it, so that they stay dark layers; against an afterglow at most five times the brightness of the haze.
- **Haze** along every camera and long reflected path (exponential in height); light of single lamps in the haze is not traced.
- **Denoiser** à-trous on light without albedo, separate for diffuse and glossy, guided by normal, depth, albedo and variance; single bright samples are spread over their surroundings without loss of energy; far water is filtered upright, along its reflections; emission (signs, windows, sky) is never filtered.
- Lamps smaller than a pixel are drawn from their own visibility test with the correct energy. Weak glare of four lobes (limited by day, so that sun glints on water do not bloom), automatic exposure, tone curve half on luminance.

At night, dim, even, smooth faces (dark glossy roofs) get up to four times the samples (`--flat 4`), because the blotches of few samples stay visible there.

### Time and memory
Single measurements on a shared machine with changing load; no series, no controlled comparison. RMSE is against a long reference of the same picture.
| test (small picture) | first tracer | present tracer |
|---|---|---|
| Tsim Sha Tsui, night | 25.4 s, RMSE 10.7 | 5.65 s, RMSE 9.95 |
| Canton Tower | 6.6–7.0 s, RMSE 6.2 | 0.84 s, RMSE 5.96 |
| Victoria Peak, day | 3.04 s, RMSE 7.14 | 0.88 s, RMSE 6.75 |

- Full picture, Tsim Sha Tsui at night, 7680 × 3840, level 12: 2,415 s of processor time, 1.2 GB; about 10 minutes on four free cores by calculation, 26 minutes measured under load; `resolve` 2 minutes, 0.54 GB.
- Victoria Peak at 10,000 px, 18.4 million triangles: scene 124 s and 2.8 GB; tracer 2.3 GB by day, 2.4 GB at night; `resolve` 0.84 GB. No strips are needed below 3 GB.
- Scenes: 1–2 minutes, 1.6 GB (Kwai Chung) to 2.8 GB (Peak).

## Sources and licences
- VIIRS day/night band monthly composites, Earth Observation Group, public bucket `globalnightlight` (Light Every Night, World Bank): CC BY 4.0 according to the AWS open data registry.
- © OpenStreetMap contributors, ODbL 1.0: names, lit ways, pitches, ports, runways, lamps.
- Overture Maps places and divisions, release 2026-12-16: places CDLA-Permissive-2.0, divisions ODbL.
- Buildings Department HKSAR, signboard dataset, and Highways Department HKSAR, lamp post dataset, both through the CSDI portal: terms of data.gov.hk / CSDI, attribution required.
- Lettering: Noto Sans CJK and Noto Serif CJK, SIL OFL 1.1. Character conversion: OpenCC, Apache 2.0.
- Light levels: Highways Department says about 95 % of road lamps are LED (March 2025); Futian show on 43 buildings only on Friday, Saturday and holidays (sz.gov.cn, post_10423574), so views show steady lighting.

- Harbour signs, façade and weathering ideas: the project `generated-hk-twin-game` (docs/hktwin.md); no artwork taken over.
- Hong Kong street survey: Highways Department, Transport Department, Lands Department, Leisure and Cultural Services Department (HKSAR), as processed in docs/ground.md.

## Shops, signs and walls: rules used in every scene (27 Dec 2026)
- `src/lumen/noshop.py` -> `data/derived/noshop.parquet`: 44,558 mapped areas from OpenStreetMap, of these 1,707 shopping centres and department stores (reason `mall`), the rest government, courts, police, fire, military, religious houses, schools, hospitals, museums, libraries, theatres, monuments, detached houses. In the latter no building gets shop fronts by rule. Outlines are widened by 3 m, large ones by 7 m, because models reach beyond the mapped outline. `GROUNDS` holds grounds with several houses (Government House). The scene log lists the names concerned. Limit: a building that is mapped without any use still gets shops if it stands on a street like its neighbours; some listed monuments do have shops on the ground floor and now show plain windows.
- Rows with the reason `utility` (3,968): ventilation buildings, substations, power stations, pumping, water and sewage works, by tag or by name. They get no rooms and no shops in any scene: plain cladding with fields of louvres by rule (q 3, `louvres` in `surf.rs`), light only from the street. Grounds over 40 ha are not used, because they hold other buildings too. The two buildings in the Art Park of West Kowloon are the ventilation buildings of the Western Harbour Crossing (22.2998 N, 114.1552 E) and of the MTR (22.2990 N, 114.1578 E).
- Theatres (OSM `amenity=theatre` or `building=theatre`) without a model of their own get plain walls and no lit rooms, because the rule for flats and offices drew storeys with windows on them (for example Freespace in West Kowloon). Shape and roof come from the official 3D model, the plain wall is a rule (q 3).
- Wide LED screen at the corner of Hennessy Road and East Point Road (`extras` type `led`, `bigscreen` in `surf.rs`): place and size from the camera file, content by rule (q 3): soft waves of colour without text, cabinets of 0.96 m and a visible grid of 0.12 m. The mean light is that of the even panel used before, so the light on the street stays the same.
- Lettering: names are set inside the tube of light of a board, boards under 0.7 m get no tube, very small far boards are set large and reduced. `src/views/sign_check.py` reports lettering that touches the rim of its field or the tube.
- Building sites (`src/lumen/works.py`): outline from OSM (q 1); hoarding, machines, trenches, heaps, cabins and lamps by rule (q 3).
- Shenzhen Convention and Exhibition Center: glass front drawn as halls with bays and columns (`hall` in `surf.rs`), level of light by rule.
- `src/lumen/factory_walls.py`: downpipes, outdoor units, exhaust ducts, window hoods, grilles and cable trays on industrial buildings within 260 m of the camera (key `factory`), by rule (q 3), no names.
- `factory_walls.roofs`: water tanks, outdoor units, ducts, fans, pipes and a mast on free flat roofs of industrial buildings in the same radius; `factory_walls.podiums`: ridge lights, air handlers, cooling towers and hatches on flat roofs over 1,200 m2 of Macau landmark models that carry nothing yet. Both by rule (q 3); the free area is read from the triangles of the scene.
- Building sites also cover buildings that OSM maps as `building=construction` over 1,500 m2 (`data/derived/works_osm.parquet`, 580 rows, q 1; written by `python3 src/lumen/works.py`).
- Small craft (`portitems.py`): the stepped boxes of a derrick arm in `port_items.npy` are drawn as one lattice arm with hoist and luffing ropes; deckhouses nearer than 2.6 km get windows and a roof edge. By rule (q 3).
- Macau landmark models: their drawn light was set for the map and is 5 to 8 times that of the Hong Kong models. In views it is scaled down (0.085, Grand Lisboa 0.14, Hotel Lisboa 0.12; key `modelgain` wins) and falls off with the height, large flat roofs give no light. The models are unchanged.
- Haixinsha: the four sails are lit from below and from one side instead of evenly (level by rule).
- People: key `people` (radius in m) and `parkcrowd` (least density on foot paths, 0 to 1.4) put figures on park paths and promenades; places by rule.
- Stations above ground: two rows of lamps 3.2 m above the platforms, 8 m apart, by rule (q 2), in `src/views/rail_mesh.py`. Key `trainglow` scales the light in train windows of a view.
- `src/lumen/signs_inside.py` -> `data/derived/signs_inside.npy`: one reason per name. Of 126,706 names 86,905 may hang outside; 1,208 are mapped on another level or as indoor, 15,995 lie inside a shopping centre or store, 20,076 more than 5 m from every outside wall, 2,522 would hang on the wall of a shopping centre. Surveyed panels keep their place but lose such a name; near the camera those over 0.8 m2 are left out. Limit: position in open place lists can be off by more than 5 m, so some real street shops lose their sign.
- After a new run of `signs.py`: `noshop.py` (only if the OSM extract changed), then `signs_inside.py`.
- `src/lumen/brackets.py`: projecting signs within 250 m move along their own plane until the inner edge is 0.35 m from the wall of the model; without a wall within 5 m they go. The arms reach that wall.
- Upright boards: names in lines of two to four characters, the longer lines last, never one character alone.
- `src/lumen/halves.py`: the two halves of a flat wall of the official meshes have one surface; before, a wall could be glass on one side of its diagonal and masonry on the other.
- `src/lumen/landmark_walls.py`: near walls of SOGO Causeway Bay. Module 1.5 m, storeys 3.5 m, plate zone with round fields, window bands and glazed shaft are read from the official model and its picture; which windows are lit and the size of the display windows on the ground floor are by rule (q 3). The two names SOGO stand where the picture of the model shows them, in plain letters.
- Camera key `nosign`: list of patterns; names that match are left out in that view. `noscreens` 1: no screens of unknown content. `accents.from`: no coloured lamps by rule nearer than this (m).
- `WALLTONE` in `build_scene.py`: glass colour of single buildings, set by eye (q 3); at present only the Regent Hong Kong.
- Quay walls: until 28 December 2026 a straight shore longer than about 100 m got no wall when its middle lay outside the picture. Shore lines are now cut into pieces of 60 m first.
- Lamps close to the camera: when the glass covers more than 1.5 pixels its size is in metres, with a soft halo (`post.rs`). Mirror images of signs brighter than three times `signcap` are limited (`surf.rs`). Lawns under floodlights at night are less saturated.
- Moored boats: lamps on the wheelhouse and along the axis of the boat.

## Hosts that were not reachable
`plis.hyd.gov.hk`, `www.hyd.gov.hk` (lamp post CSV; same official dataset taken from `portal.csdi.gov.hk`), `api.csdi.gov.hk`.

## Signs and beacons against the real walls (26 Dec 2026, 13:42 UTC)
Before this step only heights were compared, so a sign could hang in the air where a building is drawn as a model or photo tile whose wall is not at the footprint. `src/lumen/sign_walls.py` sends rays through every sign (12 columns, 3 heights) against the own mesh, or footprint x height for buildings without one. A sign is good when at least 80 % of its width has a surface from 2 m behind to 1.5 m before its plane; projecting signs need the wall at their inner edge, roof signs a roof under the foot.
- Failed of 131,495: mainland 377 of 39,978, Hong Kong 8,744 of 82,573, Macau 98 of 8,944. Of the 38,166 Hong Kong signs on real meshes 21 % failed.
- 7,260 moved to the nearest wall or roof of the same building (< 5 m, median 1.9 m), 1,192 taken out because there is none, 422 taken out because they would cover another sign.
- Rooftop letters: 1,301 taken out whose text is no hotel, office or block name (open place lists also hold estates, rooms, travel notes), 196 second boards at one identical place. 83 official roof boards carry no text any more: it was only a guess from the shops in the house.
- Aviation beacons (`beacon_tops.py`): of 2,244, 813 moved to the real top of their building, 2 off (the model there is 23 m high).
- Light on landmark models is part of the mesh: 53,625 lit pieces in 513 models tested, 8 stand more than 2 m from the rest (hk_wong_tai_sin 5, gz_guangzhou_station, mo_grand_lisboa, sz_mocape).
- Dark country (`src/lumen/dark.py`, 26 Dec 2026): no lamps by rule (q 2) on service roads, footways, paths and steps inside country parks, nature reserves and woodland or scrub over 20 ha (OSM outlines), unless a building stands within 40 m or OSM says lit=yes. 13,267 lamps removed; surveyed posts stay. Rows were taken out and `lights_tiles.npy` and `lights_changed_walls.npy` renumbered; the old row numbers of the removed lamps are in `lights_dropped_rows.npy` (new = old - searchsorted(dropped, old)).
- Countryside, second rule (`dark.rural`, 27 Dec 2026; tables written next to the old ones, not yet in place). Hong Kong, where the official lamp posts cover the public roads: rule lamps (q 2) stay on expressways, trunk and main roads; on minor and service roads, footways, steps and cycleways only inside mapped estates, ports, campuses, works and town parks, in built-up land (10 m land cover at least 35 % built or four buildings within 60 m, or 150 surveyed posts within 400 m), within 60 m of a surveyed post, or on ways tagged lit=yes. None in protected land, wetland or between ponds unless lit=yes, or a surveyed post and several buildings stand next to them. Outside Hong Kong: service roads, footways, paths, steps and cycleways among ponds, fields and woods lose them where `night_30.tif` is under 10 nW (under 15 nW where no building stands near and almost nothing is built); unclassified and higher roads are untouched there. Lamps taken out: 9,443 in Hong Kong, 10,758 on the mainland, none in Macau. Border roads along the Shenzhen River and Deep Bay: OSM has no lit tag and the satellite pixel is too coarse to separate the road from the glow of Shenzhen, so lamps stay only next to surveyed posts, in built-up land or where the radiance on the road is above both sides (Lin Ma Hang): 125 of 525.
  Files: `lights_rural.npy`, `lights_tiles_rural.npy`, `lights_changed_walls_rural.npy` (data/derived), `lights_rural.npy` (data/staging_edge), `lights_rural_dropped_rows.npy` (rows of the old edge table), `lights_rural_tiles.json` (night tiles that lose more than 3 lamps, keys row_col; `src/lumen/lamp_tiles.py`). Steps: `lights.py rural`, `lights.py rural --edge`, `dark.py rural`, `lamp_tiles.py`; `dark.py rural swap` puts the tables in place, renumbers the lists that name rows and keeps the old files in data/tmp_ground/lights_before_rural. A new run of `lights.py` applies the rule by itself.
- Lists: `signs_changed_walls.npy`, `lights_changed_walls.npy`; old rows in `data/backup/signs_1226`. After a new run of `signs.py`: `sign_walls.py check`, then `write`, then `beacon_tops.py write` (needs `lights.py` output).

## Repaired ground in Hong Kong (26 Dec 2026)
`dem_hk5.tif` was repaired at 20:14 UTC, so lamps and signs made before stood at old heights. `src/lumen/ground_shift.py` corrected them once (marker, old and new heights: `data/derived/ground_shift_1226.npz`; row order and numbers unchanged).
- Lamps on ground that changed by more than 1 m: 6,497. At grade (5,089) they stand on the 5 m ground with their own mast height; heads were 20 m under to 24 m above the ground (1 and 99 %), now 3 to 17 m above. 436 others (platforms, masts, some lamps) moved with the ground, 3 aviation beacons with their building, 937 on road decks stay.
- Signs: 309 on 151 footprint buildings moved with the base of the building. Photo tiles and Hong Kong models have fixed heights, so their signs stay. 22 signs lie behind the slope of an uphill wall and are not seen.
- A new run of `lights.py` and `signs.py` reads the repaired ground itself; `ground_shift.py` is then not needed.
- Outside Hong Kong the ground was repaired at 23:24 UTC (shores of lakes, rivers and the sea). `src/lumen/ground_shift_main.py` did the same there: 4,573 lamps on changed ground, 389 on road decks and 35 others (mostly navigation lights at sea level) stay, 612 got the mast height of their road class because their old base came from a neighbouring 30 m cell; 3 signs moved with their house. List: `data/derived/ground_shift_main_1226.npz`.
- Helper lights (kind 2, radius 0.02) stand in tree crowns above lamps (key `lamptone.crown`, on in the shared mainland settings of `src/views/mood.py`) and in front of lit shops (key `shopspill`). They only light leaves and pavement. The camera never saw them, but until 28 December 2026 the water mirrored them as yellow-green streaks. Water now has a light tree of its own without them (`treew` in `scene.rs`), in every view, no key needed. The streaks were taken out of the delivered nights sz_houhai, gz_canton_tower and gz_haixinsha afterwards; sz_futian_aerial and sz_st_regis had none.
- The row of promenade lamps on mainland shores depends on the list of quay pieces, so any change to the shore rules moves these lamps. A later patch of a finished night needs the builder and the lamp table of its own day; check the lamp positions against the picture before pasting water.
- Foot lamps of lit bridge towers stand 0.35 times the height up to the deck away from the legs, at least 8 m, at most 22 m, so that the light runs evenly down the leg (rule, q 3; `bridge_light.py`). The stray light around a floodlight stops growing at 12 m distance (`light.rs`), so distant legs no longer get a flat veil.

### Materials and lamps added on 28 December 2026
- Material 14, coated glass: tinted mirror (reflection 0.38 straight on) over a body of 0.55 of its colour. Used for the Grand Lisboa.
- Shop fascia panels without lettering shine warm or neutral white at night, no longer in the colour of the panel.
- Lamp posts are drawn up to the distance at which 0.3 m fill one pixel, between 900 and 2,500 m.
- `headgain`: strength of the headlights (0.4). Bus stop plates have no light of their own.
- Bus stops and shelters that fall on a carriageway or on the central reserve move to the nearest free kerb, else they are left out.
- `hide` removes the signs of the buildings too.
