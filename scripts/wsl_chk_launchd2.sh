#!/bin/bash
echo "== small launchd strings =="
strings -a /root/work/sysroot_full/sbin/launchd | head -40
echo "== toolchain =="
ls /root/work/instantnoodle-xnu/xnu-deps/host/bin 2>/dev/null | head -20
which llvm-objdump objdump aarch64-linux-gnu-objdump 2>/dev/null
ls /opt/theos/toolchain 2>/dev/null | head
find / -maxdepth 6 -name 'llvm-objdump*' -type f 2>/dev/null | head -5