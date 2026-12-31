#!/bin/bash
set -e
B=/root/work/instantnoodle-xnu/xnu-deps/build/mesa
export PATH=$B/venv/bin:/root/work/instantnoodle-xnu/xnu-deps/host/bin:$PATH
python3 /mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/wsl_airdbg_patch.py
cd $B
time ninja -C build-turnip -j3 > /mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/turnip_build_airdbg.log 2>&1
echo "ninja rc=$?"
tail -3 /mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/turnip_build_airdbg.log
strings -a build-turnip/src/freedreno/vulkan/libvulkan_freedreno.dylib | grep -c AIRDBG