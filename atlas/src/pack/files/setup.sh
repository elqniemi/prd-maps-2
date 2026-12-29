#!/bin/bash
# setup.sh : prepares a Linux machine (Ubuntu 24.04 or Debian 13) for this project. Run it in the project folder after unpacking; it can be run again at any time.
# setup.sh check : only shows what is there.   NOAPT=1 : no system packages (without root).   BROWSER=1 : also the browser for the viewer test and the schematic map.
# Everything for Python goes into .venv in this folder, Rust into ~/.cargo.
set -e; export PIP_NO_CACHE_DIR=1; cd "$(dirname "$(readlink -f "$0")")"; R=$PWD; case $R in *[!A-Za-z0-9_./+-]*) echo "please use a folder without spaces or special characters"; exit 1;; esac
APT="build-essential pkg-config curl git unzip rsync python3 python3-pip python3-venv osmium-tool poppler-utils fonts-noto-cjk fonts-noto-cjk-extra fonts-wqy-zenhei fonts-dejavu-core"
show(){ echo "folder $R, $(nproc) cores, $(awk '/MemTotal/{print int($2/1048576+.5)}' /proc/meminfo) GB memory, $(df -BG --output=avail . | tail -1 | tr -d ' ') free"
 for c in gcc cargo pdftoppm osmium flock node; do printf '%-9s %s\n' $c "$(command -v $c || echo 'NOT THERE')"; done; printf '%-9s %s\n' python "$( (. .venv/bin/activate 2>/dev/null; python3 -V; command -v python3) | tr '\n' ' ')"
 for f in data/derived/bld_items.npy data/models/index_hk.json out/tiles/city; do [ -e $f ] && echo "found     $f" || echo "missing   $f"; done
 for f in data/tmp_renderer/atlasr_final data/tmp_lumen/target/release/lumen data/work/stn/target2/release/stnrt; do [ -x $f ] && echo "built     $f" || echo "not built $f"; done; }
[ "$1" = check ] && { show; exit; }
if [ -z "$NOAPT" ]; then S=; [ $(id -u) = 0 ] || S=sudo; $S apt-get update -q; $S apt-get install -y -q $APT; fi
command -v cargo >/dev/null || { curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal --default-toolchain 1.100.1; }
[ -f $HOME/.cargo/env ] && . $HOME/.cargo/env
if [ ! -x .venv/bin/python3 ]; then      # Python 3.13, the version the packages are fixed for; uv fetches it where the system has another one
  if command -v python3.13 >/dev/null; then python3.13 -m venv .venv; else python3 -m venv .uv; .uv/bin/pip install -q uv; .uv/bin/uv venv --python 3.13 --seed .venv; fi; fi
. .venv/bin/activate; python3 configure.py; ./atlas.sh packages; JOBS=${JOBS:-$(nproc)} ./atlas.sh build
if [ -n "$BROWSER" ]; then command -v node >/dev/null || { echo "install Node 22 or newer first (nodejs.org), then run this again"; exit 1; }; (cd metro-map/v2/src && npm install --no-save playwright@1.63.0 && npx playwright install --with-deps chromium); mkdir -p ~/.local/share/fonts; cp -n metro-map/v2/src/fonts/* ~/.local/share/fonts/ 2>/dev/null || true; fc-cache -f; fi
V=data/tmp_carto/viewer      # once: the placed names of the viewer count as newer than the unpacked height maps, otherwise all names would be placed again
if [ -d $V/blocks ] && [ ! -e $V/.placed ]; then find $V/blocks -name '*.jsonl' -exec touch {} +; touch $V/.placed; fi
show; echo "READY. In every new shell first: . $R/.venv/bin/activate"
