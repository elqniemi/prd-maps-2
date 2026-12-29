# Module carto

Names, sheets, frames, A0 panels and the offline viewer. Code: `src/carto`. Finished products: `out/final`, `out/viewer`. Working files: `data/tmp_carto`.

## Steps
```
src/carto/setup.sh                                   # drawing library into data/tmp_carto, once
SLOT_SHORT=1 SLOT_MEM=1500 src/common/slot.sh python3 src/carto/gather.py      # all names → data/derived/carto_*; after a change of OSM extract, rail.json or models
python3 src/carto/islands.py                         # islands, bays and channels mapped as areas → data/derived/carto_isl.parquet; after gather.py; needs osmium-tool
src/carto/run.sh sheet.py info                       # sheets, windows, sizes
src/carto/run.sh sheet.py tiles                      # tile lists for the renderer → src/carto/products/tiles.json
src/carto/run.sh sheet.py place NAME [L|R|Q]          # labels of a sheet, all runs or only those named, → data/tmp_carto/sheets/NAME/labels.jsonl
src/carto/run.sh sheet.py panel NAME MODE NIGHT PLANNED B3|all    # parts instead of panel: the sheet cut into 2 × 2 at full resolution
src/carto/run.sh sheet.py whole|overlay|png NAME MODE NIGHT PLANNED ;  sheet.py jpg NAME MODE NIGHT PLANNED PX      # PX = longest side
src/carto/run.sh faults.py NAME…                        # names off their own place; exit code 1 if there are any
src/carto/run.sh move.py NAME RUN 名…                    # moves only these names of the run L, R or Q; `+ all` or `+ 名…` adds missing districts; then sheet.py place NAME X
src/carto/run.sh offrib.py write ; lasttags.py          # wall only, after its placement: building names off the ribbons (L), two direction tags without room (R); then sheet.py place wall X
src/carto/run.sh missing.py NAME ;  overlaps.py NAME…   # stations without a name; names that cover each other
src/carto/run.sh flat.py PRODUCT.json K MODE NIGHT PLANNED out.png [X Y W H]    # draft on plain ground before the picture exists; where.py gives the window of a station
src/carto/run.sh frames.py out.jpg NAME MODE NIGHT PLANNED WIDTH                # frame, legend and credits alone
src/carto/run.sh view.py NAME MODE NIGHT PLANNED X Y W H out.jpg [scale] [nolabels]  # picture with labels for a window in mm
src/carto/finals.sh names|jpg|sheets|panels NAME ["MODES"] ;  finals.sh overview    # all finished products of a sheet, in this order
src/carto/run.sh sets.py NAME NIGHT "L 1,R 1" A1,A2,… SUFFIX    # A0 sheets of up to two editions (MODE PLANNED) in one pass, one PDF per edition; replaces panel and merge.py for all sets
src/carto/run.sh made.py [WORD …]                       # finished files whose tiles were exchanged since they were drawn, page by page
src/carto/run.sh made.py equal WORD TILE.jpg            # an exchanged tile that was compared and looks the same: the files with WORD in their name stay valid
src/carto/run.sh seat.py [write] wall overview               # shows (or corrects) counties and districts that stand twice in lists placed before the rule below
src/carto/run.sh free.py [write] guangzhou                   # shows (or moves) station names and direction signs that stand on landmark models; needs the height maps, run after `sheet.py place`; `far=MM` and `SHEET:NAME,NAME` limit it; join afterwards with `sheet.py place SHEET X`
src/carto/run.sh rename.py NAME … | FILE.jsonl …          # today's corrections of clean.py and names.json in finished lists; no other name moves; join afterwards with `sheet.py place SHEET X`
src/carto/run.sh relabel.py STORED.pdf OLD.jsonl OUT.pdf   # the same names in a finished PDF, without tiles; OLD.jsonl = the joined list the file was made with
src/carto/run.sh relabel.py picture FILE.pdf OUT.jpg       # 8000 px picture of a whole sheet from its PDF
python3 src/carto/take.py NAME                             # new tiles of the renderer into out/tiles, the old ones kept in data/tmp_carto/oldtiles
python3 src/carto/tilecheck.py NAME [OUT.png]              # before that: places where new tiles differ outside the boxes of the renderer's table
bash src/carto/city.sh NAME                                # all 24 print files of a city sheet
bash src/carto/overview.sh                                 # all print files of the overview
bash src/carto/joint.sh                                    # wall: corrected names and exchanged tiles in stored files, one read and one write per file
bash src/carto/viewer_sheet.sh C0,C1,R0,R1                 # a city sheet into the viewer
src/carto/run.sh merge.py out/final/NAME/panels_… [MB]   # joins single panels into PDFs below that size, 190 without a number; finals.sh takes 5000, one file per edition
src/carto/wall.sh SECTION small|viewer|set MODE NIGHT [PLANNED]     # the wall, one of five sections of three panel columns; its tiles may go afterwards, then sheet.py jpg wall … 8000
src/carto/make.sh viewer
```
NIGHT and PLANNED are 0 or 1.

