#!/bin/bash
echo "--- procs ---"
ps aux | grep -E 'ninja|cc1|clang' | grep -v grep | head -6
echo "--- kernel strings ---"
grep -c 'log_launchd' /root/work/kernel.strings
grep -o 'mediamtl[^"]*' /root/work/kernel.strings | head -3
grep -o 'metal_backend[^"]*' /root/work/kernel.strings | head -3
echo "--- build dir ---"
du -sh /root/work/instantnoodle-xnu/xnu-deps/build/mesa/build-turnip
find /root/work/instantnoodle-xnu/xnu-deps/build/mesa/build-turnip -name '*.o' | wc -l
find /root/work/instantnoodle-xnu/xnu-deps/build/mesa/build-turnip -name '*.o' -newermt '-3 minutes' | head -3