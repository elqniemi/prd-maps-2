#!/bin/bash
# fresh.sh NAME : takes away the tiles and scene of a view, so that the next run builds both again
A=$(cd "$(dirname "$0")/../../.." && pwd); rm -rf "$A/data/tmp_views/$1_7680" "$A/data/tmp_views/$1_7680_day" "$A/data/tmp_views/$1_7680_night" "$A/data/tmp_views/check/$1_day_crop.png"