| MODE | picture | network |
|---|---|---|
| L | cut-aways | ribbons |
| L0 | without cut-aways | ribbons |
| R | cut-aways | no ribbons, tunnels as faint tubes, direction tags |
| R0 | without cut-aways | tunnels as faint tubes, no direction tags or arrows, few names |
| RX | cut-aways | like R0, no names at all; files end in `nolabels` |

## Files
| file | content |
|---|---|
| `products/sheets.json` | sheets: title, scale, paper, number of panels, centre of the window (page km), margins |
| `products/layers.json` | folders of the rendered grids; `far` = coarser grid used where a tile is missing |
| `products/tiles.json` | tiles to render, one common origin u0 −157286.4, v0 104857.6 |
| `gather.py` | collects names from OSM, Overture, rail.json, landmark models and the metro map |
| `islands.py` | names the point extract lacks because the feature is an area; six positions and names by hand (`BY_HAND`) |
| `place.py` | placement; writes the display list |
| `clean.py` | corrects and sifts the mapped names before every placement (sheets, wall, overview, viewer) |
| `names.json` | single corrections: "Chinese\|name in the source" to the right second name, or `null` for the Chinese name alone; one part for the mainland, one for Hong Kong and Macau, because the same Chinese name stands on both sides. The side of a finished label is read from its letter forms |
| `repic.py`, `overlay.py`, `need.py` | exchanged tiles in stored PDFs of panels. The picture blocks that show a changed tile are made with the old and with the new tile; the old one must be in the file byte for byte, then the new one takes its place. All other pictures stay untouched. Every block is made in both colour settings of the JPEG, because it is not known which one the stored file has. A night block that is not there byte for byte (its day picture was renewed after printing) is found by its look: means of 32 × 32 px within 12 of 255, every other block at least 40 away. Called by `joint.sh`; the blocks lie in `data/tmp_carto/joint` and may be deleted when the files are written |
| `rename.py` | brings finished lists up to date; a longer name that would touch a neighbour gives way to the Chinese name alone. `signs()`: of direction signs of one station with the same line, text and direction within two sign widths one stays, and a leader line goes with its sign (also used by `place.py`) |
| `relabel.py` | names, halos, plates, leader lines and frame of a page are vector drawing after its last picture. That part is drawn from the old list first and must equal the stored page step for step, otherwise nothing is written; then the new part takes its place. The picture objects are copied as they are and compared by check sum |
| `check.py NAME…` | test of finished lists: a name for every station in every edition, characters missing in the font, names twice within 650 m |
| `home.py` | own place of large names: outlines or mapped points, and how far a name may stand from them; builds `data/derived/carto_home.pkl` |
| `faults.py`, `move.py` | test of the finished lists against `home.py`; correction of single names, log in `data/tmp_carto/moved.txt` |
| `lift.py` | dark line colours at night: below a contrast of 3 : 1 to the night ground the colour gets lighter, hue kept; ribbons, badges, tags, legend; every sheet but the overview (white edge) |
| `tiles.py`: `steel()` | editions without lines, by day: the grey tubes of high-speed lines not yet open take the dark colour of the line, otherwise they vanish on the grey city |
| `keys.py` | legend samples of open, under construction and planned lines, drawn like the network layers of the same edition; ratios (pieces, gaps, edges, white fields, tubes) taken from `src/renderer/src/symb.rs`, to be changed together with it. Editions without lines: track and border of a direction sign |
| `wall.sh` | the wall section by section: small copies (`data/tmp_carto/small`) for the picture of the whole wall, viewer levels, panels |
| `merge.py` | joins single panels into one PDF per edition and sets TrimBox (A0 sheet) and BleedBox (3 mm more); stops without writing when pages are missing or a .part file lies in the folder |
| `sets.py` | sets of A0 sheets as one PDF: one thread stacks the picture, another writes it as JPEG blocks straight into the file; several editions share the tiles they read. TrimBox and BleedBox are set |
| `made.py` | every PDF and picture of `sets.py` and `sheet.py` leaves a record in `data/tmp_carto/made`: page, tiles and line layers used, their size, time and check sum. `made.py` compares it with the tiles as they are now; tiles that are not on the disk are passed over. Tiles exchanged during the run are reported at once |
| `offrib.py`, `lasttags.py` | last corrections of the wall's lists |
| `quiet.py` | the few names of R0 on city sheets and the wall |
| `draw.py`, `text.py` | draws the display list with skia; fonts, colours for day and night |
| `tiles.py` | reads the page grid, stacks network layers; on the wall it softens the 1.6 m/px grid towards the 3.2 m/px grid and matches their brightness (constants from `src/renderer/farseam.py`) |
| `sheet.py` | frame, title, scale bar, north arrow, attribution, panels |
| `viewer/` | pyramid builder and viewer (plain JavaScript, no libraries); `dummy.py` makes small test grids, used with `CARTO_LAYERS=…/layers.json` |
| `seam.py` | crop around the change from 1.6 to 3.2 m/px |

