#!/bin/bash
BIN=/root/theos/toolchain/linux/iphone/bin
M=/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/mach-native-write
"$BIN/llvm-symbolizer" --obj="$M" 0xfffffff007b5e3a4 0xfffffff007505778 0xfffffff007505778 0xfffffff007b58184 0xfffffff0074dbaf8
