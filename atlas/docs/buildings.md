# Module buildings

Code: `src/buildings/` – `fetch.py` (downloads) → `prep.py` (20 km blocks in PRDTM) → `hk.py` (official Hong Kong) → `join.py` (GBA match + features) → `model.py` (height model + validation) → `build.py` (assembly, `merge`) → `set_lm.py` (landmark ids; rerun whenever `data/models/index*.json` changes) → `preview.py`.

## Sources and licences
| Source | Used for | Licence |
|---|---|---|
| Overture Maps 2026-12-16 buildings + building_part (s3 overturemaps-us-west-2) – 428 k OpenStreetMap + 6.4 M footprints of the CLSM East Asian Buildings dataset (doi:10.5281/zenodo.8174931) | footprints, tags, names, parts | ODbL 1.0 (OSM) / CC BY 4.0 (East Asian Buildings) |
| Lands Department HKSAR, "Building Outline (Public)" v2026-12-21, EPSG:2326, levels in mPD | all Hong Kong outlines, base/top levels, podium/tower split, names | DATA.GOV.HK / CSDI terms: free re-use incl. commercial with attribution to the HKSAR Government as the source and owner of the IP |
| GlobalBuildingAtlas LoD1 (TUM, doi:10.14459/2025mp1782307), parquet mirror on source.coop | heights outside Hong Kong, footprints where Overture has none | **CC BY-NC 4.0 (non-commercial)** – a commercial edition must drop it |
| OpenStreetMap 2026-12-20 | land use for classification | ODbL 1.0 |
| dem_30.tif, landcover_10.tif (terrain module) | ground level under raised HK decks; built-up check for GBA-only footprints | see terrain |

Attribution line: "Buildings: © OpenStreetMap contributors, Overture Maps, East Asian Buildings (Shi et al.), GlobalBuildingAtlas (TUM), Lands Department HKSAR".

OSM tags (material, construction status, roof direction) are read from the planet extract: `data/raw/buildings/osm_btags.parquet`.

## Output (data/derived)
Contract of SPEC.md. `bld_items.npy` sorted by 2 km tile of the bbox centre (row-major from SW), `bld_tiles.npy` (start,count). Outer rings CCW, holes CW, open. `h` = highest point incl. roof above ground, `h0` = underside, eaves = `h − roofh`. Podium and tower are separate items (tower `h0` = podium-side base).
`q`: 0 official level, 1 OSM height / floor count, 2 model with GBA height, 3 model without GBA (context only).
`bld_ids.parquet`: row i ↔ item i: `oid` (Overture id; for HK the best-overlapping Overture building), `name`, `name_en`, `csuid` (LandsD id), `h_source`. `bld_lm.json`: landmark slug → `lm` id.

`bld_attr.npy` (row i ↔ item i): `floors u1` + `floors_src u1` (1 = tagged; no estimates) · `fmat`, `rmat u1` façade/roof material (1 glass 2 mirror glass 3 concrete 4 brick 5 metal 6 stone 7 plaster 8 tile 9 wood 10 plastic 11 eternit 12 grass 13 copper 14 slate, 0 unknown) · `rdir i2` roof direction in degrees from N (−1 none) · `status u1` (1 under construction: height is the PLANNED height; 2 ruin) · `fix u1` (1 = raised volume without anything below, extended to the ground; 2 = slender small footprint set to a low height; 3 = slender footprint capped at 3 × short side).

