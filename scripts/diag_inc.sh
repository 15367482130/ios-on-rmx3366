#!/bin/bash
R=/root/work/instantnoodle-xnu/xnu-src/xnu-8796.121.2
echo '--- sys includes in iokit/Kernel ---'
grep -rn '#include <sys/' "$R/iokit/Kernel/" | head -15
echo '--- HKCellularQMUX.cpp flags in Makefile ---'
grep -n -E 'HKCellularQMUX|EXTRACFLAGS|EXTRACXXFLAGS|INCLUDE|HEADER' "$R/BUILD/obj/DEVELOPMENT_ARM64_BCM2837/iokit/DEVELOPMENT/Makefile" | head -25
echo '--- file stat ---'
ls -la "$R/bsd/sys/hk_qmux_frontend.h" "$R/iokit/Kernel/HKCellularQMUX.cpp"
echo '--- CRLF left? ---'
grep -c $'\r' "$R/bsd/sys/hk_qmux_frontend.h" "$R/iokit/Kernel/HKCellularQMUX.cpp" || true
echo '--- build log around line 950 ---'
sed -n '948,962p' /tmp/xnu_build.log
