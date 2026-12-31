#!/bin/bash
set -e
R=/root/work/instantnoodle-xnu/xnu-src/xnu-8796.121.2/BUILD/obj/DEVELOPMENT_ARM64_BCM2837/mach.development.bcm2837
W=/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work
ls -la "$R"
cp "$R" "$W/mach-native-write"
echo "WSL md5:"
md5sum "$R"
echo "WIN copy md5:"
md5sum "$W/mach-native-write"
