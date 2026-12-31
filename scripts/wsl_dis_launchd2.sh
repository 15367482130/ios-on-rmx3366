#!/bin/bash
echo "--- sample adrp lines ---"
grep -m 10 'adrp' /tmp/launchd_dis.txt
echo "--- refs to 0x100056 ---"
grep -n '0x100056' /tmp/launchd_dis.txt | head -30
echo "--- rd tree: init/launchd ---"
find /root/work/rd_extract -maxdepth 4 \( -name 'init' -o -name 'launchd*' -o -name 'sbin' \) | head -20
ls /root/work/rd_extract | head -30