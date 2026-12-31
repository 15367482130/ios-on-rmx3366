#!/bin/bash
R=/root/work/instantnoodle-xnu/xnu-src/xnu-8796.121.2
echo '=== symbol_set_template ==='
sed -n '70,86p' "$R/config/Makefile"
echo '=== NM defs ==='
grep -rn 'NM *[:?+]*=' "$R/makedefs/" | head -10
echo '=== KEXT_CREATE_SYMBOL_SET context ==='
sed -n '265,275p' "$R/makedefs/MakeInc.cmd"
