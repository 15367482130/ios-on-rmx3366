#!/bin/bash
set -e
B=/root/work/instantnoodle-xnu/xnu-deps/build/mesa
export PATH=$B/venv/bin:/root/work/instantnoodle-xnu/xnu-deps/host/bin:$PATH
python3 /mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/wsl_airdbg2_patch.py
ninja -C $B/build-turnip -j3 2>&1 | tail -3
strings -a $B/build-turnip/src/freedreno/vulkan/libvulkan_freedreno.dylib | grep -c 'AIRDBG CP' || true
bash /mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/wsl_turnip_finish.sh 2>&1 | tail -3
bash /mnt/c/Users/79908/WorkBuddy/2026-12-29-11-11-21/work/wsl_make_rd_vk.sh 2>&1 | tail -3