## Placement
One placement serves all modes and both lights; every label carries the modes it belongs to. Labels are placed one after the other by priority on an occupancy grid (0.3 mm): cut-aways and markers block, ribbons cost,
other labels block. Order: large landmarks' roofs, exits and platforms (to 1:10,000), cities, stations, direction tags (to 1:50,000), then all other names by rank. A name whose place is hidden by a building or hill (height map `_z` of
the renderer) is left out; exits behind buildings are drawn dimmed. A building drawn as glass while stations are open has a lighter name at its foot in L and R and its usual name at the roof in L0 and R0; names of removed buildings are left out in L and R. Labels that exist only with or only without openings do not block each other. Sizes in mm and lowest rank per scale are in table `KIND`.
Stations at 1:50,000 and smaller: large interchanges first, then city names, other metro and rail stations, then trams, light rail and future stations. A metro station without room gets smaller type, a longer line, then the place of a
neighbour that finds another one, at last its Chinese name alone; trams and light rail may stay without a name. Best-known towers (`LAND`) are named on every scale if there is room.
Overview (`anneal.py`): all station names are placed together. Each station gets a list of places (type size, side, leader up to 11.5 mm that touches no name or foreign marker and crosses at most one ribbon); simulated annealing with a fixed seed looks for the cheapest
choice on the whole sheet, then important names without room take the place that costs their neighbours least. Classes: 3 interchanges, high-speed stations, line ends, well-known stops (`KNOWN`), never left out; 2 other open metro stations; 1 trams, light rail, future stations. A name stands in both languages
or not at all. The program prints `important without full name`, which has to be empty. Districts and quarters are set in small spaced grey type there. Large islands and waters are placed on open water where they cross no line.
Markers: one per station, drawn here and not by the renderer: circle for one stop, white capsule with dark edge along the stops of a complex (planned stops only in planned editions). Stops more than 450 m apart are not joined. No marker over a shown opening.
Openings: every `data/stations/mesh/*_cut.json`; the station is found by its slug in rail.json, otherwise the nearest one within 200 m. Tags take position and termini from the renderer's `anchors.json`, before that exists from rail.json; up to two termini per direction, ring lines show the next station.
Wall, editions with lines: streets, stacked streets and bridges are blocked on ribbons, area names pay for touching one, a district without a clear place is looked for on a grid around its middle. Ponds, blocks, gates, docks and car parks whose name is only a number are left out (`NUM`, `calm()` in `place.py`). Direction tags of interchanges are placed before the station names and may stand up to 9, then 14 mm away; all others up to 5 mm. Light rail stops may stay without one.
Names of mapped areas (parks, water, campuses …) at 1:20,000 and larger: the place where the text covers most of the area's own open ground, judged from its outline and the renderer's height tiles; without tiles only the outline counts, so sheets are placed again once the tiles exist. Parks of 50 m radius and more come before buildings at 1:5,000.
City sheets are placed twice, because the lines editions carry larger station plates: L and L0 (`lines` in `sheet.py`: names 1.5 times, interchanges 1.7 times, ribbons 3.8 mm), R (metro stations 1.25 times). The third run, Q, makes R0. `modes` in `product.json` is the mask of the run; the lists are joined.
R0 (`quiet.py`): districts and quarters, islands, bays and straits, one summit per massif from 195 m, stations as a dot with a small name. Nothing stands on a landmark model; quarters go where few houses are higher than 14 m; a station name without room beside its dot moves up to 31 mm away on a thin line. On the harbour sheet names and their halo cover 1.4 % of the land.
Famous buildings (`famous()`, to 1:10,000: hand-made landmark models with a name, `LAND`, `FAME`) are placed right after the large names; one without room at its usual place stands up to 68 mm away on a line, in smaller type if need be; each group of editions is served on its own. The log lists those without a name. City sheets then name quarters and every street of more than 350 m once, down to 68 % of the size, before the houses.
Stations on city sheets go down to half size and up to 64 mm away before they stay without a name.
Counties and districts are in OpenStreetMap twice, as `place=city` at the town centre and as `place=county` in the middle of the area. The map names them once: `seats()` in `place.py` drops the area point when a town centre of the same name lies within 40 km, and the centre takes the higher rank. Different places that share a name stay.

