#!/bin/bash
# drawing library: skia-python (BSD) and the GL loader libraries it links to; nothing is installed system-wide
T=/home/user/prd-atlas/data/tmp_carto; mkdir -p $T/py $T/lib $T/deb; cd $T/deb
pip install --no-deps --target $T/py skia-python==144.1 brotli
apt-get download libegl1 libgl1 libglvnd0 libglx0 libx11-6 libxcb1 libxau6 libxdmcp6 libgles2 libbsd0 libmd0
for d in *.deb; do dpkg -x $d x; done; find x -name '*.so*' -exec cp -P {} ../lib/ \; ; cd ..; rm -rf deb
