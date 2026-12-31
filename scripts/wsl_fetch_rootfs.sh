#!/bin/bash
# Download only the iOS 16.5 (20F66, iPhone10,3) root filesystem DMG out of the IPSW (4.7 GB, Apple CDN).
set -e
D=/root/work/ios165
mkdir -p $D
cd $D
if [ ! -f rootfs.dmg ]; then
  python3 /mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/upstream/ios165/fetch-from-ipsw.py 096-04088-077.dmg rootfs.dmg.part
  mv rootfs.dmg.part rootfs.dmg
fi
ls -la $D/rootfs.dmg