## Method
- Heights: official (HK) > OSM height (rejected when it contradicts the floor count grossly) > floors × 3.2 m (residential) / 4 m (office, retail) / 4.5 m (industrial) > `known_towers.json` > model. The model is a monotone gradient boosting on GBA height, footprint shape, land use, neighbourhood density and the nearest tagged buildings; upper tail re-stretched by quantile matching, soft ceiling 140–185 m for untagged buildings.
- HK: height = TopHeight − ground; ground = base level of the supporting podium, or the DEM where a tower stands > 9 m above flat ground without a mapped podium. Outlines without levels (open-sided and temporary structures): 3.8 m roof / 3 m (q 2). OSM buildings in HK that the official set lacks are kept only when tagged.
- Footprints: 0.3 m simplification; machine footprints overlapped > 45 % by OSM ones dropped, otherwise cut; duplicates removed; underground and `bridge` dropped; `roof`/carport become thin slabs; buildings with parts covering > 60 % use the parts.
- `data/raw/buildings/gba.parquet` was deleted after conversion; `fetch.py gba` loads it again (needed only for `prep.py`). `build.py` alone needs only `blk` and `feat`.
- GBA footprints without any Overture building: added when 70–20 000 m² and on built-up land cover.
- `cls`: tag > names > land use + size + height. Roofs: tag; temples/ancestral halls hipped/gabled; low narrow warehouses low gable; ≤ 2-storey small rectangular houses partly gabled (25 % in the urban core, 65 % outside – statistical, not observed).
- Tower/podium: OSM `building:part` first. An untagged outline that contains tagged towers is set to podium height (≤ 22 m). For footprints > 1,200 m² and > 40 m without parts, separate GBA polygons inside the outline become the towers when they cover 6–55 % of it; podium = height of the other GBA polygons, else 18 m (limits 8–30 m), q 2. Outlines without such evidence stay single extrusions (weakness below).
- Clean-up in the merge step: GBA-only footprints touching other buildings > 8 % dropped; volumes entirely inside a taller one and exact doubles removed; volumes floating without support or neighbouring tower extended to the ground (`fix`); untagged footprints limited to a slenderness h ≤ 5·√A + 3 (3.4·√A + 3 below 150 m²); freestanding footprints whose floor tag gives h > 9·√A fall back to the model.
- Slender small footprints: below 150 m², height > 3 × short side, no official, mapped or floor-tag height → 3.2–6 m where alone or in parks, squares and road reserves (`fix` 2), else capped at 3 × short side (`fix` 3). Exempt: mapped chimneys, masts, towers, pagodas, watch towers (Kaiping) and Hong Kong. Set low / capped: Shenzhen 4,592 / 32,085 · Guangzhou 7,110 / 54,486 · Foshan 897 / 903 · Dongguan 941 / 9,229 · Macau–Zhuhai 927 / 3,475 · Zhongshan 426 / 1,422 · Huizhou 720 / 4,185 · Jiangmen–Kaiping 494 / 1,082 · Zhaoqing 357 / 1,358 · rest 428 / 3,054 · Hong Kong 484 / 3,435 (outlines without official level only).
- Underground stations (`ugst.py`): outlines flagged underground or level < 0 (about 750) and 22 unflagged ones found by station node, name and height are not extruded; surface and elevated stations stay.
- Landmark ids: `replaces` list plus footprints covered ≥ 70 % by the mesh; meshes of bridges never clear buildings. `hk_roofs.py` (after `merge`) applies OSM roof tags matched to official Hong Kong outlines (4,540 roofs).
- `qa.py [list]` prints overlaps, floating volumes, the 200 most slender buildings and large single extrusions per city; `towers_check.py` compares known towers.

- Planted roofs (`planted.py`, list in `planted.json`): four large roofs that no source tags have roof material 12, judged by eye in the Sentinel-2 mosaic (green at 10 m, NDVI 0.58–0.74) and by their names: Link CentralWalk in Futian, Hong Kong Wetland Park Visitor Centre, the fresh water service reservoirs Tuen Mun North and Sha Tin North. A rule alone does not work: of 488 large footprints that are green in the mosaic, 460 are untagged "industrial" outlines, and most of those looked at are fields. `planted.py apply` has to run again after a rebuild.

## Height validation
Two tests on buildings with known height: *spatial hold-out* (all tags of a 2 km cell hidden) and *in-fill* (only the building itself hidden – the usual case in the cities).

**mainland+Macau OSM tags** (MAE in m; bias = median error)

| height class | n | raw GBA | final, spatial hold-out | final, in-fill | bias GBA | bias hold-out | bias in-fill |
|---|---|---|---|---|---|---|---|
| 0-6 | 803 | 9.9 | 11.0 | 9.1 | +3.8 | +8.5 | +6.8 |
| 6-12 | 3782 | 9.2 | 8.3 | 6.2 | +1.1 | +5.2 | +3.0 |
| 12-20 | 6676 | 9.3 | 6.6 | 4.7 | -1.6 | +2.4 | +0.9 |
| 20-30 | 8994 | 10.1 | 7.1 | 4.2 | -5.1 | -0.5 | -0.5 |
| 30-50 | 3779 | 17.5 | 16.4 | 11.2 | -9.0 | -6.1 | -2.9 |
| 50-80 | 3382 | 23.3 | 23.1 | 18.4 | -11.4 | +3.1 | +2.3 |
| 80-120 | 6612 | 39.0 | 21.8 | 17.8 | -34.2 | -3.2 | +0.7 |
| 120-180 | 1575 | 78.3 | 54.2 | 44.1 | -74.8 | -47.9 | -28.2 |
| 180-1000 | 351 | 146.4 | 127.8 | 120.6 | -137.3 | -124.9 | -109.4 |
| all | 35954 | 21.5 | 15.7 | 12.1 | -4.8 | +0.6 | +0.3 |

