# Removed intermediates (disk space, 26 Dec 2026)
Processed results are in data/derived and data/staging_edge. To rebuild:
- data/raw/terrain: chm30, bias30, cop30, vol30 -> src/terrain/s6_aux30.py, s6b_vol30.py, s7e_debias.py; osm_river_depth -> s7b_osm_depth.py; s2_balance -> s3_s2.py / s9_albedo.py
- data/raw/ov_building.parquet: Overture Maps buildings, box 112.3-115.05 E, 21.85-23.8 N; not written by a script here (fetch.py only gets the rest around that box), download again with that box if needed
