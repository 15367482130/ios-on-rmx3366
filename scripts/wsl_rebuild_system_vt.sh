#!/bin/bash
set -e
W=/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work
cd /root/work
python3 $W/wsl_extract_vt_metallib.py
ls -la /root/work/sysroot_full/System/Library/Frameworks/VideoToolbox.framework/
cd $W/upstream/tools/apfs
time python3 mkapfs.py -z -o /root/work/system_metal.apfs System=/root/work/sysroot_full,manifest=/root/work/system_full.manifest
ls -la /root/work/system_metal.apfs
cp /root/work/system_metal.apfs $W/system_metal.apfs
ls -la $W/system_metal.apfs