**Hong Kong official** (MAE in m; bias = median error)

| height class | n | raw GBA | final, spatial hold-out | final, in-fill | bias GBA | bias hold-out | bias in-fill |
|---|---|---|---|---|---|---|---|
| 0-6 | 2132 | 8.1 | 6.9 | 6.4 | +0.9 | +2.5 | +2.3 |
| 6-12 | 8891 | 5.4 | 2.9 | 2.5 | -1.9 | -0.1 | +0.0 |
| 12-20 | 1831 | 20.3 | 11.9 | 10.9 | +3.7 | +3.0 | +2.1 |
| 20-30 | 1249 | 17.8 | 10.4 | 8.6 | +6.4 | +0.9 | +0.1 |
| 30-50 | 2262 | 19.6 | 17.4 | 13.5 | +10.7 | +4.5 | +1.2 |
| 50-80 | 2918 | 21.0 | 20.3 | 17.6 | +3.4 | +0.8 | +1.0 |
| 80-120 | 2783 | 24.0 | 22.4 | 19.3 | -4.7 | -5.1 | -2.4 |
| 120-180 | 766 | 41.3 | 45.3 | 37.0 | -33.2 | -41.4 | -26.6 |
| 180-1000 | 76 | 99.5 | 94.6 | 89.7 | -88.2 | -88.7 | -81.5 |
| all | 22908 | 14.7 | 12.2 | 10.4 | -0.8 | +0.2 | +0.2 |

Dense small mainland buildings (urban villages): true median 16.6 m, GBA 12.6 m, final 16.3 m (hold-out) / 17.1 m (in-fill).

## Counts
7,398,868 volumes, 35.3 M vertices. Height source: model with GBA 4,667,808 · model without GBA 2,076,862 · GBA-only footprint 253,227 · Lands Department 234,594 · rule 121,396 · OSM floors 32,354 · OSM height 12,625 · known list 2. Quality: q0 234,594 · q1 44,594 · q2 5,042,818 · q3 2,076,862. Under construction (planned height) 1,814, ruins 257.

## Weaknesses
- Mainland buildings above 120 m without a height tag are too low (table above); the known supertalls are landmark meshes or tagged.
- Large podium-and-tower complexes without parts or separate GBA polygons stay one block (> 2,500 m² and > 50 m: Guangzhou 267, Shenzhen 223, Foshan 65, Macau–Zhuhai 64, Dongguan 9).
- Baishizhou and similar dense villages may still be 3–5 m low, because GBA is low there.
- Gable roofs of small houses are statistical, colours by class unless tagged.

## Blocked hosts
Not reachable when tried: api.csdi.gov.hk, api.hkmapservice.gov.hk, geodata.gov.hk (portal.csdi.gov.hk, static.data.gov.hk, data.gov.hk were opened later), zenodo.org, figshare.com, mediatum.ub.tum.de (GBA, East Asian Buildings originals; mirrors used), www.cadastre.gov.mo (Macau buildings), overpass-api.de, jeodpp.jrc.ec.europa.eu (GHSL), download.geoservice.dlr.de (WSF 3D), query.wikidata.org, en.wikipedia.org, huggingface.co. Google Open Buildings temporal has no coverage here.

## Edge strips (data/staging_edge, only for overview and wall)
`src/buildings/edge.py fetch ov gba | prep | join | block | append | check` (run in this order, each through `src/common/slot.sh`) adds the buildings of x -158,520..-150,000 (whole height) and y -135,540..-120,000 with the sources and rules of the main run.
The downloads are deleted; `data/raw/buildings_edge/blk` and `feat` are kept, so `block`, `append` and `check` run without `fetch`, `prep`, `join`. The class and slim rules use the strips of the ground module.
- Files: `bld_items, bld_rings, bld_verts, bld_attr, bld_tiles (.npy)`, `bld_ids.parquet`, `bld_lm.json`, `bld_tiles.json`. Records 0..7,398,867 are the main run, byte for byte; 119,119 new ones follow (106,501 west, 12,618 south). No landmark lies in the strips.
- `bld_tiles.npy` is [128,148,2] (row from south, column from west), 2 km cells, origin (-160000,-136000), as in `bld_tiles.json`; `[8:128,5:148]` equals the old index.
- Seam: 3 doubles removed; 2 pairs still overlap by 75 and 108 m2 (neighbouring houses drawn overlapping in the source). Buildings per 1,000 built-up 10 m cells: 113 in the strip, 137 in the equally wide strip east of it.
- GBA thins out in the west on both sides of the old edge; there heights come from the model alone (q3).
- After a new main run, run `append` and `check` again.

