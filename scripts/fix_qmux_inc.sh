#!/bin/bash
set -e
R=/root/work/instantnoodle-xnu
DST=$R/xnu-deps/sdk/iPhoneOS16.5.xnu.sdk/usr/local/include/sys
mkdir -p "$DST"
cp -a "$R/xnu-src/xnu-8796.121.2/bsd/sys/hk_qmux_frontend.h" "$DST/"
echo "placed hk_qmux_frontend.h in SDK overlay"
. /root/work/hackios/work/wsl_env.sh
cd "$R"
nix-shell --run './xnu-build.sh -j4 -k' > /tmp/xnu_build.log 2>&1 || true
echo '--- errors ---'
grep -n -i -E 'error:|Error [0-9]|undefined reference|No such file' /tmp/xnu_build.log | head -30
echo '--- tail ---'
tail -8 /tmp/xnu_build.log
