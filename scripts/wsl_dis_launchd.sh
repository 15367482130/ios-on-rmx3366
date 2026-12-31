#!/bin/bash
F=/root/work/sysroot_full/sbin/launchd.ios
llvm-objdump -d --macho "$F" > /tmp/launchd_dis.txt 2>/tmp/launchd_dis.err
wc -l /tmp/launchd_dis.txt
echo "--- page refs to 0x100056000 ---"
grep -n '0x100056000\|0x100056fff\|#0x82a\|#0x853' /tmp/launchd_dis.txt | head -40
echo "--- rd ramdisk tree ---"
find /root/work/rd_extract -maxdepth 3 | head -40