# Module landmarks-sz: Shenzhen, Dongguan, Huizhou

Code `src/landmarks_sz/`. Output `data/models/{sz,dg,hz}_*.npz` + `data/models/index_sz.json` (ids 2000+, renumbered alphabetically whenever a slug is added, so join on `slug`, not on `id`).

    python3 build.py [-s sheet] [slug|pattern …]     # no argument = everything, about 15 min with PART=0/2 and PART=1/2 in parallel

| File | Content |
|---|---|
| geo.py, ctx.py | footprints, parts, roads from the Overture extract; plan drawings |
| kit.py | mesh kit: lofts, façades (real 4.2 m storeys, 1.4 m mullions, fins, mechanical floors), free-form roofs, roof plant, street level, slicing |
| tw.py | generic tower, podium, shop front |
| night.py | night emission `e` (SPEC v3) |
| reg.py, build.py, preview.py | registry, build, own quick preview |
| m_futian, m_futian2, m_luohu, m_nanshan, m_qianhai, m_culture, m_transport | Shenzhen icons, individually modelled |
| m_dongguan | Dongguan and Huizhou |
| m_bridges | Shenzhen Bay Bridge, Shiziyang towers, Link east island |
| m_auto | `sz_t_<overture id>`: secondary high-rises of Futian, Luohu, Houhai, Chegongmiao, Qianhai, Shekou |

Index extras: `height_source`, `note`, `rating` (own judgement 1-5), `zref` (`ground`, or `msl` for the bridges), `top_m` (mesh top), `night`.

## What is real and what is rule
- Position, outline and orientation: mapped footprints. Exceptions are listed under "Inaccuracies".
- `q` 0: published height. 1: OSM height or press figure. 2: height, form or position estimated.
- `sz_t_*`: footprint and height (OSM height, or OSM floor count x 3.2 m residential / 4.0 m office) are data. Façade pattern, colour, balconies, crown and roof are by rule. They are typical buildings, not portraits.
- On every model roof plant, entrance canopies, doors, shop fronts and window-cleaning cranes are schematic dressing.
- Unnamed towers are labelled by district and height; no name was invented.

## Sources and licences
- Overture Maps 2026-12-16.0 (buildings, building parts, infrastructure, segments): OpenStreetMap data, ODbL 1.0; East Asian Buildings, CC BY 4.0. Files in `data/raw/landmarks_sz/`.
- Heights and facts (facts only, nothing copied): CTBUH Skyscraper Center, architects' project pages, Xinhua, sz.gov.cn, Hong Kong Highways Department factsheet on Shenzhen Bay Bridge.
- Sentinel-2 mosaic and land mask of the terrain module for port quay lines; `bridges.json` of the ground module for pylon positions.
- Night: SPEC v3 guidance of module lumen; sz.gov.cn for the Futian light programme. Levels and extents q 2. No emission on plain glazing.
- Night light from sources (`../common/nightdoc.py`, added 2026-12-26): OCT Tower, Raffles City, Hon Kwok, Galaxy twin towers, Prince Plaza, Baidu, ByteDance, Shimao Qianhai, new Art Museum, Science Museum, Qianhai Museum, MixC, Minghua, K11 ECOAST, Citymark, Vanke Center, Excellence Huanggang Century Center, Excellence Century Center 3, Grand Theatre. The table holds source, palette and rule for each building; a source gives the kind of light, the colour temperature, level and exact extent are estimates (q 2, marked est. in `night`). LED screens are shown as even white light, shows, signs and logos are left out. Sources were read as search extracts, not as full pages. Used by `reg.py` after `night.py`. No described lighting was found for DJI Sky City, Prince Bay, CM Tower, Great China, CMB tower, Ping An South, Binhai Arts Center, cruise terminal, Natural History Museum, Children's Palace, Book City and others: these stay without facade light. Upper sides and small parts on roofs carry no facade light (exception: the curved disc of Guangzhou Circle). Roofs, fans and plant that glowed in the first version were corrected after a look at the rendered night tiles.

## Inaccuracies
- Shimao Qianhai: 300 m (architect), OSM has 330 m. Galaxy Twin: 356 m (CTBUH), OSM and engineer 369 m. Eiffel replica: 108 m, OSM tag 170 m not used. ITC Dongguan: 422.6 m (CTBUH), opening report 426.9 m.
- Prince Bay Tower: footprint assigned by position. Science Museum: assigned to an unnamed footprint by shape and position.
- Wutong TV tower: 198 m, because the only published value (298 m) contradicts its own top elevation.
- Ferris wheel: 28 cabins and 128 m published; plane estimated.
- Port cranes: quay position real; number, spacing and colours schematic.
- Kaisa Center and Rongcan Center (Huizhou): OSM outlines the whole block, tower plan placed by rule.
- Sizhou Pagoda: placed on the circular footpath on the West Hill, not on a mapped building; 37.7 m not re-verified.
- Yulan Theatre, Basketball Center, civic centre, spallation source, all stations and museums in Dongguan and Huizhou: heights estimated. The spallation ring itself is underground.
- Ox Horn towns: outlines and block names mapped; storeys, roofs and elevations stylised after the named town.
- Station halls: vault, skylights and platform canopies by rule over the mapped outline. Which part of the outline is the hall was read from its shape.
- Shenzhen Bay Bridge: spans, stay pairs and tower heights official; lean angle and the side of the main span inferred.
- Shiziyang Bridge: towers only (topped out 2026-03-26, 342 m, 6 cross-beams); position +-20 m, portal outline by rule.

## Left out
- Shenzhen Opera House (not finished), Super HQ Tower C (no evidence of construction), Tencent Penguin Island (about 30 % complete), Alibaba tower and further Qianhai supertalls (position or status not confirmed), Link west island tower (55 m, no mapped position).
- Humen, Nansha, Shenzhen-Zhongshan and Zhongshan bridges are modelled by landmarks-gz.
- Buildings mapped with OSM parts and footprints wider than 85 m are not in `sz_t_*`; module buildings draws them.

## Observations for other modules
- Overture contains underground metro stations as buildings, e.g. 4bcb7bc9, 296a8bb1, fc6f3d52, 6f2c8f84, ea5b2b9d, 3597fe29, 19099fa9. They must not be extruded.
- atlasr welds vertices on a 5 mm grid and smooths creases below 37 degrees; faceted shells use `M.facets` to stay sharp.

## Blocked hosts
- en.wikipedia.org (article pages, used for facts only; replaced by search results).

## Status 2026-12-25
878 models: 183 modelled individually, 695 `sz_t_*`. The 183 were each looked at from two angles after the last detail pass. Of the `sz_t_*` 8 were checked singly and more in three assembled districts. Night emission is checked for data consistency only, not yet seen in a night render.
Mesh tops up to 6 m above `height_m` (roof plant): sz_baidu +5.7, sz_convention_center +4.7, sz_binhai_arts +2.9; others below 2 m.