Own place (`home.py`, used by `place.py`, `quiet.py`, `move.py` and `faults.py`): water names stand inside the mapped outline or within the width of the channel, otherwise at most 150 m or 6 mm from the mapped point, whichever is more. Quarters, towns and districts stand on land inside their own boundary; without one they are never nearer to another quarter than to their own and at most 400 m (quarter) or 800 m (town) away. Names set by hand are exempt.
`CARTO_LAYERS=FILE` takes another layer list than `products/layers.json`, for example that of `overlay.py`: new tiles are used while the old ones are still in `out/tiles`.

`sheet.py` runs `faults.py` before every print, picture or overlay with names and stops on a fault; it looks again only after the lists, the rule or the accepted names have changed. Names checked by eye and accepted are in `data/derived/carto_accept.txt`, one per line: sheet, run, name.
Large names avoid landmark models and stay within 75 to 90 mm of the middle of their quarter.
Area names for reading at a distance (`areas()`, city sheets only): large, spaced, half transparent, glow by day; steps 62 mm (parts of the city, table `AREA`), 40 mm districts and towns, 25 mm main quarters (those with a metro station of the same name, and `AREA_UP`, without `AREA_DOWN`), 19 and 15 mm other quarters; main waters 46 mm in blue, not crossed by lines, rivers on one straight line along the water (`slant()`). They keep clear of stations, exits and openings and 50 mm away from a plate with the same name; without room they shrink to 82 and 68 %. The smallest step is 12.5 mm. Districts, large bays, straits and islands also take part.
The same name in two classes within 1.5 km stands once (`twins()`, order of the classes in `FIT` and `CLS`): a large area name wins; passes, bays and rivers keep their own class; a summit whose name goes keeps triangle and height. Stations are not touched. The log lists the names.
Overview, two runs. L: see above. R (`thin`): cities, districts, main towns, large waters and islands, few summits, airports, large railway stations; every other station is a 1 mm dot without a name. City, district and town names stand on no dot (`between()`), cities beside their dense centre (`COAST`, `PLACE`). A district is mapped twice, at its seat and at its middle; the place with more stations stays (`once()`). In L a district without room at its place gets smaller letters between the lines, nearer to its own middle than to that of any other district; `SEAT` holds places set by hand.
Stations whose lines are all `in_service: false` in rail.json count as under construction in every edition (`rail()` in `place.py`): grey dot or marker (`mark`, `markc` in `text.py`), softer name, in the editions without planned lines too.
At night the small names of the city sheets have 60 % of their brightness (colours ending in `q` in `text.py`), quarters 80 %; large names, stations, badges, tags, platform numbers and road shields keep theirs. `NUDGE` moves single large names by hand.
Direction tags that find no room near their arrow go farther away on a line, then smaller and up to 60 mm away. Termini: every path of the line that leaves this way, and the branches it reaches (`THROUGH`: 羅湖 / 落馬洲, 珠海 / 江门); main terminus first. Tags stand only at arrows inside the sheet. Each exit letter appears once per 90 m.
Exits: street-level exits of `data/stations/<slug>.json`, otherwise the mapped entrance. Platform numbers stand on the platform a few metres behind its edge, up to two per edge, not where a train of the cut-away stands. In R the tags follow the arrows of the cut picture, in R0 those of the
uncut picture. After placement the program counts names, boxes and lines that lie over a shown opening (`over openings`, should be empty; numbers and tag lines are exempt).
Every name keeps its distance to the frame: large names 16 mm, R0 12 mm. Fairways (…航道) are set at 19 mm, seas and rivers larger (`AREA`, water code 1 to 3). On the Macau sheet 澳門半島 and 珠海 are the largest names on land.
The result does not depend on chance: same input, same labels.

