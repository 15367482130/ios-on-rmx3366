#!/bin/bash
md5sum /root/work/launchd.ios.orig.bak /root/work/sysroot_full/sbin/launchd.darwin /root/work/sysroot_full/sbin/launchd.ios
cmp -l /root/work/launchd.ios.orig.bak /root/work/sysroot_full/sbin/launchd.darwin | head -5
echo "cmp rc=$?"
xxd -s 0x1b510 -l 8 /root/work/launchd.ios.orig.bak
xxd -s 0x1b510 -l 8 /root/work/sysroot_full/sbin/launchd.darwin