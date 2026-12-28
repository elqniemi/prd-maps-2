# viewer_sheet.sh C0,C1,R0,R1 : one city sheet into the viewer (out/viewer) while its tiles are in out/tiles/city; tiles that have not changed are left as they are
#   ranges: products/layers.json, "final". Then come the coarser levels, the names, thinning, fonts and the page. Up to 7 GB memory for "labels 0", about 40 min
[ -z "$1" ] && { grep '^#' "$0"; exit 1; }
cd "$(dirname "$0")"; b() { ./run.sh viewer/build.py "$@" || { echo "FAILED $*"; exit 1; }; }
VIEWER_BOX=$1 b tiles city; for k in coarse "labels 1" "labels 0" thin fonts app; do b $k; done; echo DONE
