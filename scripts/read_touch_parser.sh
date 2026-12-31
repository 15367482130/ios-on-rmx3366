#!/bin/bash
R=/root/work/instantnoodle-xnu/xnu-src/xnu-8796.121.2
sed -n '500,620p' "$R/bsd/dev/instantnoodle_touch.c"
echo "=== queue count refs ==="
grep -n "event\[\|0x3f\|>> 2\|count" "$R/bsd/dev/instantnoodle_touch.c" | head -30
