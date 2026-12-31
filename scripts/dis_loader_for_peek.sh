#!/bin/bash
BIN=/root/theos/toolchain/linux/iphone/bin
cp /mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/loader_logfix.efi /tmp/loader_lf.efi
"$BIN/llvm-objdump" -d --no-show-raw-insn /tmp/loader_lf.efi > /tmp/loader_lf.dis
wc -l /tmp/loader_lf.dis
grep -rn "embedded-panic-log-size\|pram" /root/work/instantnoodle-xnu/xnu-src/xnu-8796.121.2/ --include="*.c" 2>/dev/null | head -n 15
