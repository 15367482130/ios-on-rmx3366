#!/bin/bash
. /root/work/hackios/work/wsl_env.sh
O=/root/work/instantnoodle-xnu/xnu-src/xnu-8796.121.2/BUILD/obj/DEVELOPMENT_ARM64_BCM2837
echo '=== allsymbols ==='
ls -la "$O/config/allsymbols" 2>&1
head -5 "$O/config/allsymbols" 2>&1
echo '=== grep CopyName ==='
grep -m 5 'CopyName' "$O/config/allsymbols" 2>&1
echo '=== nm -gj (host/bin) ==='
nm -gj "$O/mach.development.bcm2837.unstripped" 2>&1 | grep -m 5 'CopyName'
echo '=== llvm-nm 21 -gj ==='
nix-shell --run "llvm-nm -gj $O/mach.development.bcm2837.unstripped" 2>&1 | grep -m 5 'CopyName'
echo '=== host nm version ==='
nm --version 2>&1 | head -2
