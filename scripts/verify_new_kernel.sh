#!/bin/bash
R=/root/work/instantnoodle-xnu/xnu-src/xnu-8796.121.2/BUILD/obj/DEVELOPMENT_ARM64_BCM2837/mach.development.bcm2837
W=/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work
grep -a "built kernel" /tmp/xnu_write_build.log | tail -n 3
cp "$R" "$W/mach-native-write"
strings -a "$W/mach-native-write" | grep -E "pre-ring IE|post-ring 2s survived|entering self-offer"
python3 "$W/verify_new_kernel.py" "$W/mach-native-write"