Display list: one JSON object per line, `{k kind, m modes (L 1, L0 2, R 4, R0 8), pl (1 only with planned lines, 2 only without), id, r rank, b box, p primitives}`, unit mm on the page, y down.
Primitives: `t` text, `g` text along a line, `r` rectangle, `c` circle, `l` line, `p` polygon. Colours are names from `text.py` or hex values. Halos of large half-transparent letters are filled as well as stroked (`H()` in `draw.py`), otherwise the outline shows through the letter.

## Names
`clean.py`: straight apostrophes in Latin names, middle dots, control characters; characters missing in the font are taken apart or the name is dropped; known misspellings and outdated names (`SPELL`, `WHOLE`, `WHOLEZ`), one spelling for 啟德, 歌連臣角, Shau Kei Wan; house numbers written twice. Left out: tunnels and underground water, streams with numbers or 左源, 右源, 支, site and sales offices, barbecue sites, portals, toilets, projects under planning, lower-case descriptions, climbing rocks and pillbox codes. A building whose English words all belong to a known name within 20 mm is a second entry of the same thing and is dropped.
`sheet.py` stops when the size or origin of a sheet no longer fits the one its name list was placed for; the names must then be placed again. `CARTO_LEAN=1` renders without storing toned night tiles in `data/tmp_carto/graded` (slower, less disk).

Traditional characters in Hong Kong and Macau, simplified on the mainland, as mapped. English only where a source has it; nothing is translated or transcribed here, so many mainland streets and buildings carry Chinese only. Numbered parts of a complex (`pair()` in gather.py): numbered in both languages = official name kept (太古廣場六座 Six Pacific Place); number in one language only, or one of many towers of an estate = name of the whole in both. Generic parts (二期, 南塔, 教学楼 …, `_PART`) and names already written for a station are left out. Eight railway stations are written in full as on the station plates (`FULL`: 广州南站 Guangzhou South Railway Station …). `LINE_EN` gives lines one English form for the same Chinese part (穗深城际南延 as 穗深城际: Guangzhou–Shenzhen Intercity South Ext.). Lines without a code in rail.json get one in `BADGE`; the lines of Macau show their name, second language in small type. Bare block numbers and descriptions of towers whose name is unknown are left out. Numbered fish ponds ("11號塘") carry no name on any sheet (`POND` in place.py). Station buildings that the land register names like the station ("港鐵羅湖站") are left out too, the plate says it (`STN`).
Spellings of the sources are corrected in `clean.py` (`SPELL` words, `WHOLE` full names). 湾仔 in Zhuhai is Wanzai in every name (Wanzai Port, Wanzai South Road, Wanzai Seafood Street; one source writes Wanzi); 南湾南路 has no English name, because the source gives it that of 湾仔南路.

