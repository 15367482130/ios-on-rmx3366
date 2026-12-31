#!/bin/bash
echo "--- refs page 0x100056000 ---"
grep -n '0x100056000' /tmp/launchd_dis.txt | head -20
echo "--- refs offset 0x82a / 0x853 ---"
grep -n '0x82a\b\|#0x82a\|0x853\b\|#0x853' /tmp/launchd_dis.txt | head -30
echo "--- init identity ---"
md5sum /root/work/rd_extract/sbin/init /root/work/sysroot_full/sbin/launchd.ios /root/work/sysroot_full/sbin/launchd
ls -la /root/work/rd_extract/sbin/ /root/work/rd_extract/sbin/init