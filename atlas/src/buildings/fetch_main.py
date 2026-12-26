"""fetch_main.py [check]   Overture buildings of the main box (fetch.B0) -> data/raw/ov_building.parquet, read by prep.py, terrain/s4_buildings.py and landmarks_gz.
Release = R in fetch.py (2026-12-16.0). About 6.5 million rows. `check` only looks whether the release is still offered and counts its files."""
import os, sys
W = sys.argv[1:]; sys.argv = ['x']; import fetch as F
if __name__ == '__main__':
    try: L = F.ls(F.R+'building')
    except Exception as e: sys.exit(f'release not readable: {type(e).__name__}. Set a newer one in fetch.py (R); the result will differ')
    if 'check' in W: print(len(L), 'files offered in', F.R+'building'); sys.exit()
    F.B = F.B0; F.OUT = F.A+'/data/raw/'; F.run(L, 'ov_building.parquet', drop=('version', 'level_rules'))