Second names, further rules: 社区 areas have the pinyin alone, without Community or Neighbourhood; on the mainland Cantonese and old postal spellings are left out except Longxue Island and Huangmao Island; a misspelt proper name goes, a misspelt plain word is corrected. A name that is only that of a street is not used for a park, hotel or estate. A bracket at the end of a second name is cut, one inside it stays (`bracket()`: Pui To Road (South) Rest Garden). A quarter called like its larger neighbour with 中心, 市中心, 中, Central or Town Centre is left out within about one text width of it (`twin()`); so are Hong Kong new towns with 市 beside the plain name, except 錦田市 and 廈村市, and 荃灣市 on the wall. Station names do not count.

## Sheets
Band under the picture (152 mm on city sheets, 150 mm overview, 330 mm wall): title (city sheets the city or district, 珠江三角洲 Pearl River Delta in a small line below it), lines with a stop or at least 60 mm of track inside the sheet (badge, names; grouped by city; samples of open, under construction, planned), scale, north arrow, attributions (Hong Kong sources only on sheets that show Hong Kong).
Sheet picture = whole pixels of the grid. File names of panels: edition, row, column (`hk-harbour_R_planned_day_A1.pdf`). Panels: A0 trim, 10 mm paper around it, 3 mm bleed, crop marks and panel number (row letter, column number) outside the trim. Neighbouring panels are cut from the same pixels and vectors. The wall is printed in five sections of three panel columns, each in two files (rows A to C, D to G); every section carries the attributions in the lower margin of its first column. Section N needs the tile columns named in `wall.sh`.
Wall map: tiles more than 11 km from every line and station are rendered at 3.2 instead of 1.6 m/px. Overview is 1:110,000 because the network does not fit on 4A0 at 1:100,000.
Whole-sheet PDFs: picture as JPEG blocks of 2048 px, quality `CARTO_Q` (91), full colour resolution only in blocks with ribbons or tracks; names and frame are vectors.
Grading (`grade.py`, values in `products/grade.json`): overview at full strength, wall at a third, city sheets none; the renderer's tiles are not changed. `run.sh grade.py prep overview` builds the reduced fields (1/8: night glow of 200 m and 1 km, day relief from the elevation model, water) in `data/derived/carto_grade/overview` and must run again after new overview tiles; the wall uses the same fields. Order: picture, grading, ribbons (thin dark edge at night), names. Water comes from the renderer's `_w.png`. Container and port yards of the ground data (class 20) are dimmed by 40 % at night and turned from orange to pale amber (`ports`), overview only.
City sheets (`products/grade_city.json`): day unchanged, night a light version: more light from lamps, windows and signs and a narrow glow, dark land and water as rendered. `dense`: on the named sheets the busiest quarters get more light and a stronger glow. A group has a place, strength and colour of its own: warm and coloured in Hong Kong, gentler and neutral white in Guangzhou and Shenzhen. The field is the density of shop signs (`signs.npy`) and of offices above 60 m, smoothed over some 300 m; `spots` adds single places. Floodlit sports grounds are dimmed there. `CARTO_DENSE=0` switches it off for comparison.
Lines editions of the overview (`products/grade_lines.json`): after grading the ground is calmed (night: light 55 %, half the saturation; day: 65 % saturation, 80 % contrast; water keeps its colour) and at night the ribbons light their surroundings in their own colour. Wider ribbons come from the
renderer's folders `lines2` (`net` in `layers.json`, night) and `lines2d` (`net_day`, with a dark edge): metro 1.6 mm, high-speed and intercity rail 0.9 mm below everything else. The editions without lines use `real2` (`tracks`): thin tracks, translucent below ground, solid on the surface. Their opacity follows the contrast of the line colour to the city (`trace()` in `tiles.py`: 0.5 to 0.76), also on the city sheets.
City sheets take their wide ribbons from `out/tiles/city/net` (without openings) and `net_cut` (`net`, `net_cut` in `layers.json`); without these folders the ribbons of the base and cut tiles are used.
R0 and RX take the tubes from `bare` and `bare_cut` (no direction arrows). `final` in `layers.json` lists the finished sheets of the city grid (first and last column, first and last row); `sheet.py` stops when a city sheet has cells outside, because their ribbons would be the thin ones of the first run. There both folders and `net_cut` are used as they are. Elsewhere strength and hiding behind houses come from `ghost` of the same tile (`plain()`), because the first run was drawn without houses, and `net_cut` is not used. A ribbon layer missing in `net_cut` is taken from `net` with a warning in the log.
Missing tiles are filled with a flat colour. `shenzhen-xl` (6×3) is `shenzhen` (6×2) with one more row in the north; both use the same tiles.

