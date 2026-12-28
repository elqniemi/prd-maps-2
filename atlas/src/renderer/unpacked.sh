#!/bin/bash
# unpacked.sh   makes the input folder data/tmp_renderer/snap of the map renderer from the unpacked package, as it was for the delivered tiles.
# The package brings six prepared tables in snap/derived; snapshot.py adds all other files and applies the corrections, snapcheck.py compares the result.
# SNAP_LINK=1 (packed copy only): links instead of copies, 0.2 GB instead of 6 GB. After changes of the data use snapshot.py, lightprep.py and decks.py instead (docs/renderer.md).
A=/home/user/prd-atlas; S=$A/data/tmp_renderer/snap; cd $A || exit 1
for f in lights_r port_r signs_r dk_items dk_rings dk_verts; do [ -s $S/derived/$f.npy ] || { echo "missing: $S/derived/$f.npy (part of the package)"; exit 1; }; done
rm -f $S/COPIED $S/READY
python3 src/renderer/snapshot.py || { echo "snapshot.py stopped"; exit 1; }
python3 src/renderer/snapcheck.py || { echo "the folder differs from the one of the delivered tiles"; exit 1; }
touch $S/COPIED $S/READY; echo "READY: $S"      # models and rasters are prepared when a tile first needs them
