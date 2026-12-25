# rail – tracks, lines, stations

Rebuild: `src/rail/pipeline.sh` (all, about 9 min), `pipeline.sh s` (from the stations on), `pipeline.sh z` (elevation and export only).
Coordinates PRDTM, z in m above mean sea level, z of a track = top of rail.

## Files (data/derived)
| file | content |
|---|---|
| `rail.json` | lines, paths, tracks, phys, stations, depots |
| `rail_verts.npy` f4 [K,4], `rail_vattr.npy` u1 [K,3] | line tracks: x y z ground; struct q_xy q_z |
| `rail_phys.npy` f4 [M,6], `rail_phys_attr.npy` u1 [M,4] | physical tracks: x y z ground deck_left deck_right; struct q_xy q_z q_deck |
| `station_candidates.json` | stations outside Hong Kong ranked for cut-aways |

struct: 0 surface, 1 tunnel, 2 viaduct, 3 embankment or cutting, 4 bridge over water. Attribute i belongs to the segment i → i+1.
q: 0 official survey, 1 mapped or documented, 2 rule or offset, 3 estimated alignment. status: O open, U under construction, P planned (filter on it for the
editions with and without planned lines; it is on lines, paths, tracks, phys, stations and station lines).

### Which track set to use
- **`phys`**: every rail track in the region exactly once, for building the railway as an object: running lines, crossovers, sidings, yards, freight.
  `kind` main/crossover/siding/spur/yard, `rail` subway/rail/light_rail/tram/monorail/funicular, `lines` using it (empty = no passenger line of the list), `el` OSM
  electrification (contact_line, rail, no, null = not mapped), `gauge` mm, `hs` 1 = high speed, `ends` node ids (equal ids join exactly), `depot` index.
  Vertices v0 … v0+nv. deck_left/right = distance from the track centre to the edge of its own strip of deck or ballast, left and right of the vertex order;
  tracks on one deck meet at the midline, so strips can be drawn side by side without gaps.
  `twin` 1 = one centre line mapped (or estimated) for a double track, the two tracks are offsets.
- **`tracks`**: the same geometry cut per line, for ribbons and ghost tunnels. dir 0/1 = direction of the path, 2 = both directions on one track.
- **`paths`**: one service path of a line: ordered `stations`, `exit` (side where the line leaves the map), `dirs[0|1]` with `tracks` [[track id, reversed]] in running
  order and `s` {station id: chainage in m}. dirs[1] runs from the last station to the first.

### stations[]
id (same as in metro-map/v2/network.json), zh, en, xy, status, ground, entrances (ref, xy, level), passages (mapped indoor and underground footways), lines[]:
line, z_rail, depth, qxy, qz, z_src, ulev (mapped underground levels), box (mapped outline), stops[] (track point per direction: xy, z, brg, struct), platforms[], leaving[].
- platforms: `type` edge (Hong Kong survey: edge line, track_centre, doors, z = platform floor), island, side, stacked; `poly`, `edges` along the tracks, length, width, z.
  q 0/1 = surveyed/mapped, q 2/3 = placeholder rectangle of the usual train length beside the real tracks.
- leaving: one entry per departing direction: `brg` degrees from north 160 m ahead, `xy` track point at the stop, `ahead` [x,y,z] 160 m further, next station, terminus (`term_*`),
  `beyond` side of the map when the terminus is outside, `ring`.

## Method
1. OSM rail ways form a graph; every service path is routed in both directions separately, so both running tracks are kept. Station lists, names and line ids come from
   metro-map/v2/network.json (read only).
2. Tracks are smoothed as whole through-running chains within the mapping noise (median move 0.03 m, 99.5 % below 0.7 m); vertices about 9 m apart on curves.
3. Hong Kong: OSM tracks are moved onto the track centres at the surveyed platforms (LandsD 3D indoor maps), and the correction fades out along the graph.
4. Elevation: one least-squares system for all tracks: surveyed platform levels in Hong Kong (rail = platform floor − 1.1 m), documented depths, OSM levels and layers, else rule
   (level n → 2 + 6.9 n m below ground); limits for gradient, cover, clearance at crossings (order from OSM layer), river bed; vertical curves by stiffness.
5. Future lines without mapped alignment (q 3): smooth curve through the station positions.

## Sources and licences
- OpenStreetMap contributors, ODbL 1.0: tracks, platforms, entrances, outlines, levels.
- Lands Department / CSDI, HKSAR (3D indoor maps, platform levels) through `hk_station_levels.json`: open data terms of data.gov.hk, attribution required.
- Interstation heights in Hong Kong: the user's project generated-hk-twin-game (its sources: Lands, Highways, Transport Departments of the HKSAR via DATA.GOV.HK, MTR open data, OpenStreetMap ODbL).
- Ground: `dem_30.tif`, `dem_hk5.tif`, `landcover_10.tif` of the terrain and ground modules (sources there).
- Documented depths (`src/rail/depths.py`): Futian high-speed station 28.95 m (China News Service, world.huanqiu.com/article/9CaKrnJR2OP); Tianhe Park line 13 box about 27 m
  (news.ycwb.com content_53589362); Shiziyang tunnel up to 62 m (news.ifeng.com/c/7rNoa9UcZGO); Pearl River mouth tunnel 116 m under water at the deepest
  (ithome.com/0/936/225.htm). The position of the deepest points along the tunnels is estimated.