## False halls (fields and ponds seen as buildings)
`src/buildings/fields.py table | local | sat big | sat small | apply` finds machine-detected footprints that are fields, woods or open water in Q4 2023, 2024 and 2025 (10 m satellite mosaics, inner pixels at least 6 m inside the outline). Rows are never deleted or renumbered: a hidden row has `h = h0 = 0`, which every renderer skips.
- Only rows from machine detection without tag, name, official record, part relation or landmark. OSM and official buildings are never touched, which also protects the planted roofs 1537859, 1181599, 895560 and 851844.
- Vegetation: NDVI at least 0.40 in each year and 0.55 on average, 10 % quantile at least 0.35, red reflectance at most 0.09, near infrared at least 0.15, local green minus blue at least 27. NDVI alone also hits pale green and cyan painted roofs.
- Water: NDWI above 0.1 in each year, near infrared below 0.09 (90 % quantile below 0.12).
- Every hit over 3,000 m2 was looked at; the 24 doubtful ones are in `KEEP`.
- `data/derived/bld_hidden.npy`: row, kind (1 field, 2 water, 3 measured height, 4 container stack or crane in a port), old h and h0, new h. `data/derived/bld_hidden_tiles.json`: tiles touched, from `src/buildings/hidden_tiles.py`. Old files: `data/backup/bld_items_1226`.
- `canopy_4` is blank under the hidden outlines, so in woodland a treeless patch stays.

| First swap (26 Dec 2026), over 3,000 m2 | Vegetation | Water |
|---|---|---|
| hidden rows | 497 | 177 |
| of 18,150 official and OSM-tagged buildings the rule would hit | 31 (0.17 %) | 8 (0.04 %) |

### 500-3,000 m2 (second swap)
The same rule plus `clean`: hardly any grey pixel inside, no grey roof under eight shifts of 15 m, and not much less green than the ring 8-30 m outside. All remaining hits were looked at; 213 stay buildings (`KEEP2`, among them 48 of 161 water hits that are roofs or shadows). Another 105 stay because of a second check (`src/buildings/fields_keep.json`, one reason per row): in an OSM construction, brownfield or greenfield area (45), a real building of similar height within 60 m (30, tested over 30 m only), or not green or wet any more in the mosaics of Q1/Q2 2026 (43); some have two reasons.
- 1,030 rows: 932 vegetation, 98 water, 230 of them over 30 m, listed in `data/derived/bld_hidden_2.npy`, tiles in `bld_hidden_tiles_2.json`.
- Pictures and footprints: the list rests on Q4 2023, 2024 and 2025, checked against Q1 and Q2 2026. The East Asian Buildings footprints were published in July 2023, the exact image years are not known; GlobalBuildingAtlas uses images of 2019. A tower begun after the last picture has no footprint in these sources.
- Of 38,488 official and OSM-tagged buildings in this size class, the field rule with `clean` would hit 24 (0.06 %) and the water rule 14 (0.04 %).
- Not testable: 304,417 machine-detected footprints of this size (mostly under 1,000 m2) have fewer than 3 inner pixels. They stay, and so does everything under 500 m2.
- Swapped on 26 Dec 2026, 12:39 UTC. In the same step 42 rows of the first swap became buildings again, because the second check applies to them too (12 in construction or cleared areas, 30 not green or wet any more in 2026). After this step `bld_hidden.npy` listed 1,662 hidden rows and the 17 measured heights.
- All rows changed after the first swap, Macau included: `data/derived/bld_changed_1226.npy` (row, h_old, h_new), tiles in `bld_changed_1226_tiles.json`.
- Backup: `data/backup/bld_items_1226` holds one full table from before the first swap and the row lists of the six steps; `src/buildings/from_backup.py` rebuilds the table at any step (`verify` compares it with the live files).

