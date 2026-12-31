#!/bin/bash
R=/root/work/instantnoodle-xnu/xnu-src/xnu-8796.121.2
sed -n '1,45p' "$R/bsd/dev/instantnoodle_touch.c"
echo "=== coord related lines ==="
grep -n -E "coord|panel|1125|2436|1080|2400|width|height|scale" "$R/bsd/dev/instantnoodle_touch.c" | head -50
echo "=== ls /root/work ==="
ls -la /root/work/
