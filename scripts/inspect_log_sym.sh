#!/bin/bash
BIN=/root/theos/toolchain/linux/iphone/bin
M=/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/mach-native-write
"$BIN/llvm-nm" "$M" | grep -i -E "loader_log|log_putc|panic_log|pram|gIOKernelLog"
python3 - <<'PY'
import subprocess
BIN='/root/theos/toolchain/linux/iphone/bin'
M='/mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/mach-native-write'
out=subprocess.check_output([BIN+'/llvm-nm', M], text=True)
for line in out.splitlines():
    if 'loader_log_putc' in line:
        addr=line.split()[0]
        print('found', line)
PY