## Viewer
Overview levels carry the calmed picture, the wide ribbons and the thin tracks as separate layers (`Layers.split`), so that every switch shows the same picture as the printed edition.
Open `out/viewer/index.html`, no server and no network needed. Tiles 512 px, level 0 = 0.4 m/px, each level twice as coarse; coarser levels come from the finer one where nothing was rendered. Names are placed separately for each level and
drawn as text at screen size; levels 2 and 3 are placed in blocks of 40 and 80 km, only where there are pictures, kept in `data/tmp_carto/viewer/blocks` and placed again only when a height map inside has changed (`NAMES_NEW=1`: all again); an interrupted run goes on where it stopped; destination signs stand only on levels 0 to 3; coarse levels carry fewer kinds of names (table `SCR` in `place.py`). At the coarse levels Lines and Real city without cut-aways have name lists of their own, the latter with the few names of R0; direction arrows are a separate layer shown only in Real city with cut-aways and labels. Switches: day/night, lines/real city, cut-aways, planned, labels (off: names and station markers both gone, ribbons stay in Lines). Click on a station: its plate, drawn 4000 px wide from the PDF in `out/stations` if it belongs to the finished series (newer than `data/stations/plates_since`), or its lines and termini if there is no plate. Search: stations, places, landmarks.
Keys: arrows, + and −, / for search, Esc. The address keeps position and switches. `VIEWER_OUT` sets another folder.
Format of the tiles: pictures are AVIF, quality 48, speed 8, one thread (Pillow has it built in); see-through line layers are WebP, quality 86. Pictures built before 27 December 2026, 17:35 UTC are WebP (72 or 80) and stay so until their tile changes; a rebuild from nothing gives AVIF throughout. `data/meta.js` lists all tiles (`ix`) and those in AVIF (`av`), so the page never asks for a file that is not there. A browser without AVIF gets one line of text. `VIEWER_Q` sets the AVIF quality.
`build.py thin`, after `coarse`: the finest pictures of open water are left out where day and night differ from the enlarged next level by at most `THIN` (16 of 255, 99.9 % of the pixels), no line layer or opening lies on them and that level was made from them; the page enlarges the coarser picture there. `data/tmp_carto/viewer/thin_*.json` names them. `VIEWER_FREE` (GB, 5): the pictures stop when less disk is free, the next call goes on.
Order for one city sheet: `VIEWER_BOX=… build.py tiles city`, `coarse`, `labels 1`, `labels 0`, `thin`, `fonts`, `app`. `labels 0` needs up to 7 GB on the largest sheet. Levels 0 and 1 have one block of names per sheet, taken from the rectangles in `final` in their order, so a sheet beside a finished one leaves the block of that one as it is, even when its tiles are gone.

Names stand in Chinese and in Latin letters only (`script()` in clean.py): words of another script behind a Chinese name go, a second name in one is left out. This holds for all sheets, the wall, the overview and the viewer.

Order for a section of the wall: `VIEWER_BOX=C0,C1,0,99 build.py tiles wall`, then `tiles wall_far` (the outer area at 3.2 m/px has its own columns, half as many; without this step the coarse picture shows there), `coarse`, `labels 2`, `labels 3`, `thin`, `fonts`, `app`. Two processes may run at once on different columns.

## Sources
Listed on every sheet and in the viewer (`CREDIT` in `sheet.py`); details in the docs of the modules. GlobalBuildingAtlas is CC BY-NC 4.0: products that show it are for non-commercial use.
Fonts: Noto Sans CJK (SIL Open Font License 1.1). Drawing library: skia-python (BSD).
