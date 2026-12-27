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
- Lands Department HKSAR, 3D Visualisation Map, individualised structure models (216 sheets, 238 MB): track beds of the above-ground Hong Kong lines; open data terms as above, attribution required.
- Interstation heights in Hong Kong: the project generated-hk-twin-game (its sources: Lands, Highways, Transport Departments of the HKSAR via DATA.GOV.HK, MTR open data, OpenStreetMap ODbL).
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
`tiledeck.py compare`: finished track against the measured track bed, every 20 m and per line. `steep.py`: gradients, steps and joins per system. `overlap.py`: tracks that lie above or in each other.
`hkcompare.py`: Hong Kong heights against those of the project generated-hk-twin-game.

## Hong Kong heights between the stations
Surveyed platform levels (LandsD) are fixed points. Between them the target is the profile of generated-hk-twin-game (`data/rail.hk`: train floor, HKPD; rail = floor − 1.1 m, msl = HKPD − 1.23;
trams and Light Rail `data/rail_profiles.hk`: rail head). Its author marks these interstation profiles as reconstructions, not survey, so they keep q_z 2 here. Cover, clearance and
gradient limits still apply on top. On the double-deck bridges the rail follows the real road deck point by point, inside the girder: Tsing Ma and Kap Shui Mun 6.2 m below the official deck profile (`src/ground/official_decks.json`: 51 to 70 m and 47 to 51 m), Sai Van 6.4 m below the upper road deck of the ground module (29.6 m at mid-span); the drop is an estimate.
Ground is `dem_hk5.tif` (bare ground without decks). Outside Hong Kong it is `dem_30.tif` (buildings and viaducts removed); under viaducts it is lowered to a plane through the low points around the track only where it still stands more than 3 m above them.
River crossings outside Hong Kong take the deck level of the ground module (water level + flood reserve + ship clearance + girder; `src/ground/clearance.json`), matched by OSM way: the full level at documented bridges and on the West River, at most 22.5 m over other water of 90 m width or more, nothing on land or over canals (its interchange decks are stacked by rule); Jinhai Bridge 30.2 m, road and rail on one deck.

### Track beds of the official 3D structure models
`railsheets.py` reads only the structure models (ids beginning with I) of every sheet that an above-ground Hong Kong line touches into `data/raw/rail/lsd3d/`; `tiledeck.py` takes the upward faces of the model
types 05 and 06, which proved to be the railway structures (own finding, the type list does not come with the data), and follows the lowest continuous surface under both rails, z msl = HKPD − 1.23. Tunnels are left out.
Rail = track bed + 0.22 m (assumed; at 20 platforms where both sources agree within 0.5 m the result lies 0.12 m above the indoor level in the median). These points are fixed points of the solver between the stations, as far as the gradient from the platforms can reach them (metro 3.3 %, main line 2.5 %, light rail 5 %); where several decks lie above each other the platform level decides which one belongs to the track.
A platform level is changed as a whole (all platforms of one level, one value) and only if track bed and indoor map differ by more than 0.5 m in the median, the tracks of the level lie within 0.3 m of each other, and the bed runs under at least 70 % of the platform, continues 100 m or more on both sides (or to the end of the track)
without a step, stays under 3 % and leaves 5 m above every carriageway below. Platform floor = platform surface of the model where it has one, else rail + 1.1 m. The platform then has `z` (new), `z_indoor`, `z_src` and
`qz` 0 (surface measured) or 1 (derived). All comparisons: `data/raw/rail/tilelevels.json`.
Changed floors, m msl (indoor map in brackets): Kwun Tong 18.49 (15.57), Ngau Tau Kok 13.91 (10.07), Kowloon Bay 14.26 (15.85), Shek Mun 14.14 (13.37), Ma On Shan 23.71 (23.13), Wu Kai Sha 23.94 (23.17),
Kowloon Tong East Rail 18.44 (17.87), Airport platform 1 16.87 (15.72); all derived, none measured at the platform itself.
Different by more than 0.5 m but not changed: University (+1.1 m, model ends 20 to 50 m after the platforms), Sheung Shui (+0.8, bed under 30 % only), Fanling 1 (+0.7; platform 2 +0.3), Sunny Bay 3 (−0.5; the other two within 0.5).
Not measurable in the models: AsiaWorld-Expo, Chai Wan, Heng Fa Chuen (platforms), Hung Hom, Kam Sheung Road, Lai King, Tai Po Market, Tai Shui Hang.
A bed that does not come down to the ground or join a mapped bridge is a cover and is ignored (Olympic). The profile Choi Hung to Lam Tin follows the bed and is less even than the straight lines used before. `tiledeck.py compare` prints track minus track bed per line.

