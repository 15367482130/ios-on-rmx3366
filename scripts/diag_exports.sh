#!/bin/bash
R=/root/work/instantnoodle-xnu/xnu-src/xnu-8796.121.2
O=$R/BUILD/obj/DEVELOPMENT_ARM64_BCM2837
echo '=== allsymbols ==='
ls -la "$O/allsymbols" 2>&1
head -8 "$O/allsymbols" 2>&1
wc -lc "$O/allsymbols" 2>&1
echo '=== IOKit.exports ==='
head -8 "$R/config/IOKit.exports"
echo '=== grep RegisterService in allsymbols ==='
grep -m 5 'RegisterService' "$O/allsymbols"
echo '=== KEXT_CREATE_SYMBOL_SET ==='
grep -rn 'KEXT_CREATE_SYMBOL_SET' "$R/makedefs/" | head -10
echo '=== config scripts ==='
ls "$R/config/" | grep -i sym
echo '=== mach kernel ==='
ls -la "$O/mach."* 2>&1 | head
