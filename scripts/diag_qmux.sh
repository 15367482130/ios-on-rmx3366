#!/bin/bash
R=/root/work/instantnoodle-xnu/xnu-src/xnu-8796.121.2
echo '--- cpp head ---'
head -12 "$R/iokit/Kernel/HKCellularQMUX.cpp" | cat -A
echo '--- hdr head ---'
head -5 "$R/bsd/sys/hk_qmux_frontend.h" | cat -A
echo '--- CRLF counts ---'
grep -c $'\r' "$R/iokit/Kernel/HKCellularQMUX.cpp" "$R/bsd/sys/hk_qmux_frontend.h" || true
echo '--- compile command around error ---'
sed -n '495,512p' /tmp/xnu_build.log
