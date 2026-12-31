#!/bin/bash
echo "=== procs ==="
pgrep -af "mk-mesa|ninja|meson|curl|tar |patch" | head -10
echo "=== log ==="
tail -20 /root/work/mkmesa.log 2>/dev/null
echo "=== dir ==="
ls -la /root/work/instantnoodle-xnu/xnu-deps/build/mesa/ 2>/dev/null | head -20
ls -la /root/work/instantnoodle-xnu/xnu-deps/build/mesa/out 2>/dev/null
echo "=== ninja tail ==="
tail -3 /root/work/instantnoodle-xnu/xnu-deps/build/mesa/ninja.log 2>/dev/null
free -m | head -2
df -h /root | tail -1