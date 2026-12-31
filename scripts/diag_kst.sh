#!/bin/bash
R=/root/work/instantnoodle-xnu/xnu-src/xnu-8796.121.2
O=$R/BUILD/obj/DEVELOPMENT_ARM64_BCM2837
echo '=== kextsymboltool ==='
ls -la "$O/SETUP/kextsymboltool/"
file "$O/SETUP/kextsymboltool/kextsymboltool" 2>&1
find /root/work/instantnoodle-xnu -name 'kextsymboltool*' | head -20
echo '=== kst help ==='
"$O/SETUP/kextsymboltool/kextsymboltool" -h 2>&1 | head -30
echo '=== check error first 20 lines ==='
grep -n 'exported name not in import list' /tmp/xnu_build.log | head -5
echo '=== count ==='
grep -c 'exported name not in import list' /tmp/xnu_build.log
echo '=== allsymbols count ==='
wc -l "$O/config/allsymbols"
echo '=== exports count IOKit ==='
grep -c '^_' "$R/config/IOKit.exports"