## Checks
`validate.py`: gaps and height steps along every path, gradients, station order against chainage, stops off the track, vertex spacing, length against published length.
`hkcheck.py`: every surveyed Hong Kong platform against the finished track (offset, height, side, inside the platform, gradients) → `data/raw/rail/hkcheck.json`.
`hkground.py`: surveyed exit levels against the terrain model → `data/raw/rail/hk_ground_diff.txt`.
Published lengths used for the comparison: GZ1, GZ6, SZ12, SZ13 from the operator pages on Wikipedia/Railway Gazette; GZ13 (60.6 km less 25.3 km) and GZ22 from news.ycwb.com/gmw.cn; SZ16 and
SZ5 = older length plus the published extension. The other figures in the table (`PUB` in validate.py) are commonly quoted lengths that were not checked against a source.
The model measures between the end stops; published lengths include the tail tracks, so −1 to −4 % is normal.

Station ground in Hong Kong = surveyed exit nearest to the median (`ground_ref`), `ground_range`/`depth_range` give the spread over all exits, `exit_levels` the list;
`ground_model` keeps the terrain value. OSM platform polygons are left out where surveyed platforms exist. `in_service` false = station on an open line that is not open yet.
`position` of a station: osm, osm-place, interpolated, manual (the last two are approximate).

`hkcheck.py` also measures every elevated span between two surveyed Hong Kong stations against the straight line between them and gives a reason for each deviation above 4 m.
`hkcompare.py`: Hong Kong heights against those of the user's project generated-hk-twin-game.

## Hong Kong heights between the stations
Surveyed platform levels (LandsD) are fixed points. Between them the target is the profile of generated-hk-twin-game (`data/rail.hk`: train floor, HKPD; rail = floor − 1.1 m, msl = HKPD − 1.23;
trams and Light Rail `data/rail_profiles.hk`: rail head). Its author marks these interstation profiles as reconstructions, not survey, so they keep q_z 2 here. Cover, clearance and
gradient limits still apply on top. On the double-deck bridges the rail follows the real road deck point by point, inside the girder: Tsing Ma and Kap Shui Mun 6.2 m below the official deck profile (`src/ground/official_decks.json`: 51 to 70 m and 47 to 51 m), Sai Van 6.4 m below the upper road deck of the ground module (29.6 m at mid-span); the drop is an estimate.
Ground is `dem_hk5.tif` (bare ground without decks). Outside Hong Kong it is `dem_30.tif` (buildings and viaducts removed); under viaducts it is lowered to a plane through the low points around the track only where it still stands more than 3 m above them.
River crossings outside Hong Kong take the deck level of the ground module (water level + flood reserve + ship clearance + girder; `src/ground/clearance.json`), matched by OSM way: the full level at documented bridges and on the West River, at most 22.5 m over other water of 90 m width or more, nothing on land or over canals (its interchange decks are stacked by rule); Jinhai Bridge 30.2 m, road and rail on one deck.

## Limits
- Outside Hong Kong almost all depths are estimated: OSM gives underground levels or platform levels for some stations, two depths are documented, the rest follows the rule.
  Expect errors of 5–10 m, and wrong order of lines at crossings where OSM has no layer. Tunnel profile between stations is a smooth guess everywhere, Hong Kong included.
- Deck widths are rule based except for a few mapped bridge outlines (q_deck 1).
- Where a viaduct or bridge lies below the terrain model, the terrain is too high there (coarse grid or buildings); cut the terrain, do not trust the overlap.
- Platform rectangles with q 2/3 are placeholders.
- Tracks that OSM stops short of a platform end (Sha Tin 1 and 4, Mong Kok East 1, some termini) end up to 8 m off the surveyed centre in the last metres.
- Estimated alignments (q 3), no track in OSM: GZ15, GZ19, GZ23, GZ26, SZ18, SZ21, HZ1, HQ1, Macau south and west lines (drawn as tunnel by assumption), HGZA, and the extensions
  FS2 west, SZ10 east, SZ11 north, SZ14E, SZ27 south and north, DG4 branch, SD east.
- Racecourse station has surveyed platforms and tracks but is not in the station list.
- Steep spots left (over 40 m of track): 南海 tram 2 ramp near 里水 (10 %), a tunnel link under construction at x −39700, y 39126 (13.5 %), AEL just east of Tsing Yi (5.1 %).
- 14 lines come from OpenStreetMap only and are not in the metro map network (`extra`): GZ8E, GZ24, FS13, FS3E, NZH, ZS1, THP2E, THP5, SZAPM, HKAPM, SSLT, SZBL, ZSL, GSHX. They have physical tracks but no line paths or stations.
- GZ8 north extension: station order follows the mapped alignment.

## Blocked hosts
None needed by this module.
