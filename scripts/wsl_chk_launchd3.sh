#!/bin/bash
O=/root/work/instantnoodle-xnu/xnu-deps/host/bin/otool
F=/root/work/sysroot_full/sbin/launchd.ios
$O -l $F | grep -A4 -E 'sectname __cstring|sectname __text' | head -40
echo "--- cstring hit ---"
$O -v -s __TEXT __cstring $F 2>/dev/null | grep -n -i 'hanging on launch' | head -5
echo "--- redwood init ---"
ls -la /root/work/sysroot_full/redwood/sbin/ 2>/dev/null | head -20
ls -la /root/work/sysroot_full/redwood 2>/dev/null | head