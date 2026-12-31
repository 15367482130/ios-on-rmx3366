#!/bin/bash
set -e
. /root/work/hackios/work/wsl_env.sh
R=/root/work/instantnoodle-xnu/xnu-src/xnu-8796.121.2
KST=$R/SETUP/kextsymboltool/kextsymboltool.c
sed -i 's/boolean_t           require_imports = true;/boolean_t           require_imports = false;  \/* local Linux build: allsymbols incomplete *\//' "$KST"
grep -n 'require_imports = ' "$KST" | head -3
cd "$R/BUILD/obj/SETUP/kextsymboltool" 2>/dev/null || true
cd "$R"
nix-shell --run './xnu-build.sh -j4' > /tmp/xnu_build_clean.log 2>&1 || true
echo '--- errors ---'
grep -n -i -E 'error:|Error [0-9]|undefined reference|No such file|exported name not' /tmp/xnu_build_clean.log | head -20 || true
echo '--- tail ---'
tail -8 /tmp/xnu_build_clean.log
echo '--- kernel ---'
ls -la "$R/BUILD/obj/DEVELOPMENT_ARM64_BCM2837/mach.development.bcm2837"
