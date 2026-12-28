#!/bin/bash
# fetch.sh LINKS.tsv [--to FOLDER] [WHAT ...] : downloads, checks and unpacks the project. Can be stopped and started again at any time.
# WHAT (default: base):  base = all packages (code, data, unfinished states, viewer) and the station plates;  tiles = all stored map tiles;
#   complete = instead of base: the one ZIP prd_atlas_complete.zip, if it is in the list;
#   tiles:NAME = one group, e.g. tiles:hk-harbour;  pdf = all finished PDFs;  pictures = finished pictures;  all = everything;  list = shows what there is
exec python3 -I "$(dirname "$(readlink -f "$0")")/fetch.py" "$@"
