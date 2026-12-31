#!/bin/bash
BIN=/root/theos/toolchain/linux/iphone/bin
W=/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work
"$BIN/llvm-objdump" -d --start-address=0xfffffff00750aa9c --stop-address=0xfffffff00750c800 "$W/mach-native-write" > "$W/ufshc_switch_in.dis"
"$BIN/llvm-nm" "$W/mach-native-write" | grep -E " _loader_log$| _loader_log_len$| _FlushPoC_DcacheRegion$| _mach_absolute_time$"