Track minus track bed, m (5 % / median / 95 %):

| line | before | now |
|---|---|---|
| AEL | -8.94 / 0.49 / 6.82 | -0.36 / -0.00 / 0.12 |
| DRL | -0.31 / 0.24 / 0.62 | -0.11 / -0.00 / 0.40 |
| EAL | -1.89 / 0.09 / 2.74 | -0.78 / -0.00 / 0.31 |
| ISL | -3.75 / -1.69 / 3.21 | -0.17 / 0.00 / 0.15 |
| KTL | -3.89 / -1.48 / 1.69 | -0.16 / -0.00 / 0.26 |
| LR | -3.29 / -1.01 / 2.12 | -0.26 / -0.00 / 0.45 |
| SIL | -13.27 / -1.91 / 4.58 | -4.85 / -0.00 / 0.24 |
| SILW | -1.38 / -0.25 / 0.48 | -1.38 / -0.25 / 0.48 |
| TCL | -14.95 / -0.68 / 3.50 | -2.76 / -0.01 / 1.37 |
| TML | -11.16 / -0.61 / 6.14 | -0.31 / -0.00 / 0.26 |
| TWL | -8.56 / -1.79 / 1.99 | -0.20 / -0.01 / 0.12 |

## Gradients, curves and stacked tracks
Limits in the solver: metro 3.4 %, main line 2.2 %, high speed 1.8 %, light rail 5.5 %, tram 7 %, monorail 6 %; the 160 km/h metro lines GZ18, GZ22, GH and GZ18S are mapped as `rail` and have an assumed limit of 3 %.
Smallest vertical curve radius: metro 1500 m, main line 4000 m, light rail and monorail 700 m, tram 500 m (assumed). The Newton steps are damped place by place; afterwards gradient rows that are still broken get more
weight in three rounds, always less than an official platform level.
`steep.py` lists by system what is left: gradient over 50 m above 4 % (metro), 2.5 % (main line), 3 % (the 160 km/h metro lines), 6 % (light rail), 7 % (tram); steps over 0.5 m; joins of ways; dents → `data/raw/rail/steep.json`.

Left after the last run (planned lines included):

| system | track km | places over the limit | km | worst % | steps > 0.5 m |
|---|---|---|---|---|---|
| high speed | 3484 | 0 | 0.00 | 0.0 | 0 |
| sidings, depots | 3098 | 42 | 3.20 | 4.3 | 5 |
| main line without a service line | 2651 | 50 | 3.61 | 3.8 | 1 |
| GZ metro | 2517 | 49 | 7.10 | 4.6 | 1 |
| intercity | 2380 | 7 | 0.41 | 2.6 | 0 |
| SZ metro | 1969 | 9 | 0.53 | 4.2 | 0 |
| HK metro | 527 | 14 | 0.91 | 4.2 | 0 |
| FS metro | 458 | 1 | 0.06 | 4.1 | 0 |
| DG metro | 383 | 1 | 0.07 | 4.1 | 0 |
| track without a line | 208 | 13 | 0.78 | 7.5 | 0 |
| HZ metro | 128 | 0 | 0.00 | 0.0 | 0 |
| GZ tram | 84 | 19 | 1.36 | 6.6 | 0 |
| MO lrt | 64 | 5 | 0.35 | 6.3 | 0 |
| HK lrt | 63 | 7 | 0.47 | 6.5 | 0 |
| FS tram | 62 | 15 | 1.07 | 8.5 | 3 |
| HK tram | 51 | 6 | 0.43 | 8.0 | 0 |
| SZ tram | 39 | 6 | 0.46 | 6.6 | 0 |
| QY tram | 15 | 6 | 0.54 | 7.1 | 0 |
| ZH tram | 15 | 12 | 0.81 | 6.5 | 0 |
| HK apm | 13 | 0 | 0.00 | 0.0 | 0 |
| ZS metro | 10 | 2 | 0.14 | 6.3 | 0 |
| DG tram | 8 | 4 | 0.28 | 6.8 | 0 |
| GZ apm | 8 | 0 | 0.00 | 0.0 | 0 |
| SZ apm | 4 | 0 | 0.00 | 0.0 | 0 |

