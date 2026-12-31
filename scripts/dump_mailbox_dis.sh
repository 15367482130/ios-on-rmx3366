#!/bin/bash
BIN=/root/theos/toolchain/linux/iphone/bin
W=/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work
"$BIN/llvm-objdump" -d --start-address=0xfffffff00750aa9c --stop-address=0xfffffff00750c900 "$W/mach-native-write" > "$W/ufshc_switch_in_mb.dis"
grep -n -E "ml_io_map|kvtophys|0xa3f7|#0x3f7f|movk.*#0xa3|FlushPoC" "$W/ufshc_switch_in_mb.dis" | head -n 30
