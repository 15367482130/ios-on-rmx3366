#!/bin/bash
set -e
W=/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work
python3 $W/wsl_launchd_timeout_patch.py
cd /root/work
time python3 $W/upstream/tools/apfs/mkapfs.py -z -o /root/work/system_metal.apfs System=/root/work/sysroot_full,manifest=/root/work/system_full.manifest > $W/mkapfs_b40.log 2>&1
tail -2 $W/mkapfs_b40.log
ls -la /root/work/system_metal.apfs
cp /root/work/system_metal.apfs $W/system_metal.apfs
ls -la $W/system_metal.apfs
md5sum $W/rd_metal.apfs $W/rd_metal_vk.apfs