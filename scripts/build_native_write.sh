#!/bin/bash
set -e
. /root/work/hackios/work/wsl_env.sh
SRC=/root/work/hackios/work/upstream/xnu/files/bsd/dev
R=/root/work/instantnoodle-xnu/xnu-src/xnu-8796.121.2
for f in hk_ufs.c hk_ufshc.c hk_ufshc.h; do
    sed 's/\r$//' "$SRC/$f" > "$R/bsd/dev/$f"
done
cd /root/work/instantnoodle-xnu
nix-shell --run './xnu-build.sh -j4' > /tmp/xnu_write_build.log 2>&1 || true
echo '--- errors ---'
grep -n -i -E 'error:|Error [0-9]|undefined reference|No such file|warning:.*hk_uf' /tmp/xnu_write_build.log | head -30 || true
echo '--- tail ---'
tail -6 /tmp/xnu_write_build.log
echo '--- kernel ---'
ls -la "$R/BUILD/obj/DEVELOPMENT_ARM64_BCM2837/mach.development.bcm2837"
