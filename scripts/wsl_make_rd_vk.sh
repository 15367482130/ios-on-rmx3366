#!/bin/bash
set -e
R=/root/work/rd_extract
cp /root/work/stage/libvulkan_freedreno.dylib $R/lib/libvulkan_freedreno.dylib
chmod 755 $R/lib/libvulkan_freedreno.dylib
# /var/tmp -> /private/var/tmp (as on iOS): the AIR shader translation cache (/var/tmp/hk-air) needs it
rm -rf $R/var/tmp
ln -sfn /private/var/tmp $R/var/tmp
ls -la $R/var/tmp
ls -la $R/lib
cd /mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/upstream/tools/apfs
python3 mkapfs.py -z --plain fw -o /root/work/rd_metal_vk.apfs hackios=/root/work/rd_extract
ls -la /root/work/rd_metal_vk.apfs
cp /root/work/rd_metal_vk.apfs /mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/rd_metal_vk.apfs
cp /root/work/rd_metal_vk.apfs /mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/rd_metal.apfs
python3 /mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/verify_vk_ramdisk.py