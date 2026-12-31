#!/bin/bash
echo "--- rd init strings ---"
strings -a /root/work/rd_extract/sbin/init | head -60
echo "--- manifest lines for launchd/init ---"
grep -n -E 'launchd|/init$|sbin/init' /root/work/system_full.manifest | head -20
echo "--- sysroot launchd.ios disasm head ---"
head -20 /tmp/launchd_dis.txt
grep -c 'adrp' /tmp/launchd_dis.txt