### Container stacks and cranes in the ports (third swap)
Machine-detected footprints in the mainland container terminals are mostly container stacks and quay cranes. The ports are drawn with container rows from `port_items.npy`, so these rows are hidden.
- Candidates (`src/ground/portboxes.py`): outside Hong Kong, centre inside a mapped container terminal, no name, height only from the height model, under 700 m2. 4,182 rows.
- 36 random rows (1 of them a building) and the groups likely to hold real buildings (300 m2 and more with fewer than four neighbours within 12 m, bright roofs, regular outlines of 100 m2 and more clear of the generated rows) were looked at on the Sentinel-2 mosaic of Q1 2026. 88 rows with a separate roof or inside a building group stay: `data/derived/bld_port_keep.npy`. This is a judgement by eye at 10 m resolution; small sheds under about 100 m2 cannot be told from stacks and are mostly hidden, and so are 86 rows of 300 m2 and more that stand tightly between other candidates.
- 4,094 rows hidden on 26 Dec 2026, 18:03 UTC: `data/derived/bld_port_boxes.npy`, kind 4, tiles in `bld_port_boxes_tiles.json`, swap with `fields.py swap bld_items_1226 list=bld_port_boxes.npy`. `bld_hidden.npy` now has 5,773 rows: 5,756 hidden and 17 measured heights.
- Pictures: `out/proof/port_boxes_stay.png`, `out/proof/port_boxes_hidden_sample.png` (red = the row, orange = other candidates, blue = other buildings).

### Pieces of road and viaduct (hide list for the renderer)
`src/buildings/roads.py` (`scan`, `groups`, `sheet`, `list`) finds machine-detected footprints that lie on a mapped main or secondary road (OSM lines with their drawn width, no tunnels). `bld_items.npy` is not changed; the renderer leaves out the rows in `data/derived/bld_hide.npy` (973 row numbers, int32, sorted).
- `bld_hide.parquet` has per row: `oid`, source, centre, area, height, `on_road` and `reason`. 971 rows come from GlobalBuildingAtlas and have no `oid`; after a rebuild they are found by centre and area.
- Reason 1 (874 rows): at least 60 % on a motorway, trunk or primary road that runs through the footprint. 2 (4): construction corridor in Foshan, chosen by hand. 3 (31): secondary roads on the city sheets, clear cases of 86 looked at. 4 (64): rest of the wall, at least 60 % on a mapped bridge or viaduct.
- Looked at on Sentinel-2 Q1 and Q2 2026: all of 2, 3 and 4; of reason 1 a random 20, the 20 largest on the city sheets and the 20 that are clearly brighter than their road. The other rows of reason 1 rest on the rule.
- Decisions are in `src/buildings/roads_check.json`. Doubtful cases stay buildings: all 27 on two-way roads at ground level, 8 more of the first group (white roofs over the road, possible noise enclosures) and 52 on secondary roads of the city sheets.
- 4566636 lies only 38 % on the road; ground shows on the rest. Tiles: `bld_hide_tiles.json` (`hidden_tiles.py`), pictures: `out/proof/road_hide_*.jpg`.

## Heights measured near KK100
17 buildings in Luohu (`src/buildings/measured.json`) have heights from own observation, about 4 m uncertainty. `h_source` in `bld_ids.parquet` still names the older source of these rows.

## Macau: levels above the sea
All mapped heights of Macau (one OSM import, rounded to 0.1 m) are roof levels above the sea. They were used as heights above ground until 26 Dec 2026, 12:23 UTC. Zhuhai, the other mainland, Hong Kong and heights from floors do not have this error.
- **Mapped rows** (`src/buildings/macau.py`): h = level - lowest `dem_10` value on the outline; 7,168 rows, models untouched. 28 rows are held at 2.6 m per mapped floor. For 447 rows the level fails (under 3 m, or under 5 m on more than 150 m2 between neighbours of 10 m and more); they have the median of at least 3 corrected neighbours within 100 m (332) or the model estimate (115), never above the mapped level, and q = 2.
- **Estimated rows** (`macau_est.py`, `macau_q2.py`): the model had learned from the wrong levels, so q 2 and 3 were estimated again with corrected ones, only downwards; 5,298 rows changed, typically by -3.4 m.
- **Lists:** `data/derived/bld_macau_both.npy` (all changed rows, old and new), tiles in `bld_macau_tiles.json`. `h_source` in `bld_ids.parquet` still says "osm height" for the 447 estimated rows.
- **5-10 m terrain:** in the dense old town the terrain is probably a few metres too high. The roof level is right there, but the foot sits a little high and the building is correspondingly short (typically 4 m less than its mapped floors suggest).
- **Rest of the region:** the wrong levels also raised the estimates elsewhere, by 0.2 to 0.4 m in the middle and 0.9 m within 10 km of Macau. This was measured on a 2 % sample and left as it is.
