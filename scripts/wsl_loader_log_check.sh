#!/bin/bash
L=/root/work/instantnoodle-xnu/xnuloader/loader.c
sed -n '1400,1470p' $L
echo "---- grep note / dropped ----"
grep -n 'dropped\|older\b' $L | head -10
echo "---- b4 note grep ----"
grep -c 'dropped' /mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/metal_b4_log.txt
grep -n 'log between' /mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/metal_b4_log.txt | head -3