Two tracks of one or two lines that lie above each other outside Hong Kong are separated by at least 6 m (`overlap.py`, list with position, length and source in `data/raw/rail/stacked.json`). The order comes from the OSM layer;
without it the line keeps the order of the neighbouring line or of its next section, and where nothing is known the first direction is put on top (`src` = default, marked, not a fact). Laojie: SZ3 has layers −2 and −3,
the order of SZ1 is taken over from SZ3 and is estimated.
`unstack.py`: where OSM has one way for both directions, the second direction gets its own track: SZ1 Laojie to Guomao, SZ3 Laojie and SZ2 Hubei (stacked), SZ6B near 中大 (side by side, 4.4 m, estimated) → `data/raw/rail/stack.json`.
Closed ways tagged as platform, station or building are no longer read as tracks (56 outlines).

### Platforms of another railway
OSM platforms are matched to lines by position, so a main line station above or below a metro station used to give its platforms to the metro line. `export.py` leaves out a platform whose long axis crosses the own track at more than 60°,
and a metro platform longer than 400 m: 36 entries, 16 line-stations (Guangzhou East, Foshan West, Guangmingcheng, Huiyang, Cultural Park and others, none in Hong Kong). Where nothing else is mapped the platform is drawn by rule (`q` 2 or 3).

### Stop positions
`stopfix.py` runs after the export and edits only `stations` and `paths`. Long straight tracks have few mapped vertices, and the stop used to go to the vertex nearest to the station, up to 2 km away. It now goes to the nearest point of its own
track to the station point mapped in OSM (limit 120 m on main lines, 250 m on metro and tram; only if the track passes within 150 m of that point). Exceptions are tables at the top of the file: a stop removed (Fozhao on the Zhuhai-Zhaoqing line),
two stations split (Nanhai University Town, Bijiang), stops of partly mapped tracks (`off_track` true: the stop is at the station or at the end of the other direction, the drawn track is not). Report: `data/raw/rail/stopfix.json`.
Still over 400 m from the station point: separate complexes (Guangzhou South, Bao'an, Xixiang, Qianbao, Shenzhen Bay, Jihua Park, Xintang line 28, Dongping line 28) and tracks not mapped up to the station (Zhaoqing East HZZ, Xili HSJ, Guangzhou stations GZL). Fangshi has no mapped point; its position is estimated.

### Line ends that stopped short
`addlink.py` runs after `stopfix.py` and appends new line tracks at the end of the arrays; existing vertices and track numbers stay. Mapped in OSM but given to no line before: North Island Line from the Tung Chung Line platforms through the overrun tunnel and
Tamar (mapped as proposed; the height is estimated by rule, 7.5 m above the East Rail Line and 9 m or more above the Tsuen Wan Line where they cross), second Guangzhou-Shantou track into Xintang, the Guangzhou to Guangzhou South link at both ends (in the south over the high-speed main line to its platforms).
Estimated (`q_xy` 3): second track of the Nanhai tram 2 extension, mapped as one line, 4 m beside it; Northern Link spur between the junction and San Tin, on the tracks of the main line with an interpolated height (there the second main line track lies up to 7 m higher).
The Guangzhou link is not mapped up to Guangzhou Railway Station: its track runs on towards Guangzhou Baiyun, the stop stays 1.2 km west of the station. `swap_staging.sh` publishes a trial result from `data/staging_rail`. Report: `data/raw/rail/addlink.json`.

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
- Track still away from the measured bed: South Island Line bridge over Aberdeen Channel (up to about 5 m too low, the indoor level of Lei Tung allows no more), Airport Express and Tung Chung Line beside Tsing Yi
  (both levels drawn on one line in OSM), Tung Chung Line near Tung Chung East, City One to Shek Mun (1 to 1.6 m).
- Main line bridge over the West River near Jiangmen: 25.8 m, about 3 m below the deck level of the ground module.
- 56 of 113 stacked runs outside Hong Kong have the default order. Not separated: tracks without a line beside or under a line track (yards, unbuilt links), listed in `data/raw/rail/overlap.txt`.
- Steep spots left (over 40 m of track): 南海 tram 2 ramp near 里水 (10 %), a tunnel link under construction at x −39700, y 39126 (13.5 %), AEL just east of Tsing Yi (5.1 %).
- 14 lines come from OpenStreetMap only and are not in the metro map network (`extra`): GZ8E, GZ24, FS13, FS3E, NZH, ZS1, THP2E, THP5, SZAPM, HKAPM, SSLT, SZBL, ZSL, GSHX. They have physical tracks but no line paths or stations.
- GZ8 north extension: station order follows the mapped alignment.
- West of x = −150 km some tracks run on for up to 6 km beyond the data edge; their heights there rest on terrain values of the edge cell and are not valid. In the rotated sheets this shows no railway: in the visible strip (x −158.5 to −150 km, y −88 to −46 km) OSM has none.
  The nearest one, Jiangmen to Zhanjiang, leaves the data area at y = −88.2 km, about 5 km below the page edge. `edgerail.py` would continue it once a wider terrain model is wanted there; it is not part of the pipeline.
- Hong Kong ground repaired on 26 Dec 2026, 20:14 UTC (docs/terrain.md). `reground.py` brings the ground column of the changed points and the height of the Peak Tram up to date without a rebuild; it is not part of the pipeline, a rebuild from `zprep.py` on reads the new ground itself.
  Peak Tram: smooth, always rising curve near the new ground between the two stations, estimated (q_z 2), at most 0.55 steep in the part recalculated. The 5 m official ground has jumps of 5 to 10 m along the line, so the track lies up to 6 m below and 8 m above it at single points (90 % within about 4 m).
  Report: `data/raw/rail/reground.json`. Other surface tracks, viaducts and tunnels keep their heights.
- Ground outside Hong Kong repaired on 26 Dec 2026, 23:24 UTC. `reground_main.py IN OUT` brings the ground column up to date (1,892 points of `rail_phys` by more than 1 m, on viaducts with the rule for ground below decks) and shifts railways at grade by the mean ground change over 700 m, which is what `zsolve.py` would do.
  Checked: 1,521 points with a ground change of more than 1 m within 7 m, of which 232 at grade, 614 in tunnel, 675 on viaducts, 8 portals; no tram, light rail or depot track at grade among them. Lowered: 1,300 points by at most 1.34 m, 25 of them by more than 1 m. Tunnels, viaducts and all of Hong Kong are unchanged.
  Of the 232 points, 146 lay more than 1.7 m above or below the ground before and 147 after: conventional railways run level through hilly ground, and the terrain there knows no cuttings or embankments. 1 to 2 % of all railways at grade outside Hong Kong differ by 8 m or more for the same reason. The map draws an embankment where the track is higher and lays it on the ground where it is lower.
  Report: `data/raw/rail/reground_main.json`; changed map tiles: `reground_main_tiles.json` (none in the overview or a city sheet, two in the wall grid).
- Depth order at four interchanges in Guangzhou corrected on 27 Dec 2026 (`levelfix.py IN OUT`, after `reground_main.py`; not part of a full rebuild, run it again after one). The track layer in OSM had decided the order against the mapped platforms. Storeys now:

  | station | upper | lower | evidence |
  |---|---|---|---|
  | Gongyuanqian | line 1, second storey, rail -5.6 m | line 2, third storey, -12.5 m | platform levels in OSM |
  | Cultural Park | line 6, third storey, -18.9 m | line 8, fourth storey, -25.8 m | platform levels in OSM |
  | Caihong Bridge | lines 11 and 13, second storey, -11.7 m | line 8, third storey, -18.6 m | platform level of line 8, platform layer of lines 11 and 13 in OSM; Wikipedia, read through a search |
  | Jiahewanggang | lines 2 and 3, second storey, -5.1 m | line 14, third storey, -12.0 m | track layer in OSM and Wikipedia, read through a search; the mapped platform level of line 14 says second storey |

  The order is supported by sources, the metres follow the storey rule (2 + 6.9 n below ground). Between the stations the tracks return to their old height on a smooth curve, at most 3.5 % steep; platforms of all other stations keep their height. The Guangzhou-Foshan extension under construction gives way at Caihong Bridge (up to 3.3 m). At the corrected crossings the rails lie 6 m or more apart.
  In use since 27 Dec 2026, 02:51 UTC, together with the ground correction above.
  Report: `data/raw/rail/levelfix.json`; 4,097 points with old and new height: `levelfix_points.tsv`; map tiles: `levelfix_tiles.json`.
- Planned lines in Hong Kong: OSM draws South Island Line West and the East Kowloon line outside their one mapped tunnel as bridges, but the estimated heights ran through hills. `tunnelfix.py` (in the pipeline after `addlink.py`) makes a tunnel of every viaduct
  that lies more than 3 m in the ground on both tracks, with portals where the ground opens. Four places, 57 to 176 m long: SILW near 44415,-69400 (tunnel lengthened) and 44375,-69780, EKL near 55695,-65215 (tunnel lengthened) and 53700,-62665. These tunnels are estimated and differ from OSM; heights are unchanged.
  Left as viaduct: one of the two EKL tracks near 55625,-64290, up to 6.8 m in the ground over 120 m (the other track runs 30 m beside it, above ground). List: `data/raw/rail/tunnelfix.json`.

## Blocked hosts
- zh.wikipedia.org (station pages with platform layouts); not replaced by another site.
