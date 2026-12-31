#!/bin/bash
# Copy tools/mk-mesa.sh to tools/mk-mesa-j4.sh with ninja limited to 4 jobs (7 GB RAM WSL),
# and run it in the background with AIR=1. Log at /root/work/mkmesa.log
set -e
R=/root/work/instantnoodle-xnu
B=$R/xnu-deps/build/mesa
mkdir -p $B/venv/bin
ln -sf /usr/bin/python3 $B/venv/bin/python3
sed -e 's|ninja -C \$BUILD > ninja.log|ninja -C $BUILD -j4 > ninja.log|' \
    -e 's|ninja -C \$BUILD src/gallium/drivers/freedreno/air_run >> ninja.log|ninja -C $BUILD -j4 src/gallium/drivers/freedreno/air_run >> ninja.log|' \
    -e 's|ninja -C \$BUILD src/gallium/drivers/freedreno/libhackiosair.dylib >> ninja.log|ninja -C $BUILD -j4 src/gallium/drivers/freedreno/libhackiosair.dylib >> ninja.log|' \
    $R/tools/mk-mesa.sh > $R/tools/mk-mesa-j4.sh
chmod +x $R/tools/mk-mesa-j4.sh
grep -n "ninja -C" $R/tools/mk-mesa-j4.sh
cd $R
nohup env AIR=1 bash $R/tools/mk-mesa-j4.sh > /root/work/mkmesa.log 2>&1 &
echo "started pid $!"
sleep 5
tail -5 /root/work/mkmesa.log