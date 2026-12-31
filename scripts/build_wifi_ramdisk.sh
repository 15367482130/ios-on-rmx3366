#!/bin/bash
set -e
MAC=$(cat /mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/fw-mac-local.txt)
printf '%s\n' "$MAC" > /root/work/rd_extract/fw/mac
chmod 0600 /root/work/rd_extract/fw/mac
echo "fw/mac = $MAC"
ls -la /root/work/rd_extract/fw/amss.bin /root/work/rd_extract/fw/m3.bin \
       /root/work/rd_extract/fw/12wlan.b0c /root/work/rd_extract/fw/qca6390-bdwlan.elf \
       /root/work/rd_extract/fw/mac
cd /mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/upstream/tools/apfs
python3 mkapfs.py -z --plain fw -o /root/work/rd_wifi.apfs hackios=/root/work/rd_extract
cp /root/work/rd_wifi.apfs /mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/rd_wifi.apfs
ls -la /root/work/rd_wifi